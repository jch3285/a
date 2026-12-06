#!/usr/bin/env python3
"""가게 정보 JSON 한 장으로 모바일 홈페이지(index.html 한 파일)를 만든다.

    python3 build.py samples/cafe.json                 → out/<slug>/index.html
    python3 build.py orders/손님.json --base-url https://가게.pages.dev

- 표준 라이브러리만 쓴다. 결과물은 HTML 파일 하나라서 어느 무료 호스팅에도 그대로 올라간다.
- 글꼴은 CDN(Pretendard, 고운바탕)을 불러 쓴다.
- 칸 설명은 samples/*.json 을 보면 된다. 없는 칸은 그 섹션을 통째로 뺀다.
"""
import argparse
import json
import sys
from html import escape
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent

THEMES = {
    # warm: 카페·식당·빵집  /  trust: 학원·병원·사무소  /  soft: 필라테스·네일·꽃집·공방
    "warm": dict(bg="#FBF6EF", surface="#FFFFFF", ink="#2A2019", muted="#6F6258", line="#E9DFD3",
                 accent="#B4532A", accent_ink="#FFFFFF", accent_soft="#F6E5D8", hl="#F2C46D", head="serif"),
    "trust": dict(bg="#F4F7FD", surface="#FFFFFF", ink="#0E1A33", muted="#55607A", line="#DDE4F2",
                  accent="#2350E6", accent_ink="#FFFFFF", accent_soft="#E3EAFE", hl="#FFD43B", head="sans"),
    "soft": dict(bg="#F6F3EF", surface="#FFFFFF", ink="#2F2B28", muted="#6E6660", line="#E7E0D8",
                 accent="#5E7257", accent_ink="#FFFFFF", accent_soft="#E6ECE2", hl="#E8B9A6", head="serif"),
}

DAYS = [("mon", "월요일"), ("tue", "화요일"), ("wed", "수요일"), ("thu", "목요일"),
        ("fri", "금요일"), ("sat", "토요일"), ("sun", "일요일")]
SCHEMA_DAYS = {"mon": "Mo", "tue": "Tu", "wed": "We", "thu": "Th", "fri": "Fr", "sat": "Sa", "sun": "Su"}

DEFAULT_WORDS = {"open": "지금 영업 중", "closed": "오늘 영업이 끝났어요",
                 "off": "오늘은 쉬는 날이에요", "opens": "에 문을 열어요"}

# 직접 그린 24px 선 아이콘
ICONS = {
    "phone": '<path d="M6.6 3.5h2.8l1.5 4-2 1.6a11 11 0 0 0 6 6l1.6-2 4 1.5v2.8a2 2 0 0 1-2.1 2A16.5 16.5 0 0 1 4.6 5.6a2 2 0 0 1 2-2.1z"/>',
    "pin": '<path d="M12 21s-7-6.1-7-11.5a7 7 0 0 1 14 0C19 14.9 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
    "nav": '<path d="M4 11l16-7-7 16-2-7z"/>',
    "chat": '<path d="M4 5.5h16v10.5H10l-6 4z"/><path d="M8.5 10.8h.01M12 10.8h.01M15.5 10.8h.01"/>',
    "clock": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "calendar": '<rect x="4" y="5.5" width="16" height="14.5" rx="2.5"/><path d="M4 10.5h16M8.5 3.5v4M15.5 3.5v4"/>',
    "cup": '<path d="M5 9h11v5a5 5 0 0 1-5 5h-1a5 5 0 0 1-5-5z"/><path d="M16 10.5h1.5a2.5 2.5 0 0 1 0 5H16"/><path d="M9 3.5c-.8 1 .8 2 0 3M12.5 3.5c-.8 1 .8 2 0 3"/>',
    "paw": '<circle cx="7" cy="10.5" r="1.7"/><circle cx="10.3" cy="6.5" r="1.7"/><circle cx="14.3" cy="6.5" r="1.7"/><circle cx="17.5" cy="10.5" r="1.7"/><path d="M12 11.5c-3 0-5 3.6-5 5.6 0 1.5 1.4 2.1 2.5 2.1s1.5-.7 2.5-.7 1.5.7 2.5.7 2.5-.6 2.5-2.1c0-2-2-5.6-5-5.6z"/>',
    "box": '<path d="M4 8l8-4 8 4v8.5l-8 4-8-4z"/><path d="M4 8l8 4 8-4M12 12v8.5"/>',
    "users": '<circle cx="9" cy="8.5" r="3"/><path d="M3.5 19c.5-3.5 2.8-5.5 5.5-5.5s5 2 5.5 5.5"/><circle cx="16.5" cy="9.5" r="2.5"/><path d="M15.8 14c2.4.1 4.1 1.8 4.7 4.5"/>',
    "chart": '<path d="M4 19.5h16"/><path d="M7.5 16v-4M12 16V8M16.5 16v-6"/>',
    "clip": '<rect x="5.5" y="4.5" width="13" height="16" rx="2"/><path d="M9 4.5h6v3H9zM8.5 12h7M8.5 15.5h5"/>',
    "book": '<path d="M4.5 5.5c2.5-1 5-1 7.5.5 2.5-1.5 5-1.5 7.5-.5v13c-2.5-1-5-1-7.5.5-2.5-1.5-5-1.5-7.5-.5z"/><path d="M12 6v13"/>',
    "heart": '<path d="M12 19.5s-7.5-4.6-7.5-10A4.2 4.2 0 0 1 12 7a4.2 4.2 0 0 1 7.5 2.5c0 5.4-7.5 10-7.5 10z"/>',
    "drop": '<path d="M12 3.5s-6 6.6-6 10.5a6 6 0 0 0 12 0c0-3.9-6-10.5-6-10.5z"/>',
    "usercheck": '<circle cx="10" cy="8" r="3.2"/><path d="M4 19.5c.6-3.6 3-5.8 6-5.8 1.3 0 2.5.4 3.4 1.1"/><path d="M15 17l2 2 3.5-4"/>',
    "parking": '<rect x="4.5" y="4.5" width="15" height="15" rx="3"/><path d="M10 16V8h3a2.5 2.5 0 0 1 0 5h-3"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "megaphone": '<path d="M4 10v4h3l7 4V6L7 10z"/><path d="M17.5 9.5a3.5 3.5 0 0 1 0 5"/>',
    "camera": '<path d="M4 8.5h3.2L8.8 6h6.4l1.6 2.5H20v10.5H4z"/><circle cx="12" cy="13.5" r="3.5"/>',
    "star": '<path d="M12 3.2l2.6 5.6 6.1.6-4.6 4.1 1.3 6-5.4-3.1-5.4 3.1 1.3-6-4.6-4.1 6.1-.6z" fill="currentColor" stroke="none"/>',
}

