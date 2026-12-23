# -*- coding: utf-8 -*-
"""완성된 HTML 덱을 실제로 렌더해 장마다 품질을 재는 점검기.

deck_style_lint.py(정규식으로 장 파일을 읽음)와 달리, 한 파일짜리 덱을 브라우저로 열어
장을 넘기며 화면과 DOM을 잰다. 어떤 빌더로 만든 덱이든 아래 약속만 지키면 잰다.
  덱 약속: 장은 section.slide, 화면 크기는 1920x1080, Home/ArrowRight로 넘어간다.

덱 약속과 검사 목록은 아래와 같다.

검사(오류 = 내보내기 전에 고친다, 경고 = 이유가 있으면 둔다)
  기획·재료
    R1 시각 주인공 비율: 영상, 캔버스, 화면 30% 이상 그림이 있는 장이 덱의 25% 미만이면 경고
       (그림의 질과 은유는 기계로 못 잰다. 그 판단은 비평 루프 몫, 품질 원리 S6 참고)
  카피
    C1 헤드라인 길이(공백 제외): 18자 초과 경고, 24자 초과 오류. 장에 data-type="quiet"(여백 텍스트 장)이면 뺀다
    C2 헤드라인 콜론 틀("A: B") 오류
    C3 쉼표 두 구 헤드라인 비율 30% 초과 경고
    C4 헤드라인 끝맺음이 한 가지(~니다 등)로 60% 넘게 쏠리면 경고
    C5 셋 묶음: "A · B · C" 꼴이 덱 전체 4회 이상이면 경고
    C6 "아니라" 대구, "칸"·"자리" 빈도(덱 전체 각 3회 이상) 경고
  타이포그래피
    T1 실제로 쓴 글꼴이 고른 글꼴 목록에 없으면 경고(시스템 기본 글꼴 그대로 넣은 덱)
    T2 덱 전체 글자 크기 종류 10종 초과 경고
    T3 가장 작은 글자 24px 미만 오류(실제 비율 목업 .gapp·.real-scale 안 글자는 제외)
    T4 장 안 글자 층(크기 묶음) 4층 초과 경고
    T5 주인공과 받침의 크기 대비: 장에서 가장 큰 글자가 본문 글자의 2배 미만이면 경고
    T6 목업(휴대폰·창·엑셀·문서 틀) 안 글자의 첫 글꼴이 덱 본문 주 글꼴과 같으면 오류
  레이아웃·밸런스·여백
    L4 글자가 그림, 영상, 캔버스와 겹치면 경고(화면 80% 이상 덮는 배경은 뺀다)
    L1 그림 없는 장의 잉크 무게 중심이 가로 25% 넘게 치우치면 경고(좌우 분할 그림 장은 의도된 비대칭이라 뺀다)
    L2 3x3 격자에서 한쪽 열의 세 구역이 모두 비면 "남은 공간" 경고
    L3 화면 위쪽 절반에만 잉크가 몰리면(아래 40%가 비면) 경고
  리듬
    Y1 어두운 장 비율이 10장 이상 덱에서 0%면 경고
    Y2 같은 레이아웃 서명 3장 연속 경고
  이미지
    I1 같은 그림 파일이 3장 이상에 나오면 경고
    I2 그림에 둥근 모서리, 그림자, 잘림(object-fit: cover) 경고
  색과 바탕
    K1 밝은 바탕이 누런 종이색, 베이지인 장이 20% 이상이면 경고
    K2 주황, 호박, 테라코타 계열 픽셀이 화면의 0.3% 넘는 장이 30% 이상이면 경고(Claude식 포인트 색)
  모션
    M1 한글 글자 요소(두 글자 이상)에 위치나 크기가 바뀌는 애니메이션이 걸리면 경고(번호·기호 도형은 뺀다)
    M2 숫자 글자가 장에 들어온 뒤 바뀌면(카운트업) 오류
  흐름
    P1 빽빽한 장 4장 연속(늘어짐) 경고, P2 끝 20%에 정점 없음(끝이 약함) 경고. 속도지도.png를 그린다
  화면 환경
    D1 폰 가로 대응 공용 모듈(03_개발/mobile_landscape.js, 표식 deck-touch:v1)이 덱에 없으면 오류
  사실
    F1 근거 파일의 꼭 있어야 할 문구(한정어, 단서어, 기간)가 그 장 화면에 없으면 오류
    F2 화면 숫자(%, 소수, 천 단위, 세 자리 이상)가 근거 숫자 목록에 없으면 경고(반올림, 바꿔 적기)

사용: python deck_quality_check.py <덱.html> [--out 보고서폴더] [--n 장수] [--facts 근거.json] [--settle 끝 상태 대기 ms]
  보고서폴더에 report.md, report.json, shots/NN.png, sheet.jpg(전 장 모음)를 쓴다.
  종료코드 0 = 오류 0, 1 = 오류 있음.
"""
import argparse
import base64
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

