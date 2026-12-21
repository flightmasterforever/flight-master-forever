"""Make ../../docs/og-image.jpg, the picture shown when a link to the site is pasted into Discord, iMessage and so on.

    pip install playwright pillow && playwright install chromium
    python ../build.py
    python og-image.py

It's a screenshot of the site itself on the starter route, with the parts that mean nothing in a picture hidden. Run it
again when the look of the site changes, and raise the ?v= number on og-image.jpg in src/shell.html: Discord and others
keep the old picture for as long as its address stays the same. Set CHROME=/path/to/chrome to use an installed Chrome.
"""
import functools, http.server, io, os, pathlib, threading
from PIL import Image
from playwright.sync_api import sync_playwright
docs = pathlib.Path(__file__).resolve().parents[2] / "docs"
HIDE = ".ctl,.close,.charbar,.share,.nltog,.foot,.fan,#addRow,#sheetMore{display:none!important}.card{max-height:none!important}.rline{animation:none!important}"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(docs)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None)
    pg = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=2, color_scheme="dark")
    pg.goto(f"http://127.0.0.1:{srv.server_port}/?f=A&from=stormwind&to=ratchet")
    pg.add_style_tag(content=HIDE)
    pg.wait_for_load_state("networkidle"); pg.wait_for_timeout(2500)
    shot = pg.screenshot(); b.close()
Image.open(io.BytesIO(shot)).convert("RGB").resize((1200, 630), Image.LANCZOS).save(docs / "og-image.jpg", quality=92, subsampling=0)
print("wrote", docs / "og-image.jpg", (docs / "og-image.jpg").stat().st_size // 1024, "KB")
