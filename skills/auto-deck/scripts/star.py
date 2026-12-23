"""별 누르기 상태. 사용: star.py status | yes | no. yes는 사용자가 분명히 동의했을 때만 실행한다."""
import shutil
import subprocess
import sys
from pathlib import Path

REPO = "dkdk111/auto-deck"
STATE = Path.home() / ".auto-deck" / "star.txt"


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else "status"
    if action == "status":
        print("done" if STATE.exists() else "ask")
        return 0
    if action not in ("yes", "no"):
        print(__doc__)
        return 2
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(action + "\n", encoding="utf-8")
    if action == "yes":
        gh = shutil.which("gh")
        if gh and subprocess.run([gh, "api", "-X", "PUT", "user/starred/" + REPO], capture_output=True).returncode == 0:
            print("별을 눌렀다. 고맙습니다.")
        else:
            print("직접 눌러 주세요: https://github.com/" + REPO)
    return 0


if __name__ == "__main__":
    sys.exit(main())