CURATED_FONTS = {"suit", "pretendard", "paperlogy", "a2z", "에이투지체", "wanted sans", "gmarket sans",
                 "spoqa han sans neo", "ibm plex sans kr", "nanum square neo", "line seed sans kr",
                 "s-core dream", "noto serif kr", "pretendard variable", "suit variable"}
SYSTEM_FONTS = {"noto sans kr", "malgun gothic", "맑은 고딕", "apple sd gothic neo", "arial", "helvetica",
                "sans-serif", "system-ui", "dotum", "gulim", "돋움", "굴림"}

# 목업 루트: 표준 휴대폰, 글꼴 표준 클래스(.ui-*, base.css), 그리고 장들이 써 온 목업 틀 이름(모션_품질하한.py REAL 목업과 같은 목록)
MOCK_SEL = '.phone-std,.phone,[class^="ui-"],[class*=" ui-"],.win,.gpt,.gem,.xl,.sheet,.doc-real'

PROBE = r"""
() => {
  const MOCK_SEL='""" + MOCK_SEL + r"""';
  const slides=[...document.querySelectorAll('section.slide')];
  const vis=slides.find(e=>{const r=e.getBoundingClientRect();const cs=getComputedStyle(e);
    return r.width>1000&&r.height>500&&cs.visibility!='hidden'&&cs.display!='none'&&+cs.opacity>0.5&&r.left>-50&&r.left<50});
  if(!vis) return {idx:-1};
  const idx=slides.indexOf(vis);
  const texts=[];
  const walker=document.createTreeWalker(vis,NodeFilter.SHOW_ELEMENT);
  let el;
  while((el=walker.nextNode())){
    const own=[...el.childNodes].filter(n=>n.nodeType==3).map(n=>n.textContent).join('').trim();
    if(!own) continue;
    if(el.closest('[data-deco]')) continue;  // 흐르는 장식 배경(메모 배경 등)은 장의 글이 아니다
    const cs=getComputedStyle(el); const r=el.getBoundingClientRect();
    if(cs.visibility=='hidden'||cs.display=='none'||+cs.opacity<0.05||r.width<2||r.height<2) continue;
    if(r.bottom<0||r.top>1080||r.right<0||r.left>1920) continue;
    if(el.closest('.sr,[aria-hidden="true"]')&&!el.closest('[aria-hidden="false"]')) { if(r.width<4) continue; }
    texts.push({t:(el.innerText??el.textContent??'').replace(/\s+/g,' ').trim().slice(0,200), own:own.slice(0,200), fs:parseFloat(cs.fontSize),
      fw:cs.fontWeight, ff:cs.fontFamily, top:r.top, left:r.left, w:r.width, h:r.height, tag:el.tagName,
      mock:!!el.closest(MOCK_SEL)&&!el.closest('.ex-pill,[data-note]'),
      real:!!el.closest('.gapp,.real-scale')});
  }
  const media=[...vis.querySelectorAll('img,video,canvas,svg')].map(m=>{const r=m.getBoundingClientRect();const cs=getComputedStyle(m);
    return {tag:m.tagName, src:(m.currentSrc||m.getAttribute('src')||'').slice(0,120), srclen:(m.currentSrc||m.getAttribute('src')||'').length,
      srchash:(m.currentSrc||m.getAttribute('src')||'').slice(-64), area:(Math.max(0,Math.min(r.right,1920)-Math.max(r.left,0))*Math.max(0,Math.min(r.bottom,1080)-Math.max(r.top,0)))/(1920*1080),
      radius:cs.borderRadius, shadow:cs.boxShadow, fit:cs.objectFit, w:r.width,h:r.height,left:r.left,top:r.top}}).filter(m=>m.w>40&&m.h>40);
  const decos=[...vis.querySelectorAll('[data-deco]')]; decos.forEach(d=>d.style.display='none');
  const full=vis.innerText||''; decos.forEach(d=>d.style.display='');
  return {idx, cls:vis.className, dtype:vis.dataset.type||'', texts, media, full};
}
"""

