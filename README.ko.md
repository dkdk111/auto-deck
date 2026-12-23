# auto-deck

발표를 함께 만드는 Claude Code 스킬입니다. 지금 어디까지 준비됐는지 파악하고, 흐름과 장별 구성을 동의받은 뒤, 제작은 혼자 끝냅니다.

[English](README.md)

## 생성 사례

두 덱 모두 짧은 메모 하나로 이 스킬이 만든 것입니다. 메모 속 팀과 사실은 지어낸 것이고, 사진은 생성한 그림입니다.

### 한국어

입력: [input.md](docs/examples/ko/input.md)와 "발표자료 만들어줘".

![한국어 덱 넘기는 모습](docs/examples/ko/demo.gif)

![한국어 덱 전체 장](docs/examples/ko/grid.jpg)

[PDF](docs/examples/ko/deck.pdf) · [HTML](docs/examples/ko/deck.html) (내려받아 브라우저로 열기)

### 영어

입력: [input.md](docs/examples/en/input.md)와 "Make me a slide deck from notes.md".

![영어 덱 넘기는 모습](docs/examples/en/demo.gif)

![영어 덱 전체 장](docs/examples/en/grid.jpg)

[PDF](docs/examples/en/deck.pdf) · [HTML](docs/examples/en/deck.html)

## 사용 방법

### 1. 준비물 확인

- Claude Code
- Python 3.9 이상
- Google Chrome
- 그림 생성용(권장): [ego lite](https://lite.ego.app/)와 그 안의 ChatGPT 로그인. 없으면 가진 사진, 캡처, 직접 그린 도형으로 만듭니다.

### 2. 설치

Claude Code 안에서 입력합니다.

```
/plugin marketplace add dkdk111/auto-deck
```

```
/plugin install auto-deck@auto-deck
```

### 3. 시작

자료가 있는 폴더에서 Claude Code를 열고 말합니다.

```
발표자료 만들어줘
```

자료도 주제도 없어도 됩니다. 거기서부터 시작합니다.

### 4. 질문에 답하기

모든 질문은 추천 하나가 표시된 객관식이고 "기타"로 직접 쓸 수 있습니다. "추천대로"라고만 해도 진행합니다.

### 5. 흐름과 장별 구성 확인

전체 흐름을 먼저, 그다음 장마다 메시지 하나씩 정리한 표를 봅니다. 장 번호로 수정을 말하면 됩니다.

### 6. 분위기 고르기

내 내용으로 만든 견본 3가지 중에서 고릅니다.

### 7. 기다리기

그림, 장, 도표, 움직임을 만들고 스스로 점검합니다. 패키지는 동의한 뒤에만 `~/.auto-deck/venv`에 설치합니다.

### 8. 발표하기

| 결과물 | 쓰임 |
|---|---|
| `산출물/<이름>.html` | 발표. 화살표 키로 넘기고 `P` 발표자 화면, `F` 전체 화면 |
| `산출물/<이름>.pdf` | 공유 |
| 발표 대본, 예상 질문 | 연습 |
| `기획/` | 결정과 출처 기록 |

### 9. 고치기

"3번 장은 비교로 바꿔 줘"처럼 말하면 고쳐서 다시 만듭니다.

### 업데이트와 삭제

```
/plugin marketplace update auto-deck
```

```
/plugin uninstall auto-deck@auto-deck
```

## 어떤 덱이 나오나

- 한 장에 메시지 하나.
- 디자인 컨벤션은 엄격히, 표현은 자유롭게. 색, 글꼴, 그림 화풍은 고정하고 배치와 움직임은 장마다 새로 짓습니다.
- 이미지가 주재료입니다. 가진 것을 먼저 쓰고, 필요하면 하나의 화풍으로 생성합니다.
- 숫자는 원문을 직접 확인한 것만 씁니다.

## 알아 둘 것

- 전체 흐름은 macOS에서만 시험했습니다. 윈도우와 리눅스는 배포 검사만 통과했고 덱을 끝까지 만드는 것은 해 보지 않았습니다.
- 파일은 내 컴퓨터에 남고, 묻지 않고 올리거나 공개하지 않습니다.
- 그림 생성은 내 브라우저의 ChatGPT 웹을 조작합니다. 서비스 약관을 확인하고 쓰세요.
- PowerPoint 내보내기는 없고, PDF 쪽은 그림이라 글자 검색이 안 됩니다.
- 모핑, 캔버스, 상호작용은 장마다 직접 만들므로 발표 전에 눌러 보세요.
- 생성된 내용은 틀릴 수 있으니 발표 전에 확인하세요.

## 개발

```
.claude-plugin/     플러그인과 마켓플레이스 정보
skills/auto-deck/   SKILL.md, references, scripts, engine
tests/              배포 검사
```

```bash
python3 -m unittest discover -s tests
```

## 라이선스

MIT. 동봉한 Pretendard 글꼴은 SIL Open Font License 1.1입니다. [NOTICE](NOTICE.md)를 보세요.
