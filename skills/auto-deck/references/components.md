# 표현 기법 참고

`engine/gallery/pages/`는 기법의 작동 예시이지 레이아웃 틀이 아니다. 배치는 [composition.md](composition.md)대로 장마다 새로 짓고, 여기서는 박자, 그래프, 강조를 거는 코드만 가져온다. 색은 `theme.css`의 `:root` 변수를 쓰니 취향을 바꾸면 따라 바뀐다. 각 부품이 기대는 공통 규칙(`h1`, `.area`, `.t36`, `[data-b]`)은 `engine/gallery/theme.css`에 있으니 덱 `theme.css`에 옮긴다.

| 파일 | 기법 | 쓰는 때 |
|---|---|---|
| 01_big_number | 큰 숫자 | 숫자 하나가 메시지 |
| 02_bar_chart | 막대 비교 | 크기 견주기. 높이는 `--w` |
| 03_line_chart | 추세 선 | 시간 변화. SVG `path`의 좌표를 값에 맞춰 계산 |
| 04_dot_100 | 점 100개 | 비율. `nth-child(-n+17)`의 수를 바꿈 |
| 05_before_after | 전과 후 | 두 박자 비교 |
| 06_step_spotlight | 단계 강조 | 전체를 보인 채 지금 단계만 진하게 |
| 07_timeline | 타임라인 | 시간 순서 |
| 08_card_grid | 카드 셋 | 나란한 사례 |
| 09_quote | 인용 | 원문 문장과 출처 |
| 10_prompt_box | 요청문 상자 | 청중이 복사해 갈 글 |
| 11_checklist | 할 일 | 끝의 행동 |
| 12_act_question | 막 질문 | 막을 열 때 |
| 13_canvas_hook | 장 안 스크립트 | 직접 그리고 박자에 잇기 |

막대와 선의 모양은 실제 값에서 계산한다. 눈대중으로 그리지 않는다. 갤러리의 글과 값은 예시이니 덱에 남기지 않는다.

갤러리를 보려면 새 덱 폴더에 `engine/gallery/`의 `pages/`, `theme.css`, `deck.json`을 복사하고 `engine/fonts/`의 글꼴을 `assets/fonts/`에 넣어 빌드한다.
