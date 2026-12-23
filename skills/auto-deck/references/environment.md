# 환경 준비

`doctor.py`의 `FAIL` 항목만 처리한다. 설치는 사용자에게 무엇을 어디서 받는지 알리고 승인받은 뒤 한다.

## Python 패키지

승인받은 뒤 전용 가상환경을 만든다.

```bash
python3 <SKILL>/scripts/doctor.py --setup
```

`~/.auto-deck/venv`에 playwright, pillow, fonttools, brotli를 설치한다. 브라우저는 내려받지 않고 설치된 Chrome을 쓴다.

## Google Chrome

없으면 https://www.google.com/chrome/ 에서 설치해 달라고 요청한다.

## ego lite (이미지 생성용 브라우저)

1. `ego-browser`라는 스킬이 이 환경에 있으면 그 설치 안내를 먼저 따른다.
2. 없으면 공식 사이트 https://lite.ego.app/ 를 알려 주고 운영체제에 맞는 설치 파일을 받아 설치해 달라고 요청한다. 지원하지 않는 운영체제면 그림 생성 없이 진행할지 묻는다.
3. 첫 실행 안내(온보딩)를 사용자가 끝내야 `ego-browser` 명령이 생긴다. 끝냈다는 답을 기다린다.
4. 확인한다.

```bash
ego-browser skill
```

맥에서 명령을 못 찾으면 `~/.local/bin`이 PATH에 있는지 본다. 윈도우는 `~/.local/share/ego/active_version_dir`을 본다. 새로 연 터미널에서만 보일 수 있다. 설치 직후에는 `doctor.py`를 다시 돌려 확인한다.

## ChatGPT 로그인

ego lite 창에서 https://chatgpt.com 에 사용자가 직접 로그인한다. 비밀번호를 받거나 대신 입력하지 않는다. 로그인 여부는 첫 그림 생성 결과가 `login_required`인지로 확인되므로, 장별 구성에 동의받은 직후에 설치와 로그인을 한 번에 요청한다.

## 그림 없이 진행

사용자가 ego lite나 ChatGPT를 쓰지 않겠다고 하면 그림 단계를 건너뛰고 글자, 도형, 데이터로 만든다. 보고에 적는다.
