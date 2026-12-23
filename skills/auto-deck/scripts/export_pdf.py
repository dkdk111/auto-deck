"""덱 HTML을 장마다 끝 상태로 찍어 PDF 한 벌로 만든다. 사용: export_pdf.py <덱.html> <결과.pdf>"""
import io
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ACTIVE = ("(() => { const s=[...document.querySelectorAll('section.slide')];"
          " const i=s.findIndex(e=>e.classList.contains('active'));"
          " return [s.length, i, i<0?0:Number(s[i].dataset.beat||0)] })()")


def main():
    deck, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    shots = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1920, "height": 1080}, reduced_motion="reduce")
        page.goto(deck.as_uri())
        page.wait_for_timeout(2500)
        page.keyboard.press("Home")
        total, last = 0, None
        for _ in range(2000):
            page.wait_for_timeout(1500)
            total, index, beat = page.evaluate(ACTIVE)
            shots[index] = page.screenshot()
            if (index, beat) == last:
                break
            last = (index, beat)
            page.keyboard.press("ArrowRight")
        browser.close()
    images = [Image.open(io.BytesIO(shots[i])).convert("RGB") for i in sorted(shots) if i >= 0]
    if len(images) != total:
        print("경고: 장 %d개 중 %d개만 찍혔다" % (total, len(images)))
    images[0].save(out, save_all=True, append_images=images[1:], resolution=144)
    print(out, len(images), "쪽")
    # PDF를 열 도구가 없는 환경에서도 끝 상태를 눈으로 볼 수 있게 모음 그림을 남긴다
    sheet = Image.new("RGB", (4 * 480, (len(images) + 3) // 4 * 270), "#808080")
    for i, image in enumerate(images):
        sheet.paste(image.resize((476, 266)), (i % 4 * 480 + 2, i // 4 * 270 + 2))
    preview = out.with_name(out.stem + "_미리보기.jpg")
    sheet.save(preview, quality=88)
    print(preview)
    return 0 if len(images) == total else 1


if __name__ == "__main__":
    sys.exit(main())
