#!/usr/bin/env python3
"""크몽에 올릴 이미지를 한 번에 만든다.

    python3 tools/make_images.py          → ../images/ 에 저장

순서: 샘플 3종 빌드 → 휴대폰·PC 캡처 → 카톡 미리보기(og.png) → QR 포스터 → 서비스 대표 이미지·포트폴리오·상세 이미지.
크몽 대표 이미지 규격: 4:3 (652×488), 2배(1304×976)로 저장. 흰 배경·과장 문구·연락처·가격은 넣지 않는다.
"""
import json
import subprocess
import sys
from pathlib import Path

import qrcode
import qrcode.image.svg

SITE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SITE))
import build  # noqa: E402

TOOLS = SITE / "tools"
SHOTS = TOOLS / ".shots"
TMP = TOOLS / ".tmp"
IMG = SITE.parent / "images"
SAMPLES = [("cafe", "카페"), ("academy", "학원"), ("studio", "1인 스튜디오")]

FONT_LINKS = ('<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css">'
              '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Gowun+Batang:wght@400;700&display=swap">')

BASE_CSS = """*{box-sizing:border-box;margin:0;padding:0}
body{font-family:Pretendard,sans-serif;-webkit-font-smoothing:antialiased;word-break:keep-all;position:relative;overflow:hidden}
.serif{font-family:'Gowun Batang',serif}
.phone{position:absolute;aspect-ratio:390/844;padding:5px;border-radius:26px;background:#0B0B0C;
 box-shadow:0 28px 50px -18px rgba(0,0,0,.55),0 0 0 1px rgba(255,255,255,.07)}
.phone img{display:block;width:100%;height:100%;object-fit:cover;object-position:top;border-radius:21px}
.glow{position:absolute;border-radius:50%}
"""


def node(*args):
    subprocess.run(["node", str(TOOLS / "render.js"), *map(str, args)], check=True)


def page(name, body, w, h, css="", bg="#fff", full=False):
    """HTML 한 장을 만들어 PNG로 찍는다. full 이면 내용 길이만큼."""
    TMP.mkdir(parents=True, exist_ok=True)
    size = f"width:{w}px;" + ("" if full else f"height:{h}px;")
    html = (f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">{FONT_LINKS}'
            f'<style>{BASE_CSS}body{{{size}background:{bg}}}{css}</style></head><body>{body}</body></html>')
    f = TMP / f"{name}.html"
    f.write_text(html, encoding="utf-8")
    return f


def render(name, body, w, h, out, css="", bg="#fff", scale=2):
    full = h == "full"
    f = page(name, body, w, h, css, bg, full)
    node("png", f, out, w, "full" if full else h, scale)


def phone(img, w, x, y, rot=0, z=1):
    return (f'<div class="phone" style="left:{x}px;top:{y}px;width:{w}px;transform:rotate({rot}deg);z-index:{z}">'
            f'<img src="file://{img}"></div>')


def theme_vars(t):
    th = build.THEMES[t]
    head = "'Gowun Batang',serif" if th["head"] == "serif" else "Pretendard,sans-serif"
    return (f"--bg:{th['bg']};--surface:{th['surface']};--ink:{th['ink']};--muted:{th['muted']};--line:{th['line']};"
            f"--accent:{th['accent']};--accent-ink:{th['accent_ink']};--accent-soft:{th['accent_soft']};--hl:{th['hl']};--head:{head}")


ART_CSS = """.f-a{fill:var(--accent)}.f-i{fill:var(--ink)}.f-w{fill:var(--surface)}.f-l{fill:var(--line)}.f-h,.f-hl{fill:var(--hl)}
.s-i{stroke:var(--ink);stroke-width:3;stroke-linejoin:round;stroke-linecap:round}.s-m{stroke:var(--muted);stroke-width:3;stroke-linecap:round;opacity:.55}
.s-w{stroke:var(--surface);stroke-width:2;stroke-linecap:round}.s-l{stroke:var(--line);stroke-width:2}
.s-a{stroke:var(--accent);stroke-width:4.5;stroke-linecap:round;stroke-linejoin:round}.s-r{stroke:var(--ink);stroke-width:9}
.sym{font:700 34px Pretendard,sans-serif;fill:var(--accent)}"""

