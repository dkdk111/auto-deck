"""배포 전 검사: 버전 일치, 링크, 개인 흔적, 새 덱과 부품 모음 빌드."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "auto-deck"
TEXT = (".py", ".js", ".mjs", ".css", ".md", ".html", ".json", ".txt", ".svg")
LEAKS = [r"/Users/[a-z]", r"[A-Za-z]:\\\\Users", r"@gmail\.com", r"(?<!\d)01[016-9][- ]?\d{3,4}[- ]?\d{4}(?!\d)"]


def version():
    return json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]


class PackageTest(unittest.TestCase):
    def test_changelog_top_matches_version(self):
        top = re.search(r"^## (\d+\.\d+\.\d+)", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
        self.assertEqual(top.group(1), version())

    def test_markdown_links_resolve(self):
        broken = []
        for f in ROOT.rglob("*.md"):
            for link in re.findall(r"\]\(([^)#:]+)\)", f.read_text(encoding="utf-8")):
                if not (f.parent / link).exists():
                    broken.append((str(f.relative_to(ROOT)), link))
        self.assertEqual(broken, [])

    def test_no_personal_traces(self):
        hits = []
        for f in ROOT.rglob("*"):
            if f.suffix in TEXT and ".git" not in f.parts and f.name != "test_package.py":
                text = f.read_text(encoding="utf-8")
                hits += [(str(f.relative_to(ROOT)), p) for p in LEAKS if re.search(p, text)]
        self.assertEqual(hits, [])

    def test_new_deck_and_gallery_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            deck = tmp / "deck"
            run = lambda *a: subprocess.run([sys.executable, *map(str, a)], check=True, capture_output=True)
            run(SKILL / "scripts" / "new_deck.py", deck, "test")
            self.assertTrue((deck / "기획" / "00_상태.md").exists())
            shutil.copytree(SKILL / "engine" / "gallery" / "pages", deck / "pages", dirs_exist_ok=True)
            shutil.copy2(SKILL / "engine" / "gallery" / "theme.css", deck / "theme.css")
            run(SKILL / "engine" / "skeleton" / "build.py", deck)
            html = (deck / "덱.html").read_text(encoding="utf-8")
            self.assertEqual(len(re.findall(r'<section class="slide', html)), 13)

    def test_english_deck_gets_english_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            deck = Path(tmp) / "deck"
            run = lambda *a: subprocess.run([sys.executable, *map(str, a)], check=True, capture_output=True)
            run(SKILL / "scripts" / "new_deck.py", deck, "test")
            shutil.copytree(SKILL / "engine" / "gallery" / "pages", deck / "pages", dirs_exist_ok=True)
            cfg = json.loads((deck / "deck.json").read_text(encoding="utf-8"))
            cfg["lang"] = "en"
            (deck / "deck.json").write_text(json.dumps(cfg), encoding="utf-8")
            run(SKILL / "engine" / "skeleton" / "build.py", deck)
            self.assertIn('<html lang="en">', (deck / "덱.html").read_text(encoding="utf-8"))
            self.assertTrue((deck / "산출물" / "speaker_script.md").exists())


if __name__ == "__main__":
    unittest.main()
