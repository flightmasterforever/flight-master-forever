"""Home Screen icons from favicon.svg: python app-icons.py  ->  ../../docs/apple-touch-icon.png, icon-192.png, icon-512.png,
icon-maskable-512.png

The favicon drawn on dark blue (iPhones fill see-through icon pixels with black, so the icon has a solid background). The maskable icon is shrunk to 80% so
Android's round and squircle crops keep the whole parchment. Needs playwright; set CHROME=/path/to/chrome if needed.
"""
import os, pathlib
from playwright.sync_api import sync_playwright
here = pathlib.Path(__file__).resolve().parent
docs = here.parent.parent / "docs"
svg = (here / "favicon.svg").read_text(encoding="utf-8").replace("<svg ", '<svg width="100%" height="100%" ', 1)
BG = "#16294a"  # the site's dark blue (theme color), chosen for the Home Screen
def page(size, scale):
    return (f'<html><body style="margin:0"><div id=b style="width:{size}px;height:{size}px;background:{BG};display:grid;'
            f'place-items:center"><div style="width:{size*scale}px;height:{size*scale}px">{svg}</div></div></body></html>')
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None)
    pg = b.new_page(viewport={"width": 600, "height": 600})
    for name, size, scale in [("apple-touch-icon.png", 180, 1), ("icon-192.png", 192, 1), ("icon-512.png", 512, 1), ("icon-maskable-512.png", 512, .8)]:
        pg.set_content(page(size, scale)); pg.locator("#b").screenshot(path=str(docs / name)); print("wrote", docs / name)
    b.close()