CHECK = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>'


# ---------- 1) 샘플 빌드와 캡처 ----------
def shoot(data):
    out = SITE / "out" / data["slug"]
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(build.build(data), encoding="utf-8")
    node("shots", out / "index.html", SHOTS / data["slug"])


# ---------- 2) 카톡·문자 링크 미리보기 이미지 (1200×630) ----------
def og_image(d):
    t = d["theme"]
    body = f"""<div style="position:absolute;inset:0;display:grid;grid-template-columns:1fr 520px;align-items:center;padding:0 0 0 84px;gap:30px">
<div><div style="font-size:26px;font-weight:600;color:var(--accent)">{build.e(d['eyebrow'])}</div>
<div style="font-family:var(--head);font-size:84px;font-weight:700;letter-spacing:-.03em;line-height:1.15;margin:16px 0 22px">{build.e(d['name'])}</div>
<div style="display:flex;gap:12px;font-size:24px;font-weight:600">
<span style="padding:10px 20px;border-radius:999px;background:var(--accent);color:var(--accent-ink)">{build.e(d['cta']['label'])}</span>
<span style="padding:10px 20px;border-radius:999px;background:var(--surface);border:2px solid var(--line)">{build.e(d.get('short_location', ''))}</span></div></div>
<div style="height:630px;background:var(--accent-soft);display:grid;place-items:center">{build.ART[d['illustration']].replace('<svg ', '<svg width="500" ')}</div></div>"""
    css = f":root{{{theme_vars(t)}}}body{{color:var(--ink)}}{ART_CSS}"
    out = SITE / "out" / d["slug"] / "og.png"
    render(f"og-{d['slug']}", body, 1200, 630, out, css, build.THEMES[t]["bg"], scale=1)
    return out


# ---------- 3) 매장에 붙이는 QR 포스터 (A4) ----------
def qr_svg(url):
    img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, box_size=10, border=0)
    svg = img.to_string(encoding="unicode")
    svg = svg[svg.index("<svg"):]
    return svg.replace("<svg ", '<svg style="width:100%;height:100%;display:block" ', 1)


def poster(d, url):
    t = d["theme"]
    body = f"""<div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;text-align:center;padding:64px 56px 0">
<div style="font-size:15px;font-weight:600;color:var(--accent);letter-spacing:.02em">{build.e(d['eyebrow'])}</div>
<div style="font-family:var(--head);font-size:56px;font-weight:700;letter-spacing:-.03em;margin:10px 0 6px">{build.e(d['name'])}</div>
<div style="font-size:12px;letter-spacing:.3em;color:var(--muted)">{build.e(d.get('name_en', ''))}</div>
<div style="margin:38px 0 22px;padding:26px;border-radius:28px;background:#fff;box-shadow:0 20px 40px -24px rgba(0,0,0,.35)">
<div style="width:250px;height:250px">{qr_svg(url)}</div></div>
<div style="font-size:24px;font-weight:700">휴대폰 카메라로 비춰 보세요</div>
<div style="font-size:15px;color:var(--muted);margin-top:8px">메뉴 · 가격 · 영업시간 · 길찾기가 한 번에 나와요</div>
</div>
<div style="position:absolute;left:0;right:0;bottom:0;height:120px;background:var(--accent);color:var(--accent-ink);display:flex;align-items:center;justify-content:center;font-size:20px;font-weight:700">{build.e(d['final']['text'])}</div>
<div style="position:absolute;left:0;right:0;bottom:132px;text-align:center;font-size:11px;color:var(--muted)">샘플 포스터 · QR은 예시 주소로 연결돼요</div>"""
    css = f":root{{{theme_vars(t)}}}body{{color:var(--ink)}}"
    png_out = SHOTS / "poster.png"
    render("poster", body, 595, 842, png_out, css, build.THEMES[t]["bg"])
    node("pdf", TMP / "poster.html", SHOTS / "poster.pdf")
    return png_out


