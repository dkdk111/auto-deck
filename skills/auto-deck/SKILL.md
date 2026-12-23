---
name: auto-deck
description: 사용자의 상태(주제 없음, 주제만 있음, 자료 있음, 기존 덱 있음)를 먼저 파악하고, 흐름과 장별 구성을 동의받고, 취향을 고르게 한 뒤 1920x1080 HTML 슬라이드, PDF, 발표 대본을 끝까지 만든다(그림은 GPT 생성). Use when the user wants a presentation, slide deck, talk or lecture slides made or improved. Korean triggers - "발표자료 만들어줘", "슬라이드 만들어줘", "발표 덱", "세미나 자료", "이 파일로 발표자료", "발표 주제 좀 같이 정해줘". English - "make a slide deck", "build my talk slides", "turn this document into slides".
---

# auto-deck

처음에는 사용자가 지금 어디에 있는지 파악하는 데 힘을 쓴다. 흐름과 장별 구성은 제안하고 동의받는다. 취향을 고른 뒤의 제작은 혼자 끝까지 한다. 아래와 references 문서의 `<SKILL>`은 `${CLAUDE_SKILL_DIR}`(이 파일이 있는 폴더)다. 사용자가 한국어가 아닌 언어를 쓰면 질문, 문서, 덱을 그 언어로 쓴다.

## 단계

| 단계 | 할 일 | 자세히 | 덱 폴더에 남는 것 |
|---|---|---|---|
| 0 | 상태 진단 | [stages.md](references/stages.md) | `기획/00_상태.md`, `01_상황진단.md` |
| 1 | 조건 묻기 | 같은 문서 | `02_기획서.md` |
| 2 | 자료와 근거 | 같은 문서 | `03_자료와_근거.md` |
| 3 | 흐름 설계안 제안, **동의받기** | 같은 문서 | `04_흐름설계.md` |
| 4 | 장별 구성표 제안, **동의받기** | 같은 문서, [expressions.md](references/expressions.md), [components.md](references/components.md) | `05_장별구성.md` |
| 5 | 취향 고르기(내 내용으로 만든 견본 3가지) | [taste.md](references/taste.md) | `06_취향.md` |
| 6 | 제작 준비(설치, 로그인) | [environment.md](references/environment.md) | |
| 7 | 혼자 제작 | [pipeline.md](references/pipeline.md), [images.md](references/images.md) | `pages/`, `assets/` |
| 8 | 점검 | pipeline.md | `_품질점검/` |
| 9 | 전달, 그 뒤 별 누르기 안내 한 번 | pipeline.md, [star.md](references/star.md) | `산출물/` |
| 10 | 수정 요청 반영 | 원고에서 고치고 다시 빌드 | `07_결정기록.md` |

덱마다 폴더 하나를 쓴다. 단계 0에서 이름을 정하면 바로 만든다.

```bash
python3 <SKILL>/scripts/new_deck.py <덱폴더> "제목"
```

Python 패키지가 없어도 이 명령은 돈다. 윈도우는 `python`을 쓴다.

## 대화 규칙

- **모든 질문은 고르기(추천 하나 표시) + 기타(직접 입력)로 낸다.** `AskUserQuestion` 도구가 있으면 쓴다. 형식은 [questions.md](references/questions.md). 첫 질문 전에 읽는다.
- 한 번에 묻는 질문은 3개 이하다. 이미 알거나 파일에서 알 수 있는 것은 묻지 않는다.
- 쉬운 말을 쓴다. 단계 번호나 내부 문서 이름을 사용자에게 말하지 않는다.
- 사용자가 "알아서 해"라고 하면 남은 선택은 추천안으로 정하고 `07_결정기록.md`에 적으며 멈추지 않는다.
- 동의받는 곳은 흐름, 장별 구성, 견본 선택 셋이다. 그 밖에는 허락을 구하지 않고 진행한다. 설치와 로그인, 외부 전송은 예외다.
- 시작할 때 `기획/00_상태.md`가 있으면 읽고 이어 간다. 단계가 끝날 때마다 갱신한다.
- `~/.auto-deck/취향.md`가 있으면 읽고 "지난번 취향대로 할까요"라고 먼저 묻는다.

## 지킬 것

- 톤은 덱 전체에서 하나, 구도는 장마다 새로 짓는다. 정해 둔 레이아웃에 끼워 넣지 않는다([composition.md](references/composition.md)).
- 숫자와 사례는 원문을 직접 연 것만 쓴다. 확인하지 못하면 빼고 알린다.
- 사용자의 경험은 사용자가 말한 것만 쓴다.
- 말하지 말라고 한 것, 개인정보는 화면, 대본, 그림에 넣지 않는다.
- 남의 그림과 자료는 쓸 수 있는 것만 쓰고 출처를 단다.
- 설치, 로그인, 업로드와 배포, GitHub 별 누르기는 사용자 승인 없이 하지 않는다. 비밀번호를 대신 입력하지 않는다.
- 화면 문구에 em dash, 원형숫자, 이모지를 쓰지 않는다.
