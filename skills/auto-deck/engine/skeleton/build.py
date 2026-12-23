# -*- coding: utf-8 -*-
"""슬라이드 제작 방법론 공용 빌더.

덱 폴더에는 내용만 두고, 빌더와 런타임은 한 벌만 쓴다.

덱 폴더 계약
  deck.json      {"title": 문서 제목, "name": 오프라인 파일 이름, "fonts": [{"family","weight","file"}]}
                 file은 assets/ 기준 경로. weight는 "800"이나 가변 글꼴이면 "100 900".
  theme.css      색·글꼴·크기 단계(:root 변수와 장 CSS). 장 안에서 새 크기를 만들지 않는다
  pages/NN_이름.html  장 원고. 맨 앞 주석 JSON = 장 명세, 그 아래 = 장 화면 HTML
  assets/        그림·영상·글꼴. 원고에서는 src="@img/a.png"처럼 @로 가리킨다

장 명세 필드
  꼭: key(장 번호 문자열), title(짧은 헤드라인), time("0:40"), say(발표자가 읽을 말, 괄호는 행동 지시)
  선택: act(막 이름), name(한 줄 이름, 책갈피·발표자 화면용), why, sources([{"label","url"}]),
        beats(박자 수), dur(들어오는 움직임 초), beatdur(박자 움직임 초), bg("dark"), class(장에 붙일 클래스),
        showsource(false면 출처 줄 숨김), noact(true면 막 표시 숨김)

사용
  python build.py <덱폴더>             작업본 <덱폴더>/덱.html (에셋은 상대 경로) + 산출물/발표_대본.md
  python build.py <덱폴더> --offline   오프라인 단일 HTML <덱폴더>/산출물/<name>.html (글꼴·그림·영상 모두 안에)
  판 보관: deck.json에 "versioned": true(옛 이름 "판": true도 받음)면 오프라인 빌드마다
             산출물/판/<name>_vNN_<날짜>[_<라벨>].html + 발표_대본_vNN_...md를 남기고 산출물/판/판목록.md에 한 줄 더한다.
             내용이 이미 있는 판과 같으면(지문이 같으면) 새 번호를 만들지 않는다. 지문 = 글꼴 데이터를 뺀 HTML의 sha256 앞 12자리
             (글꼴 부분집합은 기기마다 바이트가 달라 같은 원고도 다른 판으로 보이기 때문).
             산출물/<name>.html과 산출물/발표_대본.md는 늘 최신 판과 같다. 작업본 빌드의 대본은 <덱폴더>/발표_대본_작업본.md.
             라벨 = --label "라운드 이름"(옛 이름 --판도 받음). 표의 내용 칸에는 라벨 전체, 파일 이름에는 첫 낱말만.
종료코드 0 = 성공, 2 = 원고 명세 오류(무엇이 틀렸는지 출력).
"""
import base64, datetime, html, io, json, mimetypes, re, sys, unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNTIME = HERE / "runtime.js"
BASE_CSS = HERE / "base.css"
MOBILE = HERE.parent / "mobile_landscape.js"

REQUIRED = ("key", "title", "time", "say")
META_RE = re.compile(r"\A\s*<!--\s*(\{.*?\})\s*-->", re.S)
ASSET_RE = re.compile(r'(src|poster|href)="@([^"]+)"')
TIME_RE = re.compile(r"^\d+:[0-5]\d$")
ASCII_KEEP = "0123456789%.,:;!?()[]·-+=×→/~'\" abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

mimetypes.add_type("font/woff2", ".woff2")
mimetypes.add_type("font/ttf", ".ttf")
mimetypes.add_type("font/otf", ".otf")
# 윈도우 mimetypes에는 webp가 없어 그림이 application/octet-stream으로 들어가던 것을 막는다
mimetypes.add_type("image/webp", ".webp")


class SpecError(Exception):
    """원고 명세가 계약을 어겼다. 메시지에 파일과 이유를 담는다."""