# ---------- 4) 서비스 대표 이미지 (652×488) ----------
def hero_css(accent):
    return f""".tag{{display:inline-block;padding:6px 13px;border-radius:999px;background:rgba(255,255,255,.12);color:rgba(255,255,255,.92);font-size:13px;font-weight:600}}
h1{{font-size:43px;line-height:1.2;letter-spacing:-.035em;font-weight:800;color:#fff;margin:18px 0 14px}}
h1 em{{font-style:normal;color:{accent}}}
.sub{{font-size:17px;line-height:1.5;color:rgba(255,255,255,.78);font-weight:500}}
.chips{{display:flex;flex-wrap:wrap;gap:7px;margin-top:22px}}
.chips span{{display:inline-flex;align-items:center;gap:5px;padding:7px 12px;border-radius:10px;background:#fff;color:#111;font-size:13px;font-weight:700}}
.chips svg{{color:{accent}}}"""


def chips(items, color):
    return '<div class="chips">' + "".join(f'<span style="color:#14171F">{CHECK.replace("currentColor", color)}{x}</span>' for x in items) + "</div>"


def thumb_site():
    s = {k: SHOTS / v / "hero.png" for k, v in (("c", "motungi-coffee"), ("a", "hangeoleum-math"), ("s", "soom-pilates"))}
    body = f"""<div class="glow" style="width:560px;height:560px;right:-170px;top:-170px;background:radial-gradient(circle,#2F5BFF 0%,rgba(47,91,255,0) 66%);opacity:.6"></div>
<div class="glow" style="width:420px;height:420px;left:-170px;bottom:-230px;background:radial-gradient(circle,#E0703A 0%,rgba(224,112,58,0) 66%);opacity:.45"></div>
<div style="position:absolute;left:50px;top:54px;width:290px;z-index:5">
<span class="tag">가게 · 학원 · 1인 사업자</span>
<h1>결제 전에<br><em>시안부터</em><br>보여드려요</h1>
<p class="sub">휴대폰에 딱 맞는<br>우리 가게 홈페이지</p>
{chips(['문구 작성 포함', '월 유지비 0원'], '#2F5BFF')}</div>
{phone(s['a'], 146, 330, 132, -9, 1)}{phone(s['s'], 146, 505, 124, 9, 1)}{phone(s['c'], 164, 410, 70, 0, 3)}"""
    render("thumb-site", body, 652, 488, IMG / "1_대표이미지_홈페이지.png", hero_css("#FFD43B"), "#0F1B33")


def thumb_copy():
    cards = [("가게 소개글", "망원동 골목 끝, 작은 로스터리. 매일 아침 그날 쓸 만큼만 원두를 볶아 한 잔씩 내립니다.", -3, 64),
             ("인스타 프로필", "오늘 볶은 원두로 한 잔씩 · 반려견 동반 테라스 · 원두 택배 주문은 DM 주세요", 2, 196),
             ("메뉴 설명", "모퉁이 크림라떼 — 직접 만든 바닐라 크림을 올린 대표 메뉴. 처음 오셨다면 이것부터.", -2, 322)]
    cs = ('<div style="position:absolute;left:356px;top:58px;width:252px;display:flex;flex-direction:column;gap:16px">' + "".join(f"""<div style="padding:16px 18px;border-radius:16px;background:#fff;transform:rotate({r}deg);box-shadow:0 20px 36px -18px rgba(0,0,0,.6)">
<div style="font-size:11.5px;font-weight:800;color:#B4532A;letter-spacing:.04em;margin-bottom:6px">{t}</div>
<div style="font-size:13.5px;line-height:1.55;color:#2A2019;font-weight:500">{x}</div></div>""" for t, x, r, _ in cards) + "</div>")
    body = f"""<div class="glow" style="width:520px;height:520px;right:-180px;top:-150px;background:radial-gradient(circle,#E0703A 0%,rgba(224,112,58,0) 66%);opacity:.55"></div>
<div style="position:absolute;left:50px;top:54px;width:280px;z-index:5">
<span class="tag">플레이스 · 인스타 · 배달앱</span>
<h1>가게 소개글,<br><em>사장님 대신</em><br>써드려요</h1>
<p class="sub">손님이 읽고 찾아오게<br>업종에 맞춰 씁니다</p>
{chips(['메뉴 설명 포함', '영어·중국어 가능'], '#E0703A')}</div>{cs}"""
    render("thumb-copy", body, 652, 488, IMG / "2_대표이미지_가게문구.png", hero_css("#F2C46D"), "#2A2019")