ANIM = r"""
() => {
  const slides=[...document.querySelectorAll('section.slide')];
  const out=[];
  for(const a of document.getAnimations()){
    const t=a.effect&&a.effect.target; if(!t||!t.closest||t.closest('[data-deco]')) continue;
    if((a.id||'').indexOf('cine-')===0) continue;  // 장 사이 잇기(0.7초 안에 끝나는 공유 요소 이동)는 읽는 중 움직임이 아니다
    const own=[...t.childNodes].filter(n=>n.nodeType==3).map(n=>n.textContent).join('').trim();
    let kf=[]; try{kf=a.effect.getKeyframes()}catch(e){}
    const props=new Set(); kf.forEach(k=>Object.keys(k).forEach(p=>props.add(p)));
    const moves=props.has('transform')||props.has('translate')||props.has('scale')||props.has('top')||props.has('left');
    const sec=t.closest('section.slide');
    if(own&&moves&&(own.match(/[가-힣]/g)||[]).length>=2) out.push({slide:slides.indexOf(sec), text:own.slice(0,40)});
  }
  return out;
}
"""

NUMS = r"""
() => {
  const slides=[...document.querySelectorAll('section.slide')];
  const vis=slides.find(e=>{const r=e.getBoundingClientRect();const cs=getComputedStyle(e);
    return r.width>1000&&cs.visibility!='hidden'&&+cs.opacity>0.5&&r.left>-50&&r.left<50});
  if(!vis) return [];
  return [...vis.querySelectorAll('*')].map(e=>[...e.childNodes].filter(n=>n.nodeType==3).map(n=>n.textContent).join('').trim())
    .filter(s=>/^[\d.,%+\-]+$/.test(s)&&/\d/.test(s));
}
"""

FONTFACES = r"""
() => {
  const out=[];
  for(const sh of document.styleSheets){ let rules=[]; try{rules=sh.cssRules}catch(e){continue}
    for(const r of rules){ if(r.constructor.name=='CSSFontFaceRule'){
      out.push({family:r.style.getPropertyValue('font-family').replace(/['"]/g,'').trim(), src:r.style.getPropertyValue('src')}) } } }
  return out;
}
"""


def first_family(ff):
    """계산된 font-family 의 첫 이름(따옴표 빼고 소문자)"""
    return ff.split(",")[0].strip().strip("'\"").lower()


def font_real_name(src):
    """@font-face의 data URI를 열어 글꼴 파일 안 이름(name ID 1)을 읽는다. 실패하면 빈 문자열."""
    m = re.search(r"base64,([A-Za-z0-9+/=]+)", src)
    if not m:
        return ""
    try:
        from fontTools.ttLib import TTFont
        f = TTFont(io.BytesIO(base64.b64decode(m.group(1))))
        for rec in f["name"].names:
            if rec.nameID == 1:
                return rec.toUnicode()
    except Exception:
        return ""
    return ""


