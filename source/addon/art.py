"""The addon's own pictures (addon/FlightMasterForever/Art): the website's icons in white, colored by the addon, the
ring and the pin at the ends of a route, and the
rounded corners of its boxes. Nothing in there comes from the game's files.

    python art.py        (needs pillow and playwright; CHROME: a Chromium to use instead of playwright's own)
"""
import io, os, pathlib, re
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
root = pathlib.Path(__file__).resolve().parent.parent.parent
out = root / "addon" / "FlightMasterForever" / "Art"

app = (root / "source/src/app.js").read_text(encoding="utf-8")
shell = (root / "source/src/shell.html").read_text(encoding="utf-8")
site = lambda name: re.search(rf"\b{name}:'(<svg.*?</svg>)'", app)[1]
line = 'fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
TEETH = "".join(f'<rect x="10.3" y="1.5" width="3.4" height="5" rx="1" transform="rotate({a} 12 12)"/>' for a in range(0, 360, 45))
ICONS = {
    "Fly": site("fly"), "Boat": site("Boat"), "Zeppelin": site("Zeppelin"), "Tram": site("Tram"), "Run": site("walk"), "Teleport": site("tele"),
    "Home": '<svg viewBox="0 0 24 24" fill="#fff"><path d="M12 3L2.500 11.500h3V20.500h5V15h3v5.500h5v-9h3z"/></svg>',
    "Swap": f'<svg viewBox="0 0 24 24" {line}>' + re.search(r'id="swap".*?(<path.*?/>)', shell, re.S)[1] + "</svg>",
    "Close": f'<svg viewBox="0 0 24 24" {line}><path d="M6 6l12 12M18 6L6 18"/></svg>',
    "Gear": f'<svg viewBox="0 0 24 24" fill="#fff">{TEETH}<path fill-rule="evenodd" d="M12 5a7 7 0 100 14 7 7 0 000-14zm0 4a3 3 0 110 6 3 3 0 010-6z"/></svg>',
    "Pin": '<svg viewBox="-3 -1 20 20" fill="#fff">' + re.search(r'<svg class="p"[^>]*>(<path.*?/>)', shell)[1].replace('fill="currentColor"', "") + "</svg>",
    "Ring": '<svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="4"><circle cx="12" cy="12" r="9"/></svg>',
    "Chip": '<svg viewBox="0 0 24 24" fill="#fff"><rect x=".5" y=".5" width="23" height="23" rx="5.500"/></svg>',
}

# the ends of the route on the map, in their own colors, as the website draws them: the ring at the start (with a flight
# point's dot in it) and the red pin standing on the destination
MARKS = {
    "Start": '<svg viewBox="-14.500 -14.500 29 29"><circle r="8.500" fill="#ffc229"/><circle r="5.600" fill="#f2d3a0"/>'
             '<circle r="11" fill="none" stroke="#fff" stroke-width="5.500"/><circle r="11" fill="none" stroke="#1b1208" stroke-width="3"/></svg>',
    "End": '<svg viewBox="-3.100 -1 20.200 20.200">' + re.search(r'(<path d="M7 0a7[^>]*fill="#d9412b"[^>]*/>)', app)[1] + "</svg>",
}

def disc():
    """A small filled circle: a quarter of it is a box's rounded corner. (Small: the game doesn't smooth a picture it shrinks a lot.)"""
    n = 16
    big = Image.new("L", (n * 16, n * 16))
    ImageDraw.Draw(big).ellipse((0, 0, n * 16 - 1, n * 16 - 1), fill=255)
    return big.resize((n, n), Image.BOX)

def save(name, alpha, color=None):
    im = color or Image.new("RGBA", alpha.size, (255, 255, 255, 0)); im.putalpha(alpha)
    im.save(out / f"{name}.tga")

out.mkdir(exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None)
    pg = b.new_page(viewport={"width": 64, "height": 64})
    for name, svg in {**ICONS, **MARKS}.items():
        pg.set_content(f'<style>body{{margin:0;color:#fff}}svg{{display:block;width:64px;height:64px}}</style>{svg}')
        im = Image.open(io.BytesIO(pg.screenshot(omit_background=True))).convert("RGBA")
        save(name, im.getchannel("A"), im if name in MARKS else None)
    b.close()
save("Disc", disc())
print(len(ICONS) + len(MARKS) + 1, "pictures,", sum(f.stat().st_size for f in out.iterdir()) // 1024, "KB")