def thumb_excel():
    rows = [("9월", "8,420,000", "6,110,000", "2,310,000", 50), ("10월", "9,180,000", "6,320,000", "2,860,000", 64),
            ("11월", "9,960,000", "6,540,000", "3,420,000", 79), ("12월", "10,750,000", "6,700,000", "4,050,000", 96)]
    tr = "".join(f'<tr><td>{m}</td><td>{a}</td><td>{b}</td><td style="color:#137A4B;font-weight:700">{c}</td></tr>' for m, a, b, c, _ in rows)
    bars = "".join(f'<div style="flex:1;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;gap:4px"><div style="width:100%;height:{h}%;border-radius:5px 5px 0 0;background:linear-gradient(#22A06B,#137A4B)"></div><span style="font-size:10px;color:#5B6B63">{m}</span></div>' for m, _, _, _, h in rows)
    body = f"""<div class="glow" style="width:540px;height:540px;right:-190px;top:-170px;background:radial-gradient(circle,#2BB673 0%,rgba(43,182,115,0) 66%);opacity:.45"></div>
<div style="position:absolute;left:50px;top:54px;width:270px;z-index:5">
<span class="tag">엑셀 · 구글 시트</span>
<h1>가게 장부,<br><em>적기만 하면</em><br>자동 계산</h1>
<p class="sub">매출 · 지출 · 재고<br>월별 그래프까지</p>
{chips(['수식 다 들어 있음', '우리 가게 맞춤'], '#2BB673')}</div>
<div style="position:absolute;left:340px;top:72px;width:268px;padding:16px;border-radius:18px;background:#fff;box-shadow:0 24px 44px -20px rgba(0,0,0,.6);transform:rotate(2deg)">
<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px"><b style="font-size:13px">월별 요약</b><span style="font-size:10.5px;padding:3px 8px;border-radius:6px;background:#E5F5EC;color:#137A4B;font-weight:700">자동 계산</span></div>
<table style="width:100%;border-collapse:collapse;font-size:10.5px;font-variant-numeric:tabular-nums">
<tr style="background:#1F4E3D;color:#fff"><td style="padding:5px 6px;border-radius:5px 0 0 5px">월</td><td>매출</td><td>지출</td><td style="border-radius:0 5px 5px 0">순이익</td></tr>{tr}</table>
<div style="display:flex;gap:10px;height:96px;margin-top:14px;padding:0 6px">{bars}</div></div>"""
    css = hero_css("#7EE2A8") + "td{padding:5px 6px;border-bottom:1px solid #EDF2EF;text-align:right}td:first-child{text-align:left}"
    render("thumb-excel", body, 652, 488, IMG / "3_대표이미지_엑셀장부.png", css, "#0F3D2E")


# ---------- 5) 포트폴리오 대표 이미지 (샘플마다) ----------
PORTFOLIO_POINTS = {
    "motungi-coffee": ["지금 영업 중인지 자동으로 표시", "전화·길찾기·카톡 버튼이 늘 아래에", "메뉴·가격·영업시간을 한눈에"],
    "hangeoleum-math": ["교습비·학원등록번호 표시 자리", "무료 진단 테스트 신청 버튼", "등록 순서·자주 묻는 질문"],
    "soom-pilates": ["체험 수업 예약 버튼", "첫 방문 순서 안내", "수업료·수업 시간을 한눈에"],
}