def parse_page(path):
    """장 원고 하나를 (명세, 화면 HTML)로 나눈다."""
    text = path.read_text(encoding="utf-8")
    m = META_RE.match(text)
    if not m:
        raise SpecError(f"{path.name}: 맨 앞에 장 명세 주석 JSON이 없다")
    try:
        meta = json.loads(m.group(1))
    except json.JSONDecodeError as e:
        raise SpecError(f"{path.name}: 장 명세 JSON을 읽지 못했다({e})")
    missing = [k for k in REQUIRED if not str(meta.get(k, "")).strip()]
    if missing:
        raise SpecError(f"{path.name}: 꼭 있어야 할 필드가 없다 {missing}")
    if not TIME_RE.match(str(meta["time"])):
        raise SpecError(f"{path.name}: time은 \"분:초\" 꼴이어야 한다(지금 {meta['time']!r})")
    return meta, text[m.end():].strip()


def read_pages(deck):
    files = sorted((deck / "pages").glob("*.html"))
    if not files:
        raise SpecError(f"{deck / 'pages'}: 장 원고가 없다")
    pages = [parse_page(p) for p in files]
    keys = [m["key"] for m, _ in pages]
    dup = sorted({k for k in keys if keys.count(k) > 1})
    if dup:
        raise SpecError(f"장 번호(key)가 겹친다 {dup}")
    return pages


SHRINK_OVER = 300_000  # 이보다 큰 불투명 그림은 파일 하나에 실을 때 JPEG로 줄인다


def shrink_image(path):
    """(mime, bytes). 투명한 곳이 없는 큰 PNG만 줄인다. Pillow가 없으면 원본 그대로."""
    raw = path.read_bytes()
    if path.suffix.lower() != ".png" or len(raw) <= SHRINK_OVER:
        return None, raw
    try:
        from PIL import Image
    except ImportError:
        return None, raw
    image = Image.open(io.BytesIO(raw))
    if image.mode != "RGB" and image.convert("RGBA").getchannel("A").getextrema()[0] < 255:
        return None, raw
    out = io.BytesIO()
    image.convert("RGB").save(out, "JPEG", quality=90)
    return ("image/jpeg", out.getvalue()) if out.tell() < len(raw) else (None, raw)


def data_uri(path):
    mime = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
    small_mime, raw = shrink_image(path)
    return f"data:{small_mime or mime};base64,{base64.b64encode(raw).decode()}"


def resolve_assets(deck, body, offline):
    """원고의 @경로를 작업본에서는 상대 경로로, 오프라인에서는 data URI로 바꾼다."""
    def rep(m):
        attr, rel = m.group(1), m.group(2)
        p = deck / "assets" / rel
        if not p.exists():
            raise SpecError(f"없는 에셋 assets/{rel}")
        return f'{attr}="{data_uri(p) if offline else "assets/" + rel}"'
    return ASSET_RE.sub(rep, body)


def section(i, n, meta, body):
    cls = "slide" + (" dark" if meta.get("bg") == "dark" else "") + (" " + meta["class"] if meta.get("class") else "")
    attrs = [f'data-key="{html.escape(str(meta["key"]))}"', f'data-beats="{int(meta.get("beats", 1))}"',
             f'data-dur="{float(meta.get("dur", 1.6))}"']
    if meta.get("beatdur"):
        attrs.append(f'data-beatdur="{float(meta["beatdur"])}"')
    label = html.escape(meta.get("name") or meta["title"])
    extra = ""
    sources = meta.get("sources") or []
    if sources and meta.get("showsource", True):
        s0 = sources[0]
        lab = html.escape(s0["label"])
        extra += (f'<a class="src" href="{html.escape(s0["url"])}" target="_blank" rel="noopener">{lab}</a>'
                  if s0.get("url") else f'<span class="src">{lab}</span>')
    if meta.get("act") and not meta.get("noact"):
        extra += f'<div class="acttag">{html.escape(meta["act"])}</div>'
    return f'<section class="{cls}" {" ".join(attrs)} aria-label="{label}">\n{body}\n{extra}\n</section>'


