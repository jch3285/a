# deal-bot: 0원·가격오류 알림 + 쿠팡·배민·쿠팡이츠 특가 보고

GitHub Actions에서 무료로 돈다(공개 저장소). 쿠팡을 직접 뒤지지 않고, 사람들이 오류·특가를 먼저 올리는 핫딜 게시판(뽐뿌, 뽐뿌 쿠폰, 루리웹)을 지켜본다.

| 언제 | 무엇 |
|---|---|
| 10분마다 | 제목에 `오류`·`0원`·`100원`이 들어간 새 글 → 아이폰으로 바로 알림 |
| 매일 07:40 (한국시간) | 최근 24시간 쿠팡·배민·쿠팡이츠 특가를 가격 낮은 순으로 정리해 알림 |
| 원할 때 (오더) | Actions 탭 → deal-bot → Run workflow → `report` |

## 처음 한 번 설정

1. 아이폰에 **ntfy** 앱 설치 → `+` → 토픽 이름 입력 후 구독.
2. GitHub 저장소 → Settings → Secrets and variables → Actions → **New repository secret**
   - Name: `NTFY_TOPIC`
   - Secret: 1번에서 구독한 토픽 이름
3. 봇이 main 브랜치에 있어야 10분마다·매일 아침 자동 실행이 돈다.

## 알아둘 점

- 결과 표는 각 실행의 Summary 화면에도 남는다.
- 오류 가격 주문은 판매자가 취소할 수 있다.
- 공개 저장소는 60일 동안 커밋이 없으면 GitHub가 예약 실행을 멈춘다. 멈추면 Actions 탭에서 다시 켠다.
- 게시판이 막히면 `python3 deals/deal_bot.py --mode probe` 로 어느 곳이 열리는지 점검한다.