def portfolio(d, n, label):
    t = d["theme"]
    th = build.THEMES[t]
    s = SHOTS / d["slug"]
    pts = "".join(f'<li style="display:flex;gap:8px;align-items:center;font-size:14px;font-weight:600;margin-top:9px;color:var(--ink)">'
                  f'<span style="display:grid;place-items:center;width:22px;height:22px;border-radius:7px;background:var(--accent);color:#fff">{CHECK.replace("18", "14")}</span>{x}</li>'
                  for x in PORTFOLIO_POINTS[d["slug"]])
    body = f"""<div class="glow" style="width:460px;height:460px;right:-60px;top:-90px;background:var(--surface);opacity:.55"></div>
<div style="position:absolute;left:50px;top:58px;width:270px;z-index:5;color:var(--ink)">
<div style="font-size:12.5px;font-weight:800;letter-spacing:.12em;color:var(--accent)">SAMPLE 0{n} · {label}</div>
<div style="font-family:var(--head);font-size:38px;font-weight:700;letter-spacing:-.03em;line-height:1.2;margin:12px 0 4px">{build.e(d['name'])}</div>
<div style="font-size:18px;font-weight:600;color:var(--muted)">모바일 홈페이지</div>
<ul style="list-style:none;margin-top:22px">{pts}</ul>
<div style="font-size:12px;color:var(--muted);margin-top:26px">가상의 가게로 만든 샘플이에요</div></div>
{phone(s / 'menu.png', 158, 452, 104, 5, 1)}{phone(s / 'hero.png', 166, 336, 62, -3, 3)}"""
    css = f":root{{{theme_vars(t)}}}"
    render(f"pf-{d['slug']}", body, 652, 488, IMG / f"포트폴리오{n}_{label.replace(' ', '')}_대표.png", css, th["accent_soft"])


# ---------- 6) 상세 설명용 이미지 (가로 652, 세로는 내용만큼) ----------
DETAIL_CSS = """.wrap{padding:56px 44px 60px}
.k{font-size:13px;font-weight:800;letter-spacing:.14em;color:#2350E6}
h2{font-size:32px;line-height:1.3;letter-spacing:-.03em;font-weight:800;margin:10px 0 8px;color:#0E1A33}
.lead{font-size:16px;color:#55607A;line-height:1.6}
.row{display:flex;gap:18px;align-items:flex-start;padding:22px;border-radius:20px;background:#fff;border:1px solid #DDE4F2;margin-top:14px}
.num{flex:none;display:grid;place-items:center;width:44px;height:44px;border-radius:14px;background:#2350E6;color:#fff;font-weight:800;font-size:18px}
.row b{display:block;font-size:19px;letter-spacing:-.02em;color:#0E1A33;margin-bottom:4px}
.row p{font-size:15px;line-height:1.6;color:#55607A}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:22px}
.cell{display:flex;gap:10px;align-items:center;padding:16px;border-radius:16px;background:#fff;border:1px solid #DDE4F2;font-size:15px;font-weight:700;color:#0E1A33}
.cell span{display:grid;place-items:center;flex:none;width:28px;height:28px;border-radius:9px;background:#E3EAFE;color:#2350E6}
.extra{margin-top:16px;padding:20px 22px;border-radius:18px;background:#0E1A33;color:#fff}
.extra b{font-size:15px;color:#FFD43B}
.extra p{font-size:14.5px;line-height:1.7;margin-top:6px;color:rgba(255,255,255,.85)}
"""


