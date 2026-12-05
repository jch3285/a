#!/usr/bin/env python3
"""핫딜 커뮤니티 RSS를 훑어서 두 가지를 한다.

- alert : 쿠팡(쿠팡이츠 제외) 글 중 제목에 '0원' 또는 '오류'가 들어간 새 글을 휴대폰(ntfy)으로 바로 알린다.
- report: 오더할 때만. 최근 24시간 쿠팡·배민·쿠팡이츠 특가 글을 가격 낮은 순으로 정리해 보낸다.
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
# 2026-12-05 GitHub Actions에서 점검: 이 셋만 열림. 딜바다·클리앙·에펨코리아·퀘이사존·
# 아카라이브·쿨엔조이·어미새는 막히거나 RSS가 없어서 뺐다(--mode probe 로 다시 점검 가능).
FEEDS = [
    ("뽐뿌", "https://www.ppomppu.co.kr/rss.php?id=ppomppu"),
    ("뽐뿌 쿠폰", "https://www.ppomppu.co.kr/rss.php?id=coupon"),
    ("루리웹", "https://bbs.ruliweb.com/market/board/1020/rss"),
]

# 0원·가격오류 의심: '오류', 숫자에 붙지 않은 '0원' (10,000원·100원은 제외)
ERROR_RE = re.compile(r"오류|(?<![\d,.])0\s*원")
PLATFORMS = [("쿠팡이츠", re.compile(r"쿠팡\s*이츠")),
             ("배민", re.compile(r"배민|배달의\s*민족|B마트")),
             ("쿠팡", re.compile(r"쿠팡"))]
PRICE_RE = re.compile(r"(\d[\d,]*)\s*원")
TAG_RE = re.compile(r"<[^>]+>")
DECL_RE = re.compile(r"^\s*<\?xml[^>]*\?>", re.S)
ENC_RE = re.compile(rb"encoding=[\"']([A-Za-z0-9_\-]+)[\"']")


def fetch(url, timeout=20, tries=2):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/xml, text/xml, */*"})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read(), r.headers.get_content_charset()
        except urllib.error.HTTPError:
            raise  # 막힌 곳은 다시 해도 똑같다
        except (urllib.error.URLError, TimeoutError):
            if attempt == tries - 1:
                raise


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
    """state = {"seen": {글키: 알린시각}, "items": {글키: 글}}. 실행마다 캐시로 이어받는다."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {"seen": {}, "items": {}}, False
    if "seen" not in data:  # 예전 형식(글키: 시각)
        data = {"seen": data, "items": {}}
    data.setdefault("items", {})
    return data, True


def save_state(path, state, now):
    seen_cut = (now - timedelta(days=3)).timestamp()
    item_cut = (now - timedelta(hours=48)).timestamp()
    state = {"seen": {k: v for k, v in state["seen"].items() if v >= seen_cut},
             "items": {k: v for k, v in state["items"].items() if v["ts"] >= item_cut}}
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False)


def remember(state, items, now):
    """RSS는 최신 15~30건만 주므로, 실행마다 본 글을 쌓아 24시간 보고에 쓴다."""
    for it in items:
        key = it["link"] or it["title"]
        if key not in state["items"]:
            d = it["date"] or now
            state["items"][key] = {"source": it["source"], "title": it["title"],
                                   "link": it["link"], "ts": d.timestamp()}


def stored_items(state):
    return [{**v, "date": datetime.fromtimestamp(v["ts"], KST)} for v in state["items"].values()]


def fmt_time(d):
    return d.astimezone(KST).strftime("%m/%d %H:%M") if d else "-"


def run_alert(items, topic, state, had_state, now):
    fresh_cutoff = now - timedelta(hours=1)  # 처음 돌 때는 최근 1시간 글만 알림
    hits = []
    for it in items:
        if platform(it["title"]) != "쿠팡" or not ERROR_RE.search(it["title"]):
            continue
        key = it["link"] or it["title"]
        if key in state["seen"]:
            continue
        state["seen"][key] = now.timestamp()
        if not had_state and it["date"] and it["date"] < fresh_cutoff:
            continue
        hits.append(it)
    for it in hits:
        push(topic, f"🚨 쿠팡 0원·오류 ({it['source']})", it["title"], it["link"], priority=5)
    lines = [f"## 🚨 쿠팡 0원·오류 새 글 {len(hits)}건 ({fmt_time(now)} KST)"]
    lines += [f"- [{it['title']}]({it['link']}) · {it['source']} · {fmt_time(it['date'])}" for it in hits]
    summary("\n".join(lines))


