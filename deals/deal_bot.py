#!/usr/bin/env python3
"""핫딜 커뮤니티 RSS를 훑어서 두 가지를 한다.

- alert : 제목에 '오류', '0원', '100원'이 들어간 새 글을 찾아 휴대폰(ntfy)으로 바로 알린다.
- report: 최근 24시간 쿠팡·배민·쿠팡이츠 특가 글을 가격 낮은 순으로 정리해 보낸다.
- both  : 둘 다(테스트용).

표준 라이브러리만 쓴다. 알림은 환경변수 NTFY_TOPIC이 있을 때만 보낸다.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import unescape

KST = timezone(timedelta(hours=9))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

# (이름, RSS 주소). 하나가 막혀도 나머지는 계속 돈다.
FEEDS = [
    ("뽐뿌", "https://www.ppomppu.co.kr/rss.php?id=ppomppu"),
    ("루리웹", "https://bbs.ruliweb.com/market/board/1020/rss"),
    ("딜바다", "https://www.dealbada.com/bbs/rss.php?bo_table=deal_domestic"),
    ("클리앙", "https://www.clien.net/service/board/jirum/rss"),
    ("에펨코리아", "https://www.fmkorea.com/index.php?mid=hotdeal&act=rss"),
]

# 가격 오류 의심: '가격오류', '오류', 숫자에 붙지 않은 '0원'·'100원' (10,000원·2,100원은 제외)
ERROR_RE = re.compile(r"오류|(?<![\d,.])0\s*원|(?<![\d,.])100\s*원")
PLATFORMS = [("쿠팡이츠", re.compile(r"쿠팡\s*이츠")),
             ("배민", re.compile(r"배민|배달의\s*민족|B마트")),
             ("쿠팡", re.compile(r"쿠팡"))]
PRICE_RE = re.compile(r"(\d[\d,]*)\s*원")
TAG_RE = re.compile(r"<[^>]+>")
DECL_RE = re.compile(r"^\s*<\?xml[^>]*\?>", re.S)
ENC_RE = re.compile(rb"encoding=[\"']([A-Za-z0-9_\-]+)[\"']")


def fetch(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/xml, text/xml, */*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.headers.get_content_charset()


def decode(raw, header_charset):
    m = ENC_RE.search(raw[:200])
    for enc in [m.group(1).decode() if m else None, header_charset, "utf-8", "cp949"]:
        if not enc:
            continue
        if enc.lower().replace("-", "") in ("euckr", "ksc5601"):
            enc = "cp949"
        try:
            return raw.decode(enc)
        except (LookupError, UnicodeDecodeError):
            continue
    return raw.decode("utf-8", "replace")


def clean(text):
    return re.sub(r"\s+", " ", unescape(TAG_RE.sub("", text or ""))).strip()


def parse_date(text):
    text = (text or "").strip()
    if not text:
        return None
    try:
        d = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
    return d if d.tzinfo else d.replace(tzinfo=KST)


def local(tag):
    return tag.rsplit("}", 1)[-1]


def parse_feed(xml_text, source):
    # pyexpat는 EUC-KR 같은 멀티바이트 선언을 못 읽으므로 선언을 지우고 문자열로 파싱한다.
    root = ET.fromstring(DECL_RE.sub("", xml_text, count=1))
    items = []
    for el in root.iter():
        if local(el.tag) not in ("item", "entry"):
            continue
        f = {local(c.tag): c for c in el}
        title = clean(f["title"].text if "title" in f else "")
        link = ""
        if "link" in f:
            link = (f["link"].text or f["link"].get("href") or "").strip()
        date = None
        for k in ("pubDate", "date", "published", "updated"):
            if k in f:
                date = parse_date(f[k].text)
                if date:
                    break
        if title:
            items.append({"source": source, "title": title, "link": link, "date": date})
    return items


def collect(feeds):
    items, seen_keys = [], set()
    for name, url in feeds:
        try:
            raw, cs = fetch(url)
            got = parse_feed(decode(raw, cs), name)
            print(f"[{name}] OK {len(got)}건", file=sys.stderr)
        except urllib.error.HTTPError as e:
            print(f"[{name}] 실패 HTTP {e.code}", file=sys.stderr)
            continue
        except Exception as e:  # 한 곳이 깨져도 나머지는 진행
            print(f"[{name}] 실패 {type(e).__name__}: {e}", file=sys.stderr)
            continue
        for it in got:
            key = it["link"] or it["title"]
            if key not in seen_keys:
                seen_keys.add(key)
                items.append(it)
    return items


def platform(title):
    for name, rx in PLATFORMS:
        if rx.search(title):
            return name
    return None


def price(title):
    m = PRICE_RE.search(title)
    return int(m.group(1).replace(",", "")) if m else None


def push(topic, title, message, click=None, priority=3):
    if not topic:
        return
    body = {"topic": topic, "title": title, "message": message[:3800], "priority": priority}
    if click:
        body["click"] = click
    req = urllib.request.Request("https://ntfy.sh/", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=15).read()
    except Exception as e:
        print(f"[알림 실패] {type(e).__name__}: {e}", file=sys.stderr)


def summary(md):
    print(md)
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(md + "\n")


def load_state(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f), True
    except (OSError, ValueError):
        return {}, False


def save_state(path, state, now):
    cutoff = (now - timedelta(days=3)).timestamp()
    state = {k: v for k, v in state.items() if v >= cutoff}
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False)


def fmt_time(d):
    return d.astimezone(KST).strftime("%m/%d %H:%M") if d else "-"


def run_alert(items, topic, state_path, now):
    state, had_state = load_state(state_path)
    fresh_cutoff = now - timedelta(hours=1)  # 처음 돌 때는 최근 1시간 글만 알림
    hits = []
    for it in items:
        if not ERROR_RE.search(it["title"]):
            continue
        key = it["link"] or it["title"]
        if key in state:
            continue
        state[key] = now.timestamp()
        if not had_state and it["date"] and it["date"] < fresh_cutoff:
            continue
        hits.append(it)
    save_state(state_path, state, now)
    for it in hits:
        push(topic, f"🚨 오류·0원 의심 ({it['source']})", it["title"], it["link"], priority=5)
    lines = [f"## 🚨 오류·0원 의심 새 글 {len(hits)}건 ({fmt_time(now)} KST)"]
    lines += [f"- [{it['title']}]({it['link']}) · {it['source']} · {fmt_time(it['date'])}" for it in hits]
    summary("\n".join(lines))


def run_report(items, topic, now, hours=24, top=20):
    since = now - timedelta(hours=hours)
    rows = []
    for it in items:
        p = platform(it["title"])
        if not p or (it["date"] and it["date"] < since):
            continue
        rows.append({**it, "platform": p, "price": price(it["title"]),
                     "error": bool(ERROR_RE.search(it["title"]))})
    # 오류 의심 먼저, 그다음 가격 낮은 순(가격 없는 글은 맨 뒤)
    rows.sort(key=lambda r: (not r["error"], r["price"] is None, r["price"] or 0))
    lines = [f"## 쿠팡·배민·쿠팡이츠 특가 (최근 {hours}시간, {len(rows)}건, {fmt_time(now)} KST 기준)",
             "", "| 순위 | 플랫폼 | 가격 | 제목 | 출처 | 올라온 시각 |", "|---|---|---|---|---|---|"]
    for i, r in enumerate(rows[:top], 1):
        pr = f"{r['price']:,}원" if r["price"] is not None else "-"
        mark = "🚨 " if r["error"] else ""
        title = r["title"].replace("|", "/")
        lines.append(f"| {i} | {r['platform']} | {pr} | {mark}[{title}]({r['link']}) | {r['source']} | {fmt_time(r['date'])} |")
    summary("\n".join(lines))
    if rows:
        msg = "\n".join(f"{i}. [{r['platform']}] {r['title']}" for i, r in enumerate(rows[:10], 1))
        push(topic, f"오늘 특가 TOP{min(10, len(rows))} (쿠팡·배민·쿠팡이츠)", msg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["alert", "report", "both"], default="alert")
    ap.add_argument("--state", default="deals/state/seen.json")
    args = ap.parse_args()
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    os.makedirs(os.path.dirname(args.state) or ".", exist_ok=True)
    now = datetime.now(KST)
    items = collect(FEEDS)
    print(f"총 {len(items)}건 수집, 알림 {'켜짐' if topic else '꺼짐(NTFY_TOPIC 없음)'}", file=sys.stderr)
    if args.mode in ("report", "both"):
        run_report(items, topic, now)
    if args.mode in ("alert", "both"):
        run_alert(items, topic, args.state, now)
    if not items:
        sys.exit("수집된 글이 0건: 모든 RSS가 막혔거나 주소가 바뀜")


if __name__ == "__main__":
    main()
