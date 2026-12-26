"""The addon's own pictures (addon/FlightMasterForever/Art): the website's icons in white, colored by the addon, and the
rounded edge of its boxes. Nothing in there comes from the game's files.

    python art.py        (needs pillow and playwright; CHROME: a Chromium to use instead of playwright's own)
"""
import io, os, pathlib, re
from PIL import Image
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

def edge():
    """A backdrop's edge, as the game lays it out: eight 32 px tiles (left, right, top, bottom, then the corners). The top and
    bottom are drawn standing up. 8 units a tile, a line 1 unit wide, corners with a radius of 5."""
    big, r, w = 32 * 8, 5 * 32, 32
    def tile(inside):
        t = Image.new("L", (big, big)); px = t.load()
        for y in range(big):
            for x in range(big): px[x, y] = 255 if inside(x + .5, y + .5) else 0
        return t.resize((32, 32), Image.BOX)
    def corner(fx, fy):
        def inside(x, y):
            x, y = big - x if fx else x, big - y if fy else y
            if x >= r or y >= r: return x < w or y < w
            d = ((x - r) ** 2 + (y - r) ** 2) ** .5
            return r - w <= d <= r
        return tile(inside)
    left, right = tile(lambda x, y: x < w), tile(lambda x, y: x >= big - w)
    strip = Image.new("L", (256, 32))
    for i, t in enumerate((left, right, left, right, corner(0, 0), corner(1, 0), corner(0, 1), corner(1, 1))): strip.paste(t, (i * 32, 0))
    return strip

def save(name, alpha):
    im = Image.new("RGBA", alpha.size, (255, 255, 255, 0)); im.putalpha(alpha)
    im.save(out / f"{name}.tga")

out.mkdir(exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None)
    pg = b.new_page(viewport={"width": 64, "height": 64})
    for name, svg in ICONS.items():
        pg.set_content(f'<style>body{{margin:0;color:#fff}}svg{{display:block;width:64px;height:64px}}</style>{svg}')
        save(name, Image.open(io.BytesIO(pg.screenshot(omit_background=True))).convert("RGBA").getchannel("A"))
    b.close()
save("Edge", edge())
print(len(ICONS) + 1, "pictures,", sum(f.stat().st_size for f in out.iterdir()) // 1024, "KB")