# 사진 대신 쓰는 첫 화면 그림 (색은 테마를 따른다)
ART = {
    "coffee": """<svg viewBox="0 0 400 300" aria-hidden="true">
<circle cx="338" cy="58" r="74" class="f-w" opacity=".6"/><circle cx="46" cy="262" r="58" class="f-a" opacity=".1"/>
<ellipse cx="196" cy="240" rx="122" ry="23" class="f-w s-i"/><ellipse cx="196" cy="236" rx="72" ry="10" class="f-l"/>
<path d="M118 130H270v30c0 46-31 74-76 74s-76-28-76-74z" class="f-w s-i"/>
<path d="M270 144c38-2 42 56-8 58" class="s-i" fill="none"/>
<ellipse cx="194" cy="130" rx="76" ry="15" class="f-i s-i"/><ellipse cx="194" cy="131" rx="63" ry="10.5" class="f-a"/>
<path d="M194 139c-11-6-15-11-11-15 3-3 8-2 11 2 3-4 8-5 11-2 4 4 0 9-11 15z" class="f-w"/>
<path d="M168 106c-10-14 10-22 0-38M194 100c-10-14 10-22 0-40M220 106c-10-14 10-22 0-38" class="s-m" fill="none"/>
<g transform="translate(64 212) rotate(-25)"><ellipse rx="14" ry="9.5" class="f-i"/><path d="M-11 0c7-4 15 4 22 0" class="s-w" fill="none"/></g>
<g transform="translate(96 244) rotate(18)"><ellipse rx="12" ry="8" class="f-a"/><path d="M-9 0c6-3 12 3 18 0" class="s-w" fill="none"/></g>
<g transform="translate(330 224) rotate(35)"><ellipse rx="14" ry="9.5" class="f-i"/><path d="M-11 0c7-4 15 4 22 0" class="s-w" fill="none"/></g>
<g transform="translate(350 188) rotate(-12)"><ellipse rx="11" ry="7.5" class="f-a"/><path d="M-8 0c5-3 11 3 16 0" class="s-w" fill="none"/></g>
</svg>""",
    "study": """<svg viewBox="0 0 400 300" aria-hidden="true">
<circle cx="336" cy="66" r="66" class="f-w" opacity=".65"/><circle cx="40" cy="258" r="54" class="f-a" opacity=".1"/>
<g transform="rotate(-6 196 160)">
<rect x="92" y="64" width="212" height="178" rx="14" class="f-w s-i"/>
<path d="M92 78a14 14 0 0 1 14-14h16v178h-16a14 14 0 0 1-14-14z" class="f-a"/>
<path d="M140 104H284M140 134H284M140 164H284M140 194H284M140 224H284" class="s-l"/>
<path d="M144 214l36-30 32 10 34-52 38-36" class="s-a" fill="none"/>
<circle cx="246" cy="142" r="6" class="f-a"/><circle cx="284" cy="106" r="7" class="f-h s-i"/>
</g>
<g transform="translate(298 252) rotate(-52)">
<rect x="0" y="-9" width="118" height="18" rx="3" class="f-h s-i"/>
<path d="M0-9L-24 0 0 9z" class="f-w s-i"/><path d="M-24 0l9-3.5v7z" class="f-i"/>
<rect x="100" y="-9" width="18" height="18" rx="3" class="f-a s-i"/>
</g>
<text x="34" y="104" class="sym">π</text><text x="40" y="200" class="sym">√</text><text x="326" y="160" class="sym">x²</text>
</svg>""",
    "pilates": """<svg viewBox="0 0 400 300" aria-hidden="true">
<circle cx="84" cy="70" r="60" class="f-w" opacity=".65"/><circle cx="352" cy="44" r="10" class="f-a" opacity=".35"/><circle cx="318" cy="84" r="5" class="f-a" opacity=".35"/>
<path d="M54 240l206-34 90 30-206 36z" class="f-a"/><path d="M144 272l206-36v9l-206 36z" class="f-i" opacity=".22"/>
<ellipse cx="146" cy="170" rx="52" ry="56" fill="none" class="s-r"/>
<rect x="85" y="154" width="14" height="32" rx="7" class="f-i"/><rect x="193" y="154" width="14" height="32" rx="7" class="f-i"/>
<circle cx="268" cy="184" r="44" class="f-w s-i"/>
<path d="M226 176c26 14 58 14 84-2M252 144c14 24 16 58 4 82" class="s-i" fill="none"/>
<path d="M352 252h34l-5 34h-24z" class="f-hl s-i"/>
<path d="M369 252c-14-22-12-46 0-64 12 18 14 42 0 64z" class="f-a"/>
<path d="M366 252c-26-8-36-28-34-46 18 4 32 22 34 46z" class="f-a" opacity=".75"/>
<path d="M372 252c22-12 28-32 24-48-16 6-26 26-24 48z" class="f-a" opacity=".6"/>
</svg>""",
}

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
body{font-family:Pretendard,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;background:var(--bg);color:var(--ink);line-height:1.6;font-size:16px;word-break:keep-all;overflow-wrap:break-word;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}
svg{display:block}
.i{width:24px;height:24px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;flex:none}
.wrap{width:100%;max-width:1080px;margin:0 auto;padding:0 20px}
.sample{background:var(--ink);color:var(--bg);font-size:12px;text-align:center;padding:6px 12px;letter-spacing:.01em}
.top{position:sticky;top:0;z-index:20;background:var(--bg);background:color-mix(in srgb,var(--bg) 88%,transparent);-webkit-backdrop-filter:saturate(1.4) blur(10px);backdrop-filter:saturate(1.4) blur(10px);border-bottom:1px solid var(--line)}
.top .wrap{display:flex;align-items:center;justify-content:space-between;height:62px}
.brand{display:flex;flex-direction:column;line-height:1.2}
.brand b{font-family:var(--head);font-size:19px;font-weight:700;letter-spacing:-.01em}
.brand small{font-size:10px;letter-spacing:.2em;color:var(--muted)}
.nav{display:none;gap:30px;font-size:15px;color:var(--muted)}
.nav a:hover{color:var(--ink)}
.pill{display:inline-flex;align-items:center;gap:6px;height:38px;padding:0 15px;border-radius:999px;background:var(--accent);color:var(--accent-ink);font-size:14px;font-weight:600}
.pill .i{width:17px;height:17px}
.hero{padding:34px 0 44px}
.hero .wrap{display:grid;gap:30px}
.eyebrow{display:inline-flex;align-items:center;gap:8px;font-size:13.5px;font-weight:600;color:var(--accent)}
.eyebrow:before{content:"";width:18px;height:2px;background:currentColor;border-radius:2px}
h1{font-family:var(--head);font-size:clamp(31px,8.4vw,54px);line-height:1.25;letter-spacing:-.025em;margin:14px 0;font-weight:700}
.lead{font-size:16.5px;color:var(--muted);max-width:34em}
.status{display:flex;flex-wrap:wrap;gap:8px;margin:22px 0 24px}
.chip{display:inline-flex;align-items:center;gap:7px;height:34px;padding:0 13px;border-radius:999px;background:var(--surface);border:1px solid var(--line);font-size:13.5px;font-weight:500}
.chip .i{width:16px;height:16px;color:var(--muted)}
.dot{width:8px;height:8px;border-radius:50%;background:#A1A1AA}
.dot.on{background:#16A34A;box-shadow:0 0 0 3px rgba(22,163,74,.18)}
.cta{display:grid;gap:10px}
.btn{display:flex;align-items:center;justify-content:center;gap:8px;min-height:56px;padding:0 22px;border-radius:15px;font-size:16.5px;font-weight:700;transition:transform .15s}
.btn:active{transform:scale(.98)}
.btn .i{width:20px;height:20px}
.btn.primary{background:var(--accent);color:var(--accent-ink);box-shadow:0 10px 22px -10px var(--accent)}
.btn.ghost{background:var(--surface);border:1.5px solid var(--line)}
.art{border-radius:28px;background:var(--accent-soft);overflow:hidden;aspect-ratio:4/3}
.art svg{width:100%;height:100%}
.art img{display:block;width:100%;height:100%;object-fit:cover}
.ph{display:grid;place-items:center;align-content:center;gap:10px;color:var(--accent);font-size:15px;font-weight:600;text-align:center;border:2px dashed color-mix(in srgb,var(--accent) 35%,transparent)}
.ph .i{width:36px;height:36px}
.gallery{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.gallery img{display:block;width:100%;aspect-ratio:1;object-fit:cover;border-radius:14px;background:var(--line)}
.f-a{fill:var(--accent)}.f-i{fill:var(--ink)}.f-w{fill:var(--surface)}.f-l{fill:var(--line)}.f-h{fill:var(--hl)}.f-hl{fill:var(--hl)}
.s-i{stroke:var(--ink);stroke-width:3;stroke-linejoin:round;stroke-linecap:round}
.s-m{stroke:var(--muted);stroke-width:3;stroke-linecap:round;opacity:.55}
.s-w{stroke:var(--surface);stroke-width:2;stroke-linecap:round}
.s-l{stroke:var(--line);stroke-width:2}
.s-a{stroke:var(--accent);stroke-width:4.5;stroke-linecap:round;stroke-linejoin:round}
.s-r{stroke:var(--ink);stroke-width:9}
.sym{font:700 34px Pretendard,sans-serif;fill:var(--accent)}
.notice{display:flex;gap:14px;align-items:flex-start;padding:18px 20px;border-radius:18px;background:var(--ink);color:var(--bg)}
.notice .i{color:var(--hl);margin-top:1px}
.notice b{display:block;font-size:16px;margin-bottom:2px}
.notice p{font-size:14.5px;opacity:.82}
section{padding:56px 0}
[id]{scroll-margin-top:72px}
.sec-head{margin-bottom:26px}
.kicker{font-size:12.5px;font-weight:700;letter-spacing:.14em;color:var(--accent)}
.sec-head h2{font-family:var(--head);font-size:clamp(25px,6.6vw,38px);line-height:1.3;letter-spacing:-.02em;margin-top:8px}
.sec-head p{color:var(--muted);margin-top:8px}
.feats{display:grid;gap:12px}
.feat{display:flex;gap:16px;align-items:flex-start;padding:20px;border-radius:18px;background:var(--surface);border:1px solid var(--line)}
.ic{display:grid;place-items:center;width:48px;height:48px;border-radius:14px;background:var(--accent-soft);color:var(--accent);flex:none}
.feat h3{font-size:17px;font-weight:700;margin-bottom:3px}
.feat p{font-size:14.5px;color:var(--muted)}
.alt{background:var(--surface);border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.about{display:grid;gap:22px}
.about .who{display:flex;align-items:center;gap:14px}
.avatar{display:grid;place-items:center;width:64px;height:64px;border-radius:50%;background:var(--accent-soft);color:var(--accent);font-family:var(--head);font-size:26px;font-weight:700;flex:none}
.about .who b{display:block;font-size:16px}
.about .who span{font-size:13.5px;color:var(--muted)}
.about blockquote{font-family:var(--head);font-size:clamp(21px,5.4vw,28px);line-height:1.45;letter-spacing:-.015em}
.about p{color:var(--muted);font-size:15.5px}
.menu{display:grid;gap:34px}
.group h3{display:flex;align-items:center;gap:12px;font-size:13.5px;font-weight:700;color:var(--muted);letter-spacing:.04em;margin-bottom:4px}
.group h3:after{content:"";flex:1;height:1px;background:var(--line)}
.item{padding:14px 0;border-bottom:1px dashed var(--line)}
.item:last-child{border-bottom:0}
.item .row{display:flex;align-items:baseline;gap:8px}
.item .nm{font-size:17px;font-weight:600}
.badge{font-size:11.5px;font-weight:700;padding:3px 8px;border-radius:6px;background:var(--accent);color:var(--accent-ink);white-space:nowrap;align-self:center}
.item .sp{flex:1}
.item .pr{font-size:16.5px;font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap}
.item .ds{font-size:14px;color:var(--muted);margin-top:2px}
.note{font-size:13px;color:var(--muted);margin-top:18px}
.steps{display:grid;gap:12px;counter-reset:s}
.step{display:flex;gap:16px;align-items:flex-start;padding:18px 20px;border-radius:18px;background:var(--bg);border:1px solid var(--line)}
.step:before{counter-increment:s;content:counter(s);display:grid;place-items:center;width:34px;height:34px;border-radius:50%;background:var(--accent);color:var(--accent-ink);font-weight:700;font-size:15px;flex:none}
.step b{display:block;font-size:16.5px}
.step p{font-size:14.5px;color:var(--muted)}
.reviews{display:grid;grid-auto-flow:column;grid-auto-columns:84%;gap:12px;overflow-x:auto;scroll-snap-type:x mandatory;padding:4px 20px 12px;margin:0 -20px;scrollbar-width:none}
.reviews::-webkit-scrollbar{display:none}
.rv{scroll-snap-align:center;padding:22px;border-radius:18px;background:var(--surface);border:1px solid var(--line);display:flex;flex-direction:column;gap:14px}
.stars{display:flex;gap:2px;color:#F5A524}
.stars .i{width:17px;height:17px}
.rv q{font-size:15.5px;quotes:none}
.rv .by{font-size:13px;color:var(--muted);margin-top:auto}
.info{display:grid;gap:14px}
.card{padding:22px;border-radius:18px;background:var(--surface);border:1px solid var(--line)}
.card h3{display:flex;align-items:center;gap:8px;font-size:16.5px;font-weight:700;margin-bottom:10px}
.card h3 .i{width:20px;height:20px;color:var(--accent)}
.hours{list-style:none}
.hours li{display:flex;justify-content:space-between;gap:12px;padding:9px 0;border-bottom:1px solid var(--line);font-size:15px}
.hours li:last-child{border-bottom:0}
.hours li.today{font-weight:700}
.hours li.today span:first-child:after{content:"오늘";margin-left:8px;font-size:11px;font-weight:700;padding:2px 7px;border-radius:6px;background:var(--accent);color:var(--accent-ink);vertical-align:2px}
.hours .off{color:var(--muted)}
.addr{font-size:16.5px;font-weight:600}
.copy{margin-left:4px;font:600 13px Pretendard,sans-serif;color:var(--accent);background:none;border:0;cursor:pointer;padding:4px}
.ways{list-style:none;margin:10px 0 16px;display:grid;gap:5px}
.ways li{display:flex;gap:8px;font-size:14.5px;color:var(--muted)}
.ways li:before{content:"·";font-weight:700;color:var(--accent)}
.maps{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.maps a{display:flex;align-items:center;justify-content:center;gap:6px;height:48px;border-radius:12px;border:1.5px solid var(--line);font-size:14.5px;font-weight:600;background:var(--bg)}
.maps .i{width:18px;height:18px}
.faq details{border-bottom:1px solid var(--line)}
.faq summary{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:18px 0;font-size:16px;font-weight:600;cursor:pointer;list-style:none}
.faq summary::-webkit-details-marker{display:none}
.faq summary:after{content:"+";font-size:24px;font-weight:400;line-height:1;color:var(--accent);transition:transform .2s}
.faq details[open] summary:after{transform:rotate(45deg)}
.faq details p{padding:0 0 18px;color:var(--muted);font-size:15px}
.final{padding:12px 0 64px}
.final .box{padding:36px 24px;border-radius:26px;background:var(--accent);color:var(--accent-ink);text-align:center}
.final h2{font-family:var(--head);font-size:clamp(24px,6.2vw,36px);line-height:1.3;letter-spacing:-.02em}
.final p{opacity:.88;margin:10px auto 24px;max-width:30em}
.final .btn{background:var(--accent-ink);color:var(--accent);max-width:360px;margin:0 auto}
footer{padding:28px 0 124px;font-size:12.5px;color:var(--muted);border-top:1px solid var(--line)}
footer p+p{margin-top:4px}
.bar{position:fixed;left:0;right:0;bottom:0;z-index:30;display:grid;grid-template-columns:1fr 1fr 1.5fr;gap:8px;padding:10px 12px calc(10px + env(safe-area-inset-bottom));background:var(--surface);background:color-mix(in srgb,var(--surface) 92%,transparent);-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);border-top:1px solid var(--line)}
.bar a{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;height:54px;border-radius:13px;font-size:12px;font-weight:600}
.bar a .i{width:21px;height:21px}
.bar a.main{flex-direction:row;gap:7px;background:var(--accent);color:var(--accent-ink);font-size:15px;font-weight:700}
@media (min-width:900px){
.nav{display:flex}
.hero{padding:72px 0 84px}
.hero .wrap{grid-template-columns:1.05fr .95fr;align-items:center;gap:60px}
.cta{grid-template-columns:auto auto;justify-content:start}
section{padding:88px 0}
.feats{grid-template-columns:repeat(3,1fr);gap:16px}
.feat{flex-direction:column;padding:28px}
.about{grid-template-columns:.9fr 1.1fr;align-items:center;gap:56px}
.menu{grid-template-columns:1fr 1fr;gap:30px 60px}
.steps{grid-template-columns:repeat(auto-fit,minmax(200px,1fr))}
.step{flex-direction:column}
.reviews{grid-auto-flow:row;grid-template-columns:repeat(3,1fr);overflow:visible;margin:0;padding:0}
.info{grid-template-columns:1fr 1fr;gap:16px}
.gallery{grid-template-columns:repeat(4,1fr);gap:12px}
.final .box{padding:60px}
.bar{display:none}
footer{padding-bottom:40px}
}
"""

JS = """
(function(){
var H=%HOURS%,W=%WORDS%,K=["sun","mon","tue","wed","thu","fri","sat"];
var p={};new Intl.DateTimeFormat("en-US",{timeZone:"Asia/Seoul",weekday:"short",hour:"2-digit",minute:"2-digit",hour12:false}).formatToParts(new Date()).forEach(function(x){p[x.type]=x.value});
var d={Sun:0,Mon:1,Tue:2,Wed:3,Thu:4,Fri:5,Sat:6}[p.weekday],t=(parseInt(p.hour,10)%24)*60+parseInt(p.minute,10),day=K[d];
function m(s){var a=s.split(":");return a[0]*60+ +a[1]}
var li=document.querySelector('.hours li[data-day="'+day+'"]');if(li)li.className="today";
var R=H[day]||[],msg=R.length?W.closed:W.off,on=false;
for(var i=0;i<R.length;i++){var a=m(R[i][0]),b=m(R[i][1]);if(b<=a)b+=1440;
if(t>=a&&t<b){on=true;msg=W.open+" · "+R[i][1]+"까지";break}
if(t<a){msg=R[i][0]+W.opens;break}}
var el=document.getElementById("open-status");
if(el){el.querySelector(".tx").textContent=msg;if(on)el.querySelector(".dot").classList.add("on")}
var c=document.querySelector(".copy");
if(c)c.addEventListener("click",function(){if(!navigator.clipboard)return;navigator.clipboard.writeText(c.getAttribute("data-addr")).then(function(){c.textContent="복사됨";setTimeout(function(){c.textContent="주소 복사"},1500)})});
})();
"""


def e(s):
    """글자를 HTML에 안전하게 넣고, 줄바꿈은 <br>로."""
    return escape(str(s)).replace("\n", "<br>")


def icon(name):
    return f'<svg class="i" viewBox="0 0 24 24" aria-hidden="true">{ICONS[name]}</svg>'


def price(v):
    return f"{v:,}원" if isinstance(v, int) else e(v)


def parse_hours(raw):
    """{"mon": "08:00-21:00, 22:00-23:00" | "휴무"} → {"mon": [["08:00","21:00"], ...]}"""
    out = {}
    for key, _ in DAYS:
        val = (raw or {}).get(key, "휴무")
        ranges = []
        for part in str(val).split(","):
            part = part.strip()
            if "-" in part and part[0].isdigit():
                a, b = (x.strip() for x in part.split("-", 1))
                ranges.append([a, b])
        out[key] = ranges
    return out


def tel(phone):
    return "tel:" + "".join(ch for ch in phone if ch.isdigit() or ch == "+")


def maps(query):
    q = quote(query)
    return f"https://map.naver.com/p/search/{q}", f"https://map.kakao.com/link/search/{q}"


def build(d, base_url=None):
    th = THEMES[d.get("theme", "warm")]
    head_font = "'Gowun Batang',serif" if th["head"] == "serif" else "Pretendard,sans-serif"
    hours = parse_hours(d.get("hours"))
    words = {**DEFAULT_WORDS, **d.get("status_words", {})}
    naver, kakao = maps(d.get("map_query") or d["address"])
    cta = d["cta"]
    cta2 = d.get("cta2")
    menu_id = "menu"
    title = d.get("seo_title") or d["name"]
    desc = d.get("seo_desc") or d.get("lead", "")

    css_vars = (f":root{{--bg:{th['bg']};--surface:{th['surface']};--ink:{th['ink']};--muted:{th['muted']};"
                f"--line:{th['line']};--accent:{th['accent']};--accent-ink:{th['accent_ink']};"
                f"--accent-soft:{th['accent_soft']};--hl:{th['hl']};--head:{head_font}}}")
    favicon = ("data:image/svg+xml," + quote(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="16" fill="{th["accent"]}"/>'
        f'<text x="32" y="44" font-size="34" text-anchor="middle" fill="#fff" font-family="sans-serif" font-weight="700">{escape(d["name"][0])}</text></svg>'))

    og_img = ""
    if base_url:
        og_img = (f'<meta property="og:image" content="{escape(base_url.rstrip("/"))}/og.png">'
                  f'<meta property="og:url" content="{escape(base_url)}">')

    schema = {
        "@context": "https://schema.org", "@type": d.get("schema_type", "LocalBusiness"),
        "name": d["name"], "description": desc, "telephone": d.get("phone", ""), "address": d["address"],
        "openingHours": [f"{SCHEMA_DAYS[k]} {a}-{b}" for k, rs in hours.items() for a, b in rs],
    }
    if base_url:
        schema["url"] = base_url

    out = []
    w = out.append
    w('<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">')
    w('<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">')
    w(f"<title>{e(title)}</title><meta name=\"description\" content=\"{escape(desc)}\">")
    w(f'<meta property="og:type" content="website"><meta property="og:title" content="{escape(title)}">'
      f'<meta property="og:description" content="{escape(desc)}">{og_img}')
    w(f'<meta name="theme-color" content="{th["bg"]}"><link rel="icon" href="{favicon}">')
    w('<link rel="preconnect" href="https://cdn.jsdelivr.net">'
      '<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css">')
    if th["head"] == "serif":
        w('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Gowun+Batang:wght@400;700&display=swap">')
    w(f"<style>{css_vars}{CSS}</style>")
    w(f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script></head><body>')

    if d.get("banner"):
        w(f'<div class="sample">{e(d["banner"])}</div>')
    elif d.get("sample"):
        w('<div class="sample">포트폴리오용 샘플 페이지입니다 · 가상의 가게예요</div>')

    # 상단 막대
    nav = [("#about" if d.get("about") else "#feat", "소개"), (f"#{menu_id}", d.get("menu_title", "메뉴"))]
    if d.get("reviews"):
        nav.append(("#reviews", "후기"))
    nav.append(("#info", "오시는 길"))
    w('<header class="top"><div class="wrap"><a class="brand" href="#">'
      f'<b>{e(d["name"])}</b>' + (f'<small>{e(d["name_en"])}</small>' if d.get("name_en") else "") + "</a>"
      '<nav class="nav">' + "".join(f'<a href="{h}">{e(t)}</a>' for h, t in nav) + "</nav>"
      f'<a class="pill" href="{tel(d["phone"])}">{icon("phone")}전화</a></div></header>')

    # 첫 화면
    w('<main><section class="hero"><div class="wrap"><div>')
    w(f'<span class="eyebrow">{e(d["eyebrow"])}</span><h1>{e(d["headline"])}</h1><p class="lead">{e(d["lead"])}</p>')
    w('<div class="status"><span class="chip" id="open-status"><span class="dot"></span><span class="tx">영업시간 확인</span></span>')
    if d.get("short_location"):
        w(f'<span class="chip">{icon("pin")}{e(d["short_location"])}</span>')
    w("</div><div class=\"cta\">")
    w(f'<a class="btn primary" href="{escape(cta["href"])}">{icon(cta.get("icon", "chat"))}{e(cta["label"])}</a>')
    if cta2:
        w(f'<a class="btn ghost" href="{escape(cta2["href"])}">{icon(cta2.get("icon", "arrow"))}{e(cta2["label"])}</a>')
    w("</div></div>")
    if d.get("hero_image"):
        w(f'<div class="art"><img src="{escape(d["hero_image"])}" alt="{escape(d["name"])}"></div>')
    elif d.get("illustration") in ART:
        w(f'<div class="art">{ART[d["illustration"]]}</div>')
    elif d.get("placeholder"):
        w(f'<div class="art ph">{icon("camera")}<span>{e(d.get("placeholder_text", "사장님 가게 사진이 들어가요"))}</span></div>')
    w("</div></section>")

    if d.get("notice"):
        n = d["notice"]
        w(f'<div class="wrap"><div class="notice">{icon("megaphone")}<div><b>{e(n["title"])}</b><p>{e(n["text"])}</p></div></div></div>')

    # 특징
    if d.get("features"):
        w('<section id="feat"><div class="wrap"><div class="feats">')
        for f in d["features"]:
            w(f'<div class="feat"><span class="ic">{icon(f.get("icon", "check"))}</span><div><h3>{e(f["title"])}</h3><p>{e(f["text"])}</p></div></div>')
        w("</div></div></section>")

    # 소개
    if d.get("about"):
        a = d["about"]
        w('<section id="about" class="alt"><div class="wrap about"><div>')
        w(f'<span class="kicker">{e(a.get("kicker", "ABOUT"))}</span>')
        w(f'<blockquote style="margin-top:12px">{e(a["title"])}</blockquote></div><div>')
        w(f'<p>{e(a["text"])}</p>')
        if a.get("name"):
            w(f'<div class="who" style="margin-top:20px"><span class="avatar">{e(a.get("initial", d["name"][0]))}</span>'
              f'<div><b>{e(a["name"])}</b><span>{e(a.get("role", ""))}</span></div></div>')
        w("</div></div></section>")

    # 메뉴·수업·가격
    if d.get("menu"):
        w(f'<section id="{menu_id}"><div class="wrap"><div class="sec-head"><span class="kicker">{e(d.get("menu_kicker", "MENU"))}</span>'
          f'<h2>{e(d.get("menu_title", "메뉴"))}</h2>' + (f'<p>{e(d["menu_lead"])}</p>' if d.get("menu_lead") else "") + '</div><div class="menu">')
        for g in d["menu"]:
            w(f'<div class="group"><h3>{e(g["group"])}</h3>')
            for it in g["items"]:
                badge = f'<span class="badge">{e(it["badge"])}</span>' if it.get("badge") else ""
                ds = f'<p class="ds">{e(it["desc"])}</p>' if it.get("desc") else ""
                w(f'<div class="item"><div class="row"><span class="nm">{e(it["name"])}</span>{badge}<span class="sp"></span>'
                  f'<span class="pr">{price(it["price"])}</span></div>{ds}</div>')
            w("</div>")
        w("</div>")
        if d.get("menu_note"):
            w(f'<p class="note">{e(d["menu_note"])}</p>')
        w("</div></section>")

    # 사진 모음
    if d.get("gallery"):
        w(f'<section id="photos"><div class="wrap"><div class="sec-head"><span class="kicker">PHOTO</span><h2>{e(d.get("gallery_title", "가게 둘러보기"))}</h2></div><div class="gallery">')
        for g in d["gallery"]:
            src, alt = (g, d["name"]) if isinstance(g, str) else (g["src"], g.get("alt", d["name"]))
            w(f'<img src="{escape(src)}" alt="{escape(alt)}" loading="lazy">')
        w("</div></div></section>")

    # 진행 순서
    if d.get("steps"):
        s = d["steps"]
        w(f'<section class="alt"><div class="wrap"><div class="sec-head"><span class="kicker">{e(s.get("kicker", "HOW"))}</span><h2>{e(s["title"])}</h2></div><div class="steps">')
        for st in s["items"]:
            w(f'<div class="step"><div><b>{e(st["title"])}</b><p>{e(st["text"])}</p></div></div>')
        w("</div></div></section>")

    # 후기
    if d.get("reviews"):
        w(f'<section id="reviews"><div class="wrap"><div class="sec-head"><span class="kicker">REVIEW</span><h2>{e(d.get("reviews_title", "손님들이 남긴 말"))}</h2></div><div class="reviews">')
        stars = '<div class="stars">' + icon("star") * 5 + "</div>"
        for r in d["reviews"]:
            w(f'<figure class="rv">{stars}<q>{e(r["text"])}</q><figcaption class="by">{e(r["who"])}</figcaption></figure>')
        w("</div></div></section>")

    # 시간·위치
    w('<section id="info" class="alt"><div class="wrap"><div class="sec-head"><span class="kicker">VISIT</span><h2>찾아오시는 길</h2></div><div class="info">')
    w(f'<div class="card"><h3>{icon("clock")}{e(d.get("hours_title", "영업시간"))}</h3><ul class="hours">')
    for key, label in DAYS:
        rs = hours[key]
        val = ", ".join(f"{a} – {b}" for a, b in rs) if rs else f'<span class="off">{e(d.get("off_word", "휴무"))}</span>'
        w(f'<li data-day="{key}"><span>{label}</span><span>{val}</span></li>')
    w("</ul>" + (f'<p class="note" style="margin-top:10px">{e(d["hours_note"])}</p>' if d.get("hours_note") else "") + "</div>")
    w(f'<div class="card"><h3>{icon("pin")}위치</h3><p class="addr">{e(d["address"])}'
      f'<button class="copy" type="button" data-addr="{escape(d["address"])}">주소 복사</button></p>')
    if d.get("ways"):
        w('<ul class="ways">' + "".join(f"<li>{e(x)}</li>" for x in d["ways"]) + "</ul>")
    w(f'<div class="maps"><a href="{naver}" target="_blank" rel="noopener">{icon("nav")}네이버 지도</a>'
      f'<a href="{kakao}" target="_blank" rel="noopener">{icon("nav")}카카오맵</a></div></div>')
    w("</div></div></section>")

    # 자주 묻는 질문
    if d.get("faq"):
        w('<section class="faq"><div class="wrap"><div class="sec-head"><span class="kicker">FAQ</span><h2>자주 묻는 질문</h2></div>')
        for q in d["faq"]:
            w(f'<details><summary>{e(q["q"])}</summary><p>{e(q["a"])}</p></details>')
        w("</div></section>")

    # 마지막 행동 유도
    fin = d.get("final")
    if fin:
        w(f'<section class="final"><div class="wrap"><div class="box"><h2>{e(fin["title"])}</h2><p>{e(fin["text"])}</p>'
          f'<a class="btn" href="{escape(fin.get("href", cta["href"]))}">{icon(cta.get("icon", "chat"))}{e(fin.get("label", cta["label"]))}</a></div></div></section>')
    w("</main>")

    w('<footer><div class="wrap">' + "".join(f"<p>{e(x)}</p>" for x in d.get("footer", [])) + "</div></footer>")

    # 휴대폰 아래 고정 버튼
    w(f'<nav class="bar" aria-label="바로가기"><a href="{tel(d["phone"])}">{icon("phone")}전화</a>'
      f'<a href="{naver}" target="_blank" rel="noopener">{icon("nav")}길찾기</a>'
      f'<a class="main" href="{escape(cta["href"])}">{icon(cta.get("icon", "chat"))}{e(cta.get("short", cta["label"]))}</a></nav>')

    js = JS.replace("%HOURS%", json.dumps(hours)).replace("%WORDS%", json.dumps(words, ensure_ascii=False))
    w(f"<script>{js}</script></body></html>")
    return "".join(out)


def copy_images(d, src_dir, dest):
    """JSON에 적힌 사진 경로(JSON 파일 기준)를 결과 폴더 images/ 로 복사하고 경로를 바꾼다."""
    def one(src):
        if src.startswith(("http://", "https://", "images/")):
            return src
        f = (src_dir / src).resolve()
        (dest / "images").mkdir(parents=True, exist_ok=True)
        (dest / "images" / f.name).write_bytes(f.read_bytes())
        return f"images/{f.name}"
    if d.get("hero_image"):
        d["hero_image"] = one(d["hero_image"])
    if d.get("gallery"):
        d["gallery"] = [one(g) if isinstance(g, str) else {**g, "src": one(g["src"])} for g in d["gallery"]]
    return d


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("data", nargs="+", help="가게 정보 JSON 파일(여러 개 가능)")
    ap.add_argument("--out", help="결과 폴더 (기본: out/<slug>)")
    ap.add_argument("--base-url", help="올릴 주소. 주면 카톡 미리보기 이미지(og.png) 주소를 넣는다")
    args = ap.parse_args()
    for path in args.data:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        dest = Path(args.out) if args.out else HERE / "out" / d["slug"]
        dest.mkdir(parents=True, exist_ok=True)
        copy_images(d, Path(path).resolve().parent, dest)
        (dest / "index.html").write_text(build(d, args.base_url), encoding="utf-8")
        print(f"{d['name']} → {dest / 'index.html'}")


if __name__ == "__main__":
    sys.exit(main())