def font_faces(deck, fonts, offline, chars):
    """글꼴 @font-face. 오프라인이면 쓰인 글자만 남겨(fontTools가 있으면) 파일 안에 넣는다."""
    css = []
    for f in fonts:
        src_path = deck / "assets" / f["file"]
        if not src_path.exists():
            raise SpecError(f"없는 글꼴 assets/{f['file']}")
        if offline:
            uri = _subset_uri(src_path, chars)
        else:
            uri = "assets/" + f["file"]
        css.append(f"@font-face{{font-family:'{f['family']}';src:url({uri});font-weight:{f.get('weight', '400')};font-display:block}}")
    return "\n".join(css)


def _subset_uri(path, chars):
    try:
        from fontTools import subset
        from fontTools.ttLib import TTFont
    except ImportError:
        print(f"  fontTools가 없어 {path.name}를 통째로 넣는다(파일이 커진다)")
        return data_uri(path)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["*"]
    opts.name_IDs = ["*"]
    opts.notdef_outline = True
    # 저장 시각을 글꼴에 새로 찍지 않는다: 원고가 같으면 산출물 바이트도 같게
    font = TTFont(str(path), recalcTimestamp=False)
    sub = subset.Subsetter(options=opts)
    sub.populate(text="".join(sorted(chars)))
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    return "data:font/woff2;base64," + base64.b64encode(buf.getvalue()).decode()


def script_md(cfg, pages):
    total = 0
    ko = cfg.get("lang", "ko") == "ko"
    lines = [f"# 발표 대본: {cfg['title']}" if ko else f"# Speaker script: {cfg['title']}", "",
             "장 원고(pages/)에서 공용 빌더가 만든 문서. 괄호 안은 행동 지시이고 소리 내 읽지 않는다." if ko
             else "Generated from pages/. Text in parentheses is a stage direction; do not read it aloud.", ""]
    for m, _ in pages:
        mm, ss = map(int, m["time"].split(":"))
        total += mm * 60 + ss
        lines += [f"### {m['key']}. {m['title']} ({m['time']})", "", m["say"], ""]
    lines.insert(3, f"장 {len(pages)}개, 배정 {total // 60}분 {total % 60}초." if ko
                 else f"{len(pages)} slides, {total // 60} min {total % 60} s planned.")
    return "\n".join(lines), total


VERSION_DIR = "판"
VERSION_LIST = "판목록.md"
VERSION_HEAD = """# 산출물 판 목록

오프라인 산출물을 빌드할 때마다 번호를 붙여 이 폴더에 남긴다(덮어쓰지 않는다). 번호는 이 표의 가장 큰 번호 다음이고,
내용이 이미 있는 판과 같으면(지문이 같으면) 새 번호를 만들지 않는다. 바로 위 폴더의 번호 없는 파일은 늘 최신 판과 같다.
켜는 법 = deck.json "versioned": true, 내용 열 = build.py --offline --label "라벨".

| 판 | 시각 | 내용 | 장 | 크기 | 배정 | 파일 | 지문 |
|---|---|---|---|---|---|---|---|
"""
FONT_DATA_RE = re.compile(r"data:font/[\w.+-]+;base64,[A-Za-z0-9+/=]+")


def fingerprint(doc):
    """글꼴 데이터를 뺀 HTML의 sha256 앞 12자리. 글꼴 부분집합 바이트는 기기·fontTools 판마다 달라 지문에서 뺀다."""
    import hashlib
    return hashlib.sha256(FONT_DATA_RE.sub("data:font", doc).encode("utf-8")).hexdigest()[:12]


