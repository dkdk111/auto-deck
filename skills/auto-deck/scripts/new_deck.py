"""새 덱 폴더를 만든다(예시 장 없이, 글꼴 포함). 사용: new_deck.py <덱폴더> [제목]"""
import json
import shutil
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent / "engine"
FONT = "PretendardVariable.woff2"


def main():
    deck = Path(sys.argv[1])
    title = sys.argv[2] if len(sys.argv) > 2 else deck.name
    if (deck / "deck.json").exists():
        print("이미 덱이 있다:", deck)
        return 1
    for sub in ("pages", "assets/img", "assets/fonts", "기획", "산출물"):
        (deck / sub).mkdir(parents=True, exist_ok=True)
    shutil.copy2(ENGINE / "fonts" / FONT, deck / "assets/fonts" / FONT)
    css = (ENGINE / "example_deck" / "theme.css").read_text(encoding="utf-8")
    (deck / "theme.css").write_text(css + "\nbody{font-family:Pretendard,sans-serif}\n", encoding="utf-8")
    meta = {"title": title, "name": title.replace(" ", "_"),
            "fonts": [{"family": "Pretendard", "weight": "100 900", "file": "fonts/" + FONT}]}
    (deck / "deck.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    state = deck / "기획" / "00_상태.md"
    if not state.exists():
        state.write_text("# 진행 상태\n\n- 현재 단계: 0\n- 다음 할 일: 상태 진단\n", encoding="utf-8")
    print("만들었다:", deck, "(장 원고 형식은", ENGINE / "example_deck" / "pages", "참고)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