def detail_why():
    rows = [("결제 전에 무료 시안", "가게 이름과 업종만 알려 주세요. 첫 화면을 먼저 만들어 보여 드리고, 마음에 드실 때만 결제하시면 돼요."),
            ("문구까지 써 드려요", "소개글, 메뉴 설명, 버튼 문구를 업종에 맞게 써 드려요. 원고가 없어도 사진 몇 장과 메뉴판이면 충분해요."),
            ("월 유지비 0원", "무료 호스팅에 올려서 주소까지 드려요. 매달 나가는 돈이 없고, 원본 파일도 함께 드려요."),
            ("손님이 바로 연락하게", "전화·길찾기·카톡 버튼이 화면 아래에 늘 붙어 있어요. 지금 영업 중인지도 자동으로 보여 줘요.")]
    rs = "".join(f'<div class="row"><span class="num">{i}</span><div><b>{t}</b><p>{x}</p></div></div>' for i, (t, x) in enumerate(rows, 1))
    body = f'<div class="wrap"><div class="k">WHY</div><h2>이렇게 다르게 만들어요</h2><p class="lead">작은 가게, 학원, 혼자 일하는 사장님을 위한 휴대폰용 홈페이지예요.</p>{rs}</div>'
    render("d-why", body, 652, "full", IMG / "상세1_차별점.png", DETAIL_CSS, "#F4F7FD")


def detail_steps():
    rows = [("문의하기", "가게 이름, 업종, 원하는 느낌을 메시지로 보내 주세요."),
            ("무료 시안 확인", "우리 가게 이름이 들어간 첫 화면을 이미지로 보내 드려요. 결제 전이에요."),
            ("결제 후 자료 전달", "사진, 메뉴판, 영업시간을 보내 주세요. 정리가 안 돼 있어도 괜찮아요."),
            ("완성·주소 전달", "휴대폰으로 바로 열리는 주소와 원본 파일을 드려요. 수정은 패키지 횟수만큼 무료예요.")]
    rs = "".join(f'<div class="row"><span class="num">{i}</span><div><b>{t}</b><p>{x}</p></div></div>' for i, (t, x) in enumerate(rows, 1))
    body = f'<div class="wrap"><div class="k">PROCESS</div><h2>이렇게 진행돼요</h2><p class="lead">사장님은 휴대폰으로 메시지만 주고받으시면 돼요.</p>{rs}</div>'
    render("d-steps", body, 652, "full", IMG / "상세2_진행과정.png", DETAIL_CSS, "#F4F7FD")


def detail_included():
    items = ["휴대폰·PC 모두 맞춤 화면", "전화·길찾기·카톡 버튼", "지금 영업 중 자동 표시", "메뉴·가격·영업시간",
             "업종에 맞춘 문구 작성", "카톡 공유 미리보기", "검색에 잡히는 기본 설정", "무료 호스팅·주소 연결"]
    cells = "".join(f'<div class="cell"><span>{CHECK}</span>{x}</div>' for x in items)
    body = f"""<div class="wrap"><div class="k">INCLUDED</div><h2>모든 패키지에 들어가요</h2>
<p class="lead">기본 패키지부터 아래 내용이 다 들어 있어요.</p><div class="grid">{cells}</div>
<div class="extra"><b>표준 · 프리미엄 패키지에 더 들어가요</b>
<p>매장에 붙이는 QR 포스터(인쇄용 PDF) · 네이버·구글 검색 등록<br>상담·예약 신청서 연결 · 영어 또는 중국어 페이지 · 30일 간단 수정</p></div></div>"""
    render("d-included", body, 652, "full", IMG / "상세3_포함내용.png", DETAIL_CSS, "#F4F7FD")


def detail_samples():
    trio = [("motungi-coffee", "카페·식당"), ("hangeoleum-math", "학원·교습소"), ("soom-pilates", "운동·뷰티 1인샵")]
    ph = "".join(f'<div style="text-align:center"><div style="position:relative;height:396px">{phone(SHOTS / s / "hero.png", 176, 0, 0)}</div>'
                 f'<div style="font-size:15px;font-weight:700;margin-top:12px;color:#0E1A33">{x}</div></div>' for s, x in trio)
    body = f"""<div class="wrap"><div class="k">SAMPLES</div><h2>업종마다 색과 구성이 달라요</h2>
<p class="lead">가상의 가게로 만든 샘플이에요. 포트폴리오에서 전체 화면을 볼 수 있어요.</p>
<div style="display:grid;grid-template-columns:repeat(3,176px);justify-content:space-between;margin-top:30px">{ph}</div></div>"""
    render("d-samples", body, 652, "full", IMG / "상세4_샘플3종.png", DETAIL_CSS, "#F4F7FD")