def save_version(out_dir, name, doc, md, n, total, label):
    """산출물/판/에 번호 붙은 판과 대본을 남기고 판목록.md에 한 줄. 같은 지문이 있으면 None."""
    vdir = out_dir / VERSION_DIR
    vdir.mkdir(exist_ok=True)
    reg = vdir / VERSION_LIST
    text = reg.read_text(encoding="utf-8") if reg.exists() else VERSION_HEAD
    digest = fingerprint(doc)
    if f"| {digest} |" in text:
        print("판 같은 내용이 이미 있어 새 번호를 만들지 않음")
        return None
    nums = [int(x) for x in re.findall(r"^\| v(\d+) \|", text, re.M)]
    nums += [int(m.group(1)) for p in vdir.glob("*.html")
             for m in [re.match(re.escape(name) + r"_v(\d+)_", unicodedata.normalize("NFC", p.name))] if m]
    now = datetime.datetime.now()
    ver = f"v{max(nums, default=0) + 1:02d}"
    short = re.sub(r"[^0-9A-Za-z가-힣-]+", "_", label.split()[0]).strip("_") if label.strip() else ""
    tag = f"{ver}_{now:%Y-%m-%d}" + (f"_{short}" if short else "")
    out = vdir / f"{name}_{tag}.html"
    out.write_text(doc, encoding="utf-8")
    (vdir / f"발표_대본_{tag}.md").write_text(md, encoding="utf-8")
    cell = label.replace("|", "/").strip() or "빌드"
    row = (f"| {ver} | {now:%Y-%m-%d %H:%M} | {cell} | {n} | {out.stat().st_size / 1e6:.2f}MB "
           f"| {total // 60}:{total % 60:02d} | [{out.name}]({out.name}) | {digest} |\n")
    reg.write_text(text.rstrip("\n") + "\n" + row, encoding="utf-8")
    print(f"판 {ver} {out}")
    return out


def build(deck, offline=False, label=""):
    deck = Path(deck).resolve()
    cfg = json.loads((deck / "deck.json").read_text(encoding="utf-8"))
    pages = read_pages(deck)
    n = len(pages)
    secs = "\n".join(section(i, n, m, resolve_assets(deck, b, offline)) for i, (m, b) in enumerate(pages))
    meta = {"title": cfg["title"], "lang": cfg.get("lang", "ko"), "slides": [
        {"key": m["key"], "title": m["title"], "name": m.get("name", m["title"]), "act": m.get("act", ""),
         "time": m["time"], "say": m["say"]} for m, _ in pages]}
    theme = (deck / "theme.css").read_text(encoding="utf-8") if (deck / "theme.css").exists() else ""
    js = RUNTIME.read_text(encoding="utf-8") + "\n;\n" + MOBILE.read_text(encoding="utf-8")
    body = f"""<body><div id="stage">
{secs}
<div id="deck-progress"></div>
</div>
<script>window.DECK_META={json.dumps(meta, ensure_ascii=False).replace("</", "<\\/")};</script>
<script>{js}</script>
</body></html>"""
    styles = BASE_CSS.read_text(encoding="utf-8") + "\n" + theme
    chars = set(body) | set(styles) | set(ASCII_KEEP)
    fonts = font_faces(deck, cfg.get("fonts", []), offline, chars)
    doc = f"""<!doctype html>
<html lang="{html.escape(cfg.get('lang', 'ko'))}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(cfg['title'])}</title>
<style>{fonts}
{styles}</style></head>
{body}"""
    out_dir = deck / "산출물"
    out_dir.mkdir(exist_ok=True)
    md, total = script_md(cfg, pages)
    name = cfg.get("name", "deck")
    script_name = "발표_대본.md" if cfg.get("lang", "ko") == "ko" else "speaker_script.md"
    if cfg.get("versioned") or cfg.get("판"):
        # 판 보관.
        if not offline:
            out = deck / "덱.html"
            out.write_text(doc, encoding="utf-8")
            (deck / "발표_대본_작업본.md").write_text(md, encoding="utf-8")
            return out, n, total
        out = out_dir / f"{name}.html"
        out.write_text(doc, encoding="utf-8")
        (out_dir / script_name).write_text(md, encoding="utf-8")
        save_version(out_dir, name, doc, md, n, total, label)
        return out, n, total
    out = out_dir / f"{name}.html" if offline else deck / "덱.html"
    out.write_text(doc, encoding="utf-8")
    (out_dir / script_name).write_text(md, encoding="utf-8")
    return out, n, total


def main(argv):
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    try:
        label = ""
        for flag in ("--label", "--판"):
            if flag in argv and argv.index(flag) + 1 < len(argv):
                label = argv[argv.index(flag) + 1]
        out, n, total = build(argv[0], offline="--offline" in argv, label=label)
    except SpecError as e:
        print("[원고 오류]", e)
        return 2
    print(f"built {out} {out.stat().st_size / 1e6:.2f}MB, 장 {n}, 배정 {total // 60}:{total % 60:02d}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