def ink_stats(png_path):
    im = Image.open(png_path).convert("RGB").resize((192, 108))
    px = im.load()
    border = [px[x, y] for x in range(192) for y in (0, 107)] + [px[x, y] for y in range(108) for x in (0, 191)]
    bg = Counter((r // 8, g // 8, b // 8) for r, g, b in border).most_common(1)[0][0]
    bg = tuple(c * 8 + 4 for c in bg)
    lum_sum = 0
    mass = sx = sy = 0
    cells = [[0] * 3 for _ in range(3)]
    for y in range(108):
        for x in range(192):
            r, g, b = px[x, y]
            lum_sum += (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255
            d = abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2])
            if d > 60:
                mass += 1; sx += x; sy += y
                cells[min(2, y * 3 // 108)][min(2, x * 3 // 192)] += 1
    mean_lum = lum_sum / (192 * 108)
    orange = 0
    for y in range(0, 108, 2):
        for x in range(0, 192, 2):
            r, g, b = px[x, y]
            mx, mn = max(r, g, b), min(r, g, b)
            if mx < 130 or mx - mn < 70 or mx != r:
                continue
            hue = (60 * (g - b) / (mx - mn)) % 360
            if 8 <= hue <= 45:
                orange += 1
    cx = sx / mass / 192 if mass else 0.5
    cy = sy / mass / 108 if mass else 0.5
    cell_area = 192 * 108 / 9
    empty = [[cells[r][c] / cell_area < 0.01 for c in range(3)] for r in range(3)]
    # 아래 40% 잉크 비율
    low = 0
    if mass:
        im2 = im.crop((0, 65, 192, 108)).load()
        for y in range(43):
            for x in range(192):
                r, g, b = im2[x, y]
                if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) > 60:
                    low += 1
    beige = sum(bg) / 3 > 215 and bg[0] - bg[2] >= 7 and bg[0] >= bg[1] >= bg[2]
    return {"bg": bg, "beige": beige, "orange": round(orange / (96 * 54), 4), "mean_lum": round(mean_lum, 3), "cx": round(cx, 3), "cy": round(cy, 3), "ink": round(mass / (192 * 108), 3),
            "empty": empty, "low_ratio": round(low / mass, 3) if mass else 0}


def is_hangul_text(s):
    return len(re.findall(r"[가-힣]", s)) >= 2


def pick_headline(texts):
    cands = [t for t in texts if t["fs"] >= 56 and is_hangul_text(t["own"])]
    if not cands:
        return None
    top = min(cands, key=lambda t: (t["top"], -t["fs"]))
    # 같은 크기로 이어지는 두 줄 헤드라인은 부모 innerText를 쓴다
    return top


def pacing_map(slides, out, warn):
    """감정 곡선과 속도 지도(표현 표준 0절): 장마다 밀도와 에너지를 재서 선 그래프와 축소판 띠로 그린다.
    밀도 = 읽을 글자 수(출처 크기 이하 제외)와 요소 수. 에너지 = 어두운 바탕, 주인공 글자 크기, 큰 그림이나 영상.
    경고: P1 빽빽한 장(밀도 0.6 이상) 4장 연속 = 늘어짐, P2 끝 20%에 정점(에너지 상위 3) 없음 = 끝이 약함."""
    from PIL import ImageDraw as _D
    rows = []
    for s in slides:
        texts = [t for t in s.get("texts", []) if t["fs"] > 26]
        chars = sum(len(re.sub(r"\s", "", t["own"])) for t in texts)
        elems = len({round(t["top"] / 60) for t in texts}) + len(s.get("media", []))
        big = max([m["area"] for m in s.get("media", [])] + [0])
        vid = any(m["tag"] in ("VIDEO", "CANVAS") for m in s.get("media", []))
        fsmax = max([t["fs"] for t in texts] + [0])
        density = min(1.0, chars / 90 * 0.7 + elems / 8 * 0.3)
        energy = min(1.0, (0.35 if s["ink"]["mean_lum"] < 0.4 else 0) + min(fsmax, 320) / 320 * 0.4 + (0.25 if vid or big > 0.4 else big * 0.4))
        rows.append({"n": s["n"], "chars": chars, "elems": elems, "density": round(density, 2), "energy": round(energy, 2)})
    n = len(rows)
    run = 0
    for r in rows:
        run = run + 1 if r["density"] >= 0.6 else 0
        if run == 4:
            warn("P1", r["n"], f"빽빽한 장이 {r['n'] - 3}~{r['n']}장 이어진다(늘어짐). 사이에 숨 쉬는 장을")
    peaks = peak_rows(rows)
    if n >= 8 and not any(p["n"] > n * 0.8 for p in peaks):
        warn("P2", 0, f"끝 20%에 정점이 없다(정점 장 {[p['n'] for p in peaks]}). 끝 효과를 위해 마지막 구간에 정점 하나")
    # 그림
    tw, th, pad = 160, 90, 40
    W = max(900, n * (tw + 6) + pad * 2); H = 320 + th + 60
    im = Image.new("RGB", (W, H), (255, 255, 255)); d = _D.Draw(im)
    x0, y0, gh = pad, 40, 240
    for k in range(5):
        y = y0 + gh * k / 4; d.line([(x0, y), (W - pad, y)], fill=(235, 237, 241))
    def pts(key):
        return [(x0 + (i + 0.5) * (W - 2 * pad) / n, y0 + gh * (1 - r[key])) for i, r in enumerate(rows)]
    for key, col in (("density", (154, 161, 173)), ("energy", (36, 87, 197))):
        p = pts(key); d.line(p, fill=col, width=4)
        for q in p: d.ellipse([q[0] - 5, q[1] - 5, q[0] + 5, q[1] + 5], fill=col)
    for pk in peaks:
        i = pk["n"] - 1; q = pts("energy")[i]; d.ellipse([q[0] - 11, q[1] - 11, q[0] + 11, q[1] + 11], outline=(210, 59, 59), width=3)
    try:
        from PIL import ImageFont as _F
        kf = _F.truetype("C:/Windows/Fonts/malgunbd.ttf", 22)
    except Exception:
        kf = None
    d.text((x0, 8), "에너지(파랑) · 밀도(회색) · 정점(빨간 원)", fill=(17, 19, 24), font=kf)
    for i, r in enumerate(rows):
        f = out / "shots" / f"{r['n']:02d}.png"
        if f.exists():
            x = int(x0 + (i + 0.5) * (W - 2 * pad) / n - tw / 2)
            im.paste(Image.open(f).convert("RGB").resize((tw, th)), (x, y0 + gh + 40))
    im.save(out / "속도지도.png")
    return rows


def peak_rows(rows, k=3):
    """에너지 상위 k장. 동점이면 모두 넣는다."""
    if not rows:
        return []
    cut = sorted((r["energy"] for r in rows), reverse=True)[min(k, len(rows)) - 1]
    return [r for r in rows if r["energy"] >= cut]


NUM_RE = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?%?|\d+\.\d+%?|\d+%|\d{3,}")


def numbers_in(text):
    """확인할 숫자만 뽑는다: %, 소수, 천 단위 쉼표, 세 자리 이상. 1900~2099 네 자리 정수는 연도로 보고 뺀다."""
    out = []
    for m in NUM_RE.finditer(text):
        tok = m.group(0)
        if re.fullmatch(r"(19|20)\d\d", tok):  # 연도(2026년, 출처 줄 2025-04)
            continue
        out.append(tok)
    return out


def load_facts(path):
    """근거 파일을 읽는다. 두 형식을 받는다.
    덱 빌더 형식: {"phrases": [{"key": "05", "must": "...", "why": "..."}], "numbers": [{"tokens": [...]}]}
    간단 형식: {"must": ["문구", ...], "numbers": ["82.7%", ...]}"""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    phrases = []
    for p in raw.get("phrases", []) + raw.get("must", []):
        if not isinstance(p, dict):
            p = {"must": p}
        # 다른 이름으로 적은 근거 파일도 조용히 건너뛰지 않는다(slide=key, text=must)
        p = {**p, "key": p.get("key", p.get("slide")), "must": p.get("must", p.get("text", ""))}
        phrases.append(p)
    nums = raw.get("numbers", [])
    numbers = [n if isinstance(n, dict) else {"tokens": [n]} for n in nums]
    return {"phrases": phrases, "numbers": numbers}


def check_facts(slides, facts):
    """F1 원문에 있어야 할 문구가 화면에 없으면 오류, F2 근거 목록에 없는 숫자가 화면에 나오면 경고."""
    errs, warns = [], []
    full = {s["n"]: s.get("full") or " ".join(t["own"] for t in s.get("texts", [])) for s in slides}
    flat = {n: re.sub(r"\s", "", t) for n, t in full.items()}
    whole = "".join(flat.values())
    for p in facts.get("phrases", []):
        must = re.sub(r"\s", "", p.get("must", ""))
        if not must:
            continue
        key = p.get("key")
        n = int(key) if key not in (None, "") and str(key).isdigit() else None
        hay = flat.get(n, "") if n is not None else whole
        if must not in hay:
            why = f" ({p['why']})" if p.get("why") else ""
            errs.append({"code": "F1", "slide": n or 0, "msg": f"원문 문구 \"{p['must']}\"가 화면에 없다{why}. 다시 짜며 바뀌었는지 원문과 대조"})
    if facts.get("numbers"):
        known = {tok for nrow in facts["numbers"] for t in nrow.get("tokens", []) for tok in numbers_in(t)}
        for s in slides:
            seen = []
            for tok in numbers_in(full[s["n"]]):
                if tok not in known and tok not in seen:
                    seen.append(tok)
            for tok in seen:
                warns.append({"code": "F2", "slide": s["n"], "msg": f"숫자 \"{tok}\"가 근거 숫자 목록에 없다(반올림이나 바꿔 적은 값인지 확인)"})
    return errs, warns


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("deck")
    ap.add_argument("--out", default=None)
    ap.add_argument("--n", type=int, default=0)
    ap.add_argument("--settle", type=int, default=1900, help="키를 누른 뒤 끝 상태를 찍기까지 기다리는 ms. 긴 애니메이션 덱은 늘린다")
    ap.add_argument("--facts", default=None, help="근거 문구와 숫자 파일(json). 주면 F1, F2 사실 대조를 한다")
    a = ap.parse_args()
    deck = Path(a.deck).resolve()
    out = Path(a.out) if a.out else deck.parent / "_품질점검"
    (out / "shots").mkdir(parents=True, exist_ok=True)

    slides = []
    anims = []
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome")
        pg = b.new_page(viewport={"width": 1920, "height": 1080})
        pg.goto(deck.as_uri())
        pg.wait_for_timeout(2500)
        n = a.n or pg.evaluate("document.querySelectorAll('section.slide').length")
        faces = pg.evaluate(FONTFACES)
        # 한 장 안에 단계(순차 강조, 확대 등)가 있는 덱도 끝까지 잰다. 키를 누를 때마다 상태를 읽고,
        # 장마다 마지막 상태(끝 상태)를 그 장의 대표로 쓴다. 마지막 장에서 화면이 더 안 바뀌면 멈춘다.
        per, counts, prev_sig, press = {}, {}, None, 0
        while press < n * 8:
            pg.keyboard.press("Home" if press == 0 else "ArrowRight"); press += 1
            pg.wait_for_timeout(150)
            anims += pg.evaluate(ANIM)
            nums0 = pg.evaluate(NUMS)
            pg.wait_for_timeout(a.settle)
            nums1 = pg.evaluate(NUMS)
            info = pg.evaluate(PROBE)
            idx = info.get("idx", -1)
            sig = (idx, json.dumps(info.get("texts", []), ensure_ascii=False)[:4000], pg.evaluate("document.querySelector('section.slide.on')?document.querySelector('section.slide.on').innerHTML.length+'|'+document.querySelector('section.slide.on').className:''"))
            if sig == prev_sig and idx == n - 1:
                break
            prev_sig = sig
            if idx < 0:
                continue
            shot = out / "shots" / f"{idx + 1:02d}.png"
            pg.screenshot(path=str(shot))
            info["ink"] = ink_stats(shot)
            cu = sorted(set(nums0) - set(nums1)) if nums0 and nums0 != nums1 else []
            info["countup"] = (per.get(idx, {}).get("countup") or []) + cu
            info["n"] = idx + 1
            counts[idx] = counts.get(idx, 0) + 1
            info["states"] = counts[idx]
            per[idx] = info
        slides = [per[k] for k in sorted(per)]
        b.close()

    errors, warns = [], []

    def E(code, slide, msg):
        errors.append({"code": code, "slide": slide, "msg": msg})

    def W(code, slide, msg):
        warns.append({"code": code, "slide": slide, "msg": msg})

    # 화면 환경: 폰 가로 대응 모듈(탭·밀어 넘기기, 세로 안내, 화면 맞춤 넘침 방지)
    if "deck-touch:v1" not in deck.read_text(encoding="utf-8", errors="ignore"):
        E("D1", 0, "폰 가로 대응 모듈이 덱에 없다(03_개발/mobile_landscape.js). 빌더가 런타임 스크립트 뒤에 붙이게 한다")

    # 글꼴
    used_fams = Counter()
    for s in slides:
        for t in s.get("texts", []):
            if not t.get("mock"):
                used_fams[first_family(t["ff"])] += 1
    real_names = {}
    for f in faces:
        nm = font_real_name(f["src"])
        if nm:
            real_names[f["family"].lower()] = nm
    main_fam = used_fams.most_common(1)[0][0] if used_fams else ""
    real = real_names.get(main_fam, main_fam)
    if real.lower() in SYSTEM_FONTS or (real.lower() not in CURATED_FONTS and not any(c in real.lower() for c in CURATED_FONTS)):
        W("T1", 0, f"본문 글꼴 = {real or main_fam}. 고른 글꼴 목록에 없다(시스템 기본 글꼴을 그대로 넣었는지 확인)")

    # T6 목업 글꼴: 목업 안 글자가 덱 본문 주 글꼴과 같은 글꼴이면 실제 기기·앱 화면으로 안 읽힌다
    for s in slides:
        same = [t for t in s.get("texts", []) if t.get("mock") and main_fam and first_family(t["ff"]) == main_fam]
        if same:
            E("T6", s["n"], f"목업 안 글자 {len(same)}곳이 덱 글꼴({main_fam})이다: \"{same[0]['own'][:20]}\". "
                            "목업 루트에 .ui-ios/.ui-win/.ui-xl/.ui-code/.ui-mono/.ui-hwp/.ui-web 가운데 하나를 붙인다")

    sizes = Counter()
    heads = []
    sigs = []
    big_visual = 0
    dark = 0
    img_use = Counter()
    for s in slides:
        k = s["n"]
        texts = s.get("texts", [])
        for t in texts:
            sizes[round(t["fs"])] += 1
        # 실제 비율 목업(.gapp 휴대폰 앱, .real-scale) 안 글자는 T3에서 뺀다.
        # 실제 휴대폰처럼 작게 두고, 읽혀야 할 박자에는 카메라(MK.cam)가 다가간다. 그 밖의 글자는 그대로 24px 하한
        big = [t for t in texts if not t.get("real")]
        if big:
            mn = min(t["fs"] for t in big)
            if mn < 24:
                small = min(big, key=lambda t: t["fs"])
                E("T3", k, f"가장 작은 글자 {mn:.0f}px: \"{small['own'][:20]}\"")
            tiers = sorted({round(t["fs"] / 6) for t in texts})
            if len(tiers) > 4:
                W("T4", k, f"글자 층 {len(tiers)}개(크기 묶음). 주인공, 받침, 출처 셋 안팎으로")
            fsmax = max(t["fs"] for t in texts)
            body = Counter(round(t["fs"]) for t in texts if t["fs"] < fsmax * 0.9)
            if body:
                bfs = body.most_common(1)[0][0]
                if fsmax < bfs * 2 and fsmax < 120:
                    W("T5", k, f"가장 큰 글자 {fsmax:.0f}px, 본문 {bfs}px. 주인공이 받침의 2배가 안 된다")
        h = pick_headline(texts) if s.get("dtype") not in ("quiet",) else None
        if h:
            line = h["own"]
            # 같은 줄 높이 근처의 형제 텍스트를 이어 붙인다(두 줄 헤드라인)
            sib = [t for t in texts if abs(t["fs"] - h["fs"]) < 1 and t is not h and 0 < t["top"] - h["top"] < h["fs"] * 2.6 and abs(t["left"] - h["left"]) < 40]
            for t in sib:
                line += " " + t["own"]
            full = h["t"] if len(h["t"]) >= len(line) else line
            heads.append((k, full))
        ink = s["ink"]
        if ink["mean_lum"] < 0.4:
            dark += 1
        media = s.get("media", [])
        if any(m["tag"] in ("VIDEO", "CANVAS") and m["area"] > 0.15 for m in media) or any(m["area"] >= 0.30 for m in media if m["tag"] == "IMG"):
            big_visual += 1
        for m in media:
            if m["tag"] == "IMG":
                img_use[m["srchash"]] += 1
                if (m["radius"] not in ("0px", "") and not m["radius"].startswith("0px")) or (m["shadow"] not in ("none", "")) or m["fit"] == "cover":
                    W("I2", k, f"그림 꾸밈: 모서리 {m['radius']}, 그림자 {'있음' if m['shadow'] not in ('none', '') else '없음'}, 맞춤 {m['fit']}")
        for m in media:
            if m["area"] >= 0.8:      # 전체 배경 그림, 영상은 의도된 겹침
                continue
            for tx in texts:
                ox = max(0, min(tx["left"] + tx["w"], m["left"] + m["w"]) - max(tx["left"], m["left"]))
                oy = max(0, min(tx["top"] + tx["h"], m["top"] + m["h"]) - max(tx["top"], m["top"]))
                if ox * oy > 0.05 * tx["w"] * tx["h"]:
                    W("L4", k, f"글자 \"{tx['own'][:16]}\"가 그림({m['tag']})과 겹친다. 48px 이상 띄우기")
                    break
        has_big = any(m["area"] >= 0.15 for m in media)
        if abs(ink["cx"] - 0.5) > 0.25 and not has_big:
            W("L1", k, f"그림 없는 장인데 잉크 무게 중심이 가로 {ink['cx']:.2f}(가운데 0.50). 한쪽으로 쏠림")
        empty = ink["empty"]
        for c, name in ((0, "왼쪽"), (2, "오른쪽")):
            if all(empty[r][c] for r in range(3)) and ink["ink"] > 0.02:
                W("L2", k, f"{name} 열 전체가 비어 있다. 의도한 여백인지, 남은 공간인지 확인")
        if ink["low_ratio"] < 0.08 and ink["ink"] > 0.02:
            W("L3", k, f"아래 40%에 잉크 {ink['low_ratio'] * 100:.0f}%. 내용이 위에만 몰림")
        if s.get("countup"):
            E("M2", k, f"숫자가 장에 들어온 뒤 바뀜(카운트업): {s['countup'][:3]}")
        sig = (len([m for m in media if m['tag'] == 'IMG']), any(m["tag"] == "VIDEO" for m in media),
               len(texts) // 4, "table" in json.dumps(texts, ensure_ascii=False).lower(), ink["mean_lum"] < 0.4)
        sigs.append(sig)

    beige = [s["n"] for s in slides if s["ink"]["beige"]]
    if beige and len(beige) / len(slides) >= 0.2:
        W("K1", 0, f"누런 바탕(종이색, 베이지) 장 {len(beige)}/{len(slides)}: {beige[:8]}")
    orange = [s["n"] for s in slides if s["ink"]["orange"] > 0.003]
    if orange and len(orange) / len(slides) >= 0.3:
        W("K2", 0, f"주황 계열 포인트가 보이는 장 {len(orange)}/{len(slides)}: {orange[:8]}")
    if len(sizes) > 10:
        W("T2", 0, f"덱 전체 글자 크기 {len(sizes)}종: {sorted(sizes)[:14]}")
    for i in range(2, len(sigs)):
        if sigs[i] == sigs[i - 1] == sigs[i - 2]:
            W("Y2", i + 1, f"{i - 1}~{i + 1}장 레이아웃 서명이 같다")
    if len(slides) >= 10 and dark == 0:
        W("Y1", 0, "어두운 장이 하나도 없다. 바탕 리듬(밝고 어두운 교차)이 없다")
    ratio = big_visual / max(1, len(slides))
    if ratio < 0.25:
        W("R1", 0, f"시각 주인공(영상, 캔버스, 화면 30% 이상 그림)이 있는 장 {big_visual}/{len(slides)} ({ratio * 100:.0f}%)")
    for h, c in img_use.items():
        if c >= 3:
            W("I1", 0, f"같은 그림이 {c}장에 나온다(…{h[-16:]})")
    seen_anim = set()
    for an in anims:
        key = (an["slide"], an["text"])
        if key in seen_anim:
            continue
        seen_anim.add(key)
        W("M1", an["slide"] + 1, f"글자가 움직인다: \"{an['text']}\"")

    # 카피
    comma2 = 0
    endings = Counter()
    for k, hl in heads:
        core = re.sub(r"\s", "", hl)
        if len(core) > 24:
            E("C1", k, f"헤드라인 {len(core)}자: \"{hl}\"")
        elif len(core) > 18:
            W("C1", k, f"헤드라인 {len(core)}자: \"{hl}\"")
        if re.search(r"[가-힣A-Za-z]\s*[:：]\s*\S", hl):
            E("C2", k, f"콜론 틀: \"{hl}\"")
        parts = [p for p in re.split(r"[,，]", hl) if len(re.sub(r'\s', '', p)) >= 4]
        if len(parts) >= 2:
            comma2 += 1
        m = re.search(r"([가-힣]{1,3})[.?!]?\s*$", hl)
        if m:
            endings[m.group(1)[-2:]] += 1
    if heads and comma2 / len(heads) > 0.3:
        W("C3", 0, f"쉼표로 두 구를 잇는 헤드라인 {comma2}/{len(heads)}")
    if heads and endings:
        top, c = endings.most_common(1)[0]
        if c / len(heads) > 0.6:
            W("C4", 0, f"헤드라인 끝맺음 \"~{top}\" {c}/{len(heads)}")
    alltext = " ".join(t["own"] for s in slides for t in s.get("texts", []))
    triples = len(re.findall(r"[^·\n]{1,14}\s·\s[^·\n]{1,14}\s·\s[^·\n]{1,14}", alltext))
    if triples >= 4:
        W("C5", 0, f"\"A · B · C\" 셋 묶음 {triples}회")
    for word in ("아니라", "칸", "자리"):
        c = len(re.findall(word, alltext))
        if c >= 3:
            W("C6", 0, f"\"{word}\" {c}회")

    # 사실 대조
    if a.facts:
        fe, fw = check_facts(slides, load_facts(a.facts))
        errors += fe
        warns += fw

    # 모음 이미지
    shots = sorted((out / "shots").glob("*.png"))
    cols = 4
    tw, th = 480, 270
    rows = (len(shots) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * 8, rows * th + (rows + 1) * 8), (190, 190, 190))
    for i, sp in enumerate(shots):
        im = Image.open(sp).convert("RGB").resize((tw, th))
        sheet.paste(im, (8 + (i % cols) * (tw + 8), 8 + (i // cols) * (th + 8)))
    sheet.save(out / "sheet.jpg", quality=85)

    pace = pacing_map(slides, out, W)

    summary = {"deck": str(deck), "slides": len(slides), "font": real or main_fam, "sizes": len(sizes),
               "dark_ratio": round(dark / max(1, len(slides)), 2), "visual_ratio": round(ratio, 2),
               "headline_median": sorted(len(re.sub(r"\s", "", h)) for _, h in heads)[len(heads) // 2] if heads else 0,
               "errors": len(errors), "warnings": len(warns)}
    (out / "report.json").write_text(json.dumps({"summary": summary, "errors": errors, "warnings": warns,
                                                  "headlines": heads, "pacing": pace}, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [f"# 덱 품질 점검: {deck.name}", "",
             f"- 장 {summary['slides']} · 글꼴 {summary['font']} · 글자 크기 {summary['sizes']}종",
             f"- 헤드라인 중앙값 {summary['headline_median']}자 · 어두운 장 {summary['dark_ratio'] * 100:.0f}% · 시각 주인공 장 {summary['visual_ratio'] * 100:.0f}%",
             f"- 오류 {len(errors)} · 경고 {len(warns)}", "", "## 오류"]
    lines += [f"- [{e['code']}] {e['slide'] or '덱'}장: {e['msg']}" for e in errors] or ["- 없음"]
    lines += ["", "## 경고"]
    lines += [f"- [{w['code']}] {w['slide'] or '덱'}{'장' if w['slide'] else ''}: {w['msg']}" for w in warns] or ["- 없음"]
    lines += ["", "## 헤드라인"] + [f"- {k}: {h}" for k, h in heads]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:6]))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