# ---------- 7) 홍보 키트 (QR 포스터 + 링크 미리보기) ----------
def kit(d, poster_png, og_png):
    body = f"""<div style="position:absolute;left:50px;top:46px;right:50px;color:#fff;z-index:3">
<div style="font-size:12.5px;font-weight:800;letter-spacing:.12em;color:#F2C46D">표준 · 프리미엄 패키지</div>
<div style="font-size:30px;font-weight:800;letter-spacing:-.03em;margin-top:8px">홈페이지와 함께 드리는 홍보 키트</div></div>
<div style="position:absolute;left:50px;top:132px;width:226px;transform:rotate(-3deg);border-radius:10px;overflow:hidden;box-shadow:0 26px 44px -18px rgba(0,0,0,.7)"><img src="file://{poster_png}" style="width:100%;display:block"></div>
<div style="position:absolute;left:58px;top:458px;font-size:13px;font-weight:700;color:rgba(255,255,255,.9)">① 매장에 붙이는 QR 포스터</div>
<div style="position:absolute;left:318px;top:150px;width:284px;padding:18px;border-radius:22px;background:#E9EEF3">
<div style="margin-left:auto;width:max-content;max-width:220px;padding:9px 13px;border-radius:14px 14px 4px 14px;background:#2350E6;color:#fff;font-size:13px;font-weight:600">우리 가게 홈페이지예요!</div>
<div style="margin:10px 0 0 auto;width:236px;border-radius:14px;overflow:hidden;background:#fff;box-shadow:0 8px 18px -10px rgba(0,0,0,.35)">
<img src="file://{og_png}" style="width:100%;display:block">
<div style="padding:10px 12px"><div style="font-size:13px;font-weight:700;color:#111">{build.e(d['seo_title'])}</div>
<div style="font-size:11.5px;color:#666;margin-top:3px;line-height:1.45">{build.e(d['seo_desc'][:46])}…</div>
<div style="font-size:11px;color:#999;margin-top:5px">가게이름.pages.dev</div></div></div></div>
<div style="position:absolute;left:326px;top:458px;font-size:13px;font-weight:700;color:rgba(255,255,255,.9)">② 링크 보내면 이렇게 보이는 미리보기</div>"""
    render("kit", body, 652, 488, IMG / "포트폴리오4_홍보키트.png", "", "#1B1511")


def main(only=None):
    IMG.mkdir(parents=True, exist_ok=True)
    data = {k: json.loads((SITE / "samples" / f"{k}.json").read_text(encoding="utf-8")) for k, _ in SAMPLES}
    for d in data.values():
        shoot(d)
    ogs = {k: og_image(d) for k, d in data.items()}
    poster_png = poster(data["cafe"], "https://example.com/motungi-coffee")
    thumb_site(); thumb_copy(); thumb_excel()
    for n, (k, label) in enumerate(SAMPLES, 1):
        portfolio(data[k], n, label)
        src = SHOTS / data[k]["slug"] / "full.jpg"
        (IMG / f"포트폴리오{n}_{label.replace(' ', '')}_전체화면.jpg").write_bytes(src.read_bytes())
    kit(data["cafe"], poster_png, ogs["cafe"])
    (IMG / "샘플_QR포스터_A4.pdf").write_bytes((SHOTS / "poster.pdf").read_bytes())
    detail_why(); detail_steps(); detail_included(); detail_samples()
    print("done →", IMG)


if __name__ == "__main__":
    # python3 tools/make_images.py thumb_copy thumb_excel  → 그 이미지만 다시
    if len(sys.argv) > 1:
        for fn in sys.argv[1:]:
            globals()[fn]()
    else:
        main()
