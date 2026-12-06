#!/usr/bin/env bash
# 화면 캡처용 글꼴을 npm에서 받아 tools/.fonts 에 푼다 (한 번만 하면 됨).
# 이 환경에서는 글꼴 CDN이 막혀 있어서, render.js 가 CDN 요청을 이 파일들로 대신 채운다.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .fonts && cd .fonts
[ -d pretendard ] || { npm pack pretendard@1.3.9 --silent >/dev/null && mkdir pretendard && tar xzf pretendard-1.3.9.tgz -C pretendard && rm pretendard-1.3.9.tgz; }
[ -d gowun ] || { npm pack @fontsource/gowun-batang@5 --silent >/dev/null && mkdir gowun && tar xzf fontsource-gowun-batang-*.tgz -C gowun && rm fontsource-gowun-batang-*.tgz; }
echo "fonts ready: $(pwd)"