def run_report(items, topic, now, want="전체", hours=24, top=20):
    since = now - timedelta(hours=hours)
    label = "쿠팡·배민·쿠팡이츠" if want == "전체" else want
    rows = []
    for it in items:
        p = platform(it["title"])
        if not p or (want != "전체" and p != want) or (it["date"] and it["date"] < since):
            continue
        rows.append({**it, "platform": p, "price": price(it["title"]),
                     "error": bool(ERROR_RE.search(it["title"]))})
    # 오류 의심 먼저, 그다음 가격 낮은 순(가격 없는 글은 맨 뒤)
    rows.sort(key=lambda r: (not r["error"], r["price"] is None, r["price"] or 0))
    lines = [f"## {label} 특가 (최근 {hours}시간, {len(rows)}건, {fmt_time(now)} KST 기준)",
             "", "| 순위 | 플랫폼 | 가격 | 제목 | 출처 | 올라온 시각 |", "|---|---|---|---|---|---|"]
    for i, r in enumerate(rows[:top], 1):
        pr = f"{r['price']:,}원" if r["price"] is not None else "-"
        mark = "🚨 " if r["error"] else ""
        title = r["title"].replace("|", "/")
        lines.append(f"| {i} | {r['platform']} | {pr} | {mark}[{title}]({r['link']}) | {r['source']} | {fmt_time(r['date'])} |")
    summary("\n".join(lines))
    # 오더에 대한 답이므로 0건이어도 알림을 보낸다
    if rows:
        msg = "\n".join(f"{i}. {r['title'] if r['platform'] in r['title'][:12] else '[' + r['platform'] + '] ' + r['title']}"
                        for i, r in enumerate(rows[:10], 1))
        push(topic, f"{label} 특가 TOP{min(10, len(rows))}", msg)
    else:
        push(topic, f"{label} 특가 0건",
             f"최근 {hours}시간 핫딜 게시판에 {label} 글이 아직 없음. 10분마다 계속 모으는 중.")


# 새 게시판을 붙이기 전에 --mode probe 로 열리는지 확인하는 후보 목록
CANDIDATES = FEEDS + [
    ("딜바다", "https://www.dealbada.com/bbs/rss.php?bo_table=deal_domestic"),
    ("클리앙", "https://www.clien.net/service/board/jirum/rss"),
    ("에펨코리아", "https://www.fmkorea.com/index.php?mid=hotdeal&act=rss"),
    ("쿨엔조이", "https://coolenjoy.net/bbs/rss.php?bo_table=jirum"),
    ("퀘이사존", "https://quasarzone.com/bbs/qb_saleinfo/rss"),
    ("아카라이브", "https://arca.live/b/hotdeal?mode=rss"),
    ("어미새", "https://eomisae.co.kr/rss/fs"),
]


def run_probe():
    for name, url in CANDIDATES:
        try:
            raw, cs = fetch(url)
            got = parse_feed(decode(raw, cs), name)
            dated = [it for it in got if it["date"]]
            span = (f"{fmt_time(min(i['date'] for i in dated))}~{fmt_time(max(i['date'] for i in dated))}"
                    if dated else "날짜없음")
            plat = sum(1 for i in got if platform(i["title"]))
            print(f"[{name}] OK {len(got)}건(쿠팡·배민 {plat}) {span} | " + " / ".join(i["title"][:40] for i in got[:3]))
        except urllib.error.HTTPError as e:
            print(f"[{name}] 실패 HTTP {e.code}")
        except Exception as e:
            print(f"[{name}] 실패 {type(e).__name__}: {str(e)[:80]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["alert", "report", "both", "probe"], default="alert")
    ap.add_argument("--state", default="deals/state/seen.json")
    ap.add_argument("--platform", choices=["전체", "쿠팡", "배민", "쿠팡이츠"], default="전체",
                    help="report에서 볼 앱")
    args = ap.parse_args()
    if args.mode == "probe":
        return run_probe()
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    now = datetime.now(KST)
    state, had_state = load_state(args.state)
    items = collect(FEEDS)
    print(f"총 {len(items)}건 수집, 쌓인 글 {len(state['items'])}건, "
          f"알림 {'켜짐' if topic else '꺼짐(NTFY_TOPIC 없음)'}", file=sys.stderr)
    if args.mode in ("alert", "both"):
        run_alert(items, topic, state, had_state, now)
    remember(state, items, now)
    if args.mode in ("report", "both"):
        run_report(stored_items(state), topic, now, args.platform)
    save_state(args.state, state, now)
    if not items:
        sys.exit("수집된 글이 0건: 모든 RSS가 막혔거나 주소가 바뀜")


if __name__ == "__main__":
    main()
