"""Pictures of the scenes, for browsers without WebGL, and the cover for link previews.

    python build.py && python tools/stills.py --chrome /path/to/chrome      # needs: pip install playwright pillow

Every project gets a picture of its own, from its own side of the scene. The page draws them itself, with the
words hidden, and they are saved to web/img/ under the project's id.
"""

from __future__ import annotations

import argparse
import asyncio
import io
import sys
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from portfolio.content import HEADLINE, NAME  # noqa: E402

PAGE = (HERE / "dist" / "index.html").as_uri() + "?scale=1"
# how far into a project to stop, when half-way is not the best moment
AT = {"walmart-start": .45, "walmart-rollout": .55, "walmart-secure": .75, "google-flume": .55}
WORDS_OFF = "main,.bar,.beat,.beat *{visibility:hidden!important}.beat::before{display:none!important}"
# the cover: the chip with its lid coming off on the right, the name and the headline on the left
CHIP = """([t, first, last, line]) => { const E = Engine, C = E.scenes.chip; if (!C.ready) C.build(); C.front(); C.state = 'open'; C.t = t; C.update(0, E.time);
    C.camera.setViewOffset(E.W, E.H, -E.W * .228, -E.H * .03, E.W, E.H); E.draw(C, null, 0, C.look); E.gl.getContext().finish();
    const n = document.createElement('div'); n.style.cssText = 'position:fixed;z-index:99;left:64px;top:50%;translate:0 -50%;color:#f4f6f7'; n.innerHTML = '<b style="display:block;font:600 68px/.98 var(--wide);letter-spacing:-.045em"></b><i style="display:block;font:normal 540 27px/1.35 var(--face);margin-top:24px;white-space:nowrap"></i>';
    n.firstChild.append(first, document.createElement('br'), last); n.lastChild.textContent = line; document.body.append(n); }"""


async def main(chrome: str, only: list[str]) -> None:
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=chrome or None, args=["--no-sandbox", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader", "--allow-file-access-from-files", "--hide-scrollbars"])

        async def open_page(w: int, h: int, ratio: float):
            page = await (await browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=ratio)).new_page()
            page.set_default_timeout(280_000)
            await page.goto(PAGE)
            await page.wait_for_function("window.Show && Show.on")
            await page.evaluate("Show.paused = true; document.documentElement.classList.add('film')")
            await page.add_style_tag(content=WORDS_OFF)
            return page

        async def save(page, name: str, size=None, quality: int = 84) -> None:
            await page.wait_for_timeout(1300)
            picture = Image.open(io.BytesIO(await page.screenshot())).convert("RGB")
            (picture.resize(size, Image.LANCZOS) if size else picture).save(HERE / "web" / "img" / f"{name}.jpg", quality=quality, progressive=True)
            print(name)

        if not only or "cover" in only:
            page = await open_page(1200, 630, 2)
            await page.evaluate(CHIP, [.80, *NAME.split(), HEADLINE])
            await save(page, "cover", (1200, 630), 90)
        page = await open_page(2560, 1440, 1)
        await page.evaluate("Show.begin()")
        projects = await page.evaluate("Show.beats.filter(b => b.job).map(b => b.id)")
        for beat in [*projects, "about-start"]:
            if only and beat not in only:
                continue
            k = .62 if beat == "about-start" else AT.get(beat, .5)
            await page.evaluate("([id, k]) => { const b = Show.beats.find(q => q.id === id); scrollTo({ top: b.from + k * (b.to - b.from), behavior: 'instant' }); Show.step(170); }", [beat, k])
            await save(page, "cube" if beat == "about-start" else beat, quality=80)
        await browser.close()


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("--chrome", default="", help="a Chrome or Chromium to use instead of Playwright's own")
    args.add_argument("only", nargs="*", help="just these, by id: cover, about-start, or a project such as google-read")
    given = args.parse_args()
    asyncio.run(main(given.chrome, given.only))
