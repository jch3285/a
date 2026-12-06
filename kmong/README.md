# kmong: 작은 가게 모바일 홈페이지 부업

크몽에서 가게·학원·1인 사업자에게 휴대폰용 홈페이지를 판다. 사장님(판매자)은 휴대폰으로 손님과 대화만 하고, 시안·제작·이미지는 Claude가 이 폴더의 도구로 만든다.

| 폴더 | 내용 |
|---|---|
| `copy/` | 크몽에 붙여 넣을 글. **`copy/0_시작하기.md`부터** |
| `등록도우미.html` | `copy/`의 글을 크몽 입력 칸 순서대로 모아 [복사] 버튼을 단 휴대폰용 페이지. `copy/`를 고치면 여기도 같이 고친다 (게시할 때는 이미지를 영문 이름으로 올린다. 파일 안의 `ASCII` 표 참고) |
| `images/` | 크몽에 올릴 이미지 (대표 이미지 652×488의 2배, 포트폴리오, 상세 이미지, QR 포스터 PDF) |
| `site/build.py` | 가게 정보 JSON → 홈페이지 `index.html` 한 파일 |
| `site/samples/` | 샘플 3종(카페·학원·필라테스) JSON과 시안용 예시 |
| `site/out/` | 빌드된 샘플 페이지 (`og.png` = 카톡 링크 미리보기) |
| `site/tools/` | 캡처(`render.js`), 무료 시안(`mock.py`), 크몽 이미지 일괄 생성(`make_images.py`) |

## 처음 한 번

```bash
cd kmong/site && bash tools/setup-fonts.sh
```

글꼴 CDN이 이 작업 환경에서 막혀 있어서, 화면 캡처 때는 npm에서 받은 글꼴로 대신 채운다. 만들어지는 홈페이지 자체는 CDN을 그대로 쓴다.

## 문의가 오면: 결제 전 무료 시안

1. `site/orders/<가게>.json` 작성 (`samples/mock-example.json` 형식, 몇 줄이면 됨)
2. `python3 tools/mock.py orders/<가게>.json` → `orders/<가게>_시안.png` (휴대폰 첫 화면), `_시안_PC.png`
3. 시안 이미지를 판매자에게 보내고, `copy/6_손님응대_문구.md`의 "시안을 보낼 때" 문구를 손님 가게에 맞게 고쳐 함께 전달

## 결제되면: 완성본

1. 손님 자료로 `orders/<가게>.json`을 `samples/*.json`처럼 다 채운다. 사진은 `orders/<가게>/` 에 두고 `hero_image`, `gallery`에 상대 경로로 적으면 `build.py`가 `out/` 쪽 `images/`로 복사한다.
2. `python3 build.py orders/<가게>.json --out orders/<가게>/site --base-url https://<주소>`
3. `node tools/render.js shots orders/<가게>/site/index.html orders/<가게>/shots` 로 확인
4. 표준 이상: QR 포스터(`make_images.py`의 `poster()` 참고)와 `og.png`
5. 무료 호스팅에 배포하고 주소·원본 zip·포스터 PDF를 판매자에게 전달

테마: `warm`(카페·식당·빵집), `trust`(학원·병원·사무소), `soft`(필라테스·네일·꽃집·공방). 그림: `coffee`, `study`, `pilates` (없으면 사진이나 자리표시).

## 지켜야 할 것

- `site/orders/`는 손님 정보라서 `.gitignore`에 있다. **이 저장소는 공개 저장소**라서 손님 정보, 판매용 파일은 커밋하지 않는다.
- 손님 페이지에는 손님이 준 내용만 넣는다. 후기·자격·수상 같은 것을 지어내지 않는다.
- 샘플은 "가상의 가게"라고 표시를 유지한다.
- 크몽 대표 이미지에 과장 문구(1위, 최저가), 할인 가격, 외부 연락처를 넣지 않는다.

## 아직 안 된 것

- 무료 호스팅 자동 배포: 첫 결제 때 판매자 계정을 만들고 연결한다. 후보는 Cloudflare Pages 무료 요금제 (Vercel 무료 요금제는 비상업용이라 쓰지 않는다). 이 작업 환경에서 해당 API 주소를 열어야 한다.
