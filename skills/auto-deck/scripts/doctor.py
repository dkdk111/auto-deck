"""환경 점검. 인자 없이 = 점검, --setup = 전용 가상환경과 패키지 설치(사용자 승인 뒤)."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

VENV = Path.home() / ".auto-deck" / "venv"
PKGS = ["playwright", "pillow", "fonttools", "brotli"]


def venv_python():
    return VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def ego_path():
    extra = [Path.home() / ".local/bin", Path.home() / ".local/share/ego/active_version_dir"]
    path = os.pathsep.join([str(p) for p in extra] + [os.environ.get("PATH", "")])
    return shutil.which("ego-browser", path=path)


def chrome_ok(py):
    code = ("from playwright.sync_api import sync_playwright\n"
            "with sync_playwright() as p:\n    p.chromium.launch(channel='chrome').close()\n")
    return subprocess.run([str(py), "-c", code], capture_output=True).returncode == 0


def has_packages(py):
    return subprocess.run([str(py), "-c", "import playwright, PIL, fontTools, brotli"],
                          capture_output=True).returncode == 0


def main():
    if "--setup" in sys.argv:
        subprocess.check_call([sys.executable, "-m", "venv", str(VENV)])
        subprocess.check_call([str(venv_python()), "-m", "pip", "install", "-q"] + PKGS)
    py = venv_python() if venv_python().exists() else Path(sys.executable)
    pk = has_packages(py)
    checks = [
        ("Python 3.9 이상", sys.version_info >= (3, 9)),
        ("Python 패키지(" + ", ".join(PKGS) + ")", pk),
        ("Google Chrome", pk and chrome_ok(py)),
        ("ego lite(ego-browser 명령)", bool(ego_path())),
    ]
    for name, ok in checks:
        print(("OK   " if ok else "FAIL ") + name)
    if not pk:
        print("참고: 패키지가 없으면 Chrome은 확인하지 못해 FAIL로 나온다.")
    print("PY =", py)
    print("ChatGPT 로그인은 여기서 확인하지 않는다. environment.md를 본다.")
    return 0 if all(ok for _, ok in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
