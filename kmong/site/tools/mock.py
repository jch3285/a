#!/usr/bin/env python3
"""결제 전 무료 시안: 가게 정보 몇 줄로 "우리 가게 첫 화면" 이미지를 만든다.

    python3 tools/mock.py orders/행복분식.json        (예시: samples/mock-example.json)
      → orders/행복분식_시안.png   (휴대폰 첫 화면, 손님에게 보낼 이미지)
      → orders/행복분식_시안_PC.png (PC 화면)

JSON에는 아래만 있으면 된다. 나머지(전화·주소·영업시간 등)는 예시 값으로 채운다.
    {"slug": "haengbok-bunsik", "theme": "warm", "name": "행복분식",
     "eyebrow": "...", "headline": "...\\n...", "lead": "...",
     "cta": {"label": "전화로 포장 주문", "short": "전화 주문", "href": "#", "icon": "phone"}}
있으면 더 좋은 것: name_en, short_location, hours, cta2, illustration(coffee|study|pilates), hero_image(사진 경로).

orders/ 폴더는 손님 정보라서 저장소에 올리지 않는다(.gitignore).
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SITE))
import build  # noqa: E402

DEFAULTS = {
    "banner": "무료 시안이에요 · 문구와 사진은 확정 전 예시예요",
    "phone": "010-0000-0000",
    "address": "주소는 확정 후에 넣어요",
    "hours": {k: "10:00-21:00" for k, _ in build.DAYS},
    "placeholder": True,
}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src = Path(sys.argv[1]).resolve()
    d = {**DEFAULTS, **json.loads(src.read_text(encoding="utf-8"))}
    work = SITE / "tools" / ".tmp" / f"mock-{d['slug']}"
    work.mkdir(parents=True, exist_ok=True)
    build.copy_images(d, src.parent, work)
    (work / "index.html").write_text(build.build(d), encoding="utf-8")
    shots = work / "shots"
    subprocess.run(["node", str(SITE / "tools" / "render.js"), "shots", str(work / "index.html"), str(shots)], check=True)
    stem = src.with_suffix("")
    shutil.copy(shots / "hero.png", f"{stem}_시안.png")
    shutil.copy(shots / "desktop.png", f"{stem}_시안_PC.png")
    print(f"시안 → {stem}_시안.png, {stem}_시안_PC.png")


if __name__ == "__main__":
    main()
