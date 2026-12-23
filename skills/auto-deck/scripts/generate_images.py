"""그림 작업 목록(JSON)을 ego lite의 ChatGPT 세션으로 생성한다. 사용: generate_images.py <작업목록.json>"""
import json
import os
import subprocess
import sys
from pathlib import Path

from doctor import ego_path

RUNNER = Path(__file__).resolve().parent.parent / "engine" / "ego_image.mjs"


def main():
    job = Path(sys.argv[1]).resolve()
    ego = ego_path()
    if not ego:
        print("ego-browser 없음: references/environment.md의 ego lite 설치를 먼저 한다")
        return 1
    script = "globalThis.JOB_PATH = %s;\n" % json.dumps(job.as_posix()) + RUNNER.read_text(encoding="utf-8")
    cmd = [ego, "nodejs"]
    if os.name == "nt" and ego.lower().endswith((".cmd", ".bat")):
        cmd = ["cmd", "/c"] + cmd
    subprocess.run(cmd, input=script.encode("utf-8"))
    result = job.with_name(job.stem + ".result.json")
    if not result.exists():
        print("결과 파일이 없다. 위 출력을 확인한다")
        return 1
    summary = json.loads(result.read_text(encoding="utf-8"))["summary"]
    print(summary)
    return 0 if set(summary) <= {"ok", "skipped"} else 2


if __name__ == "__main__":
    sys.exit(main())
