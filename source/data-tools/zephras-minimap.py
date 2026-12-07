"""Zephras Isle at minimap level: docs/zephras/<col>_<row>.webp, listed in src/gdata.js as "isleMini".

Zephras Isle (Map 2991) has its own minimap, world/minimaps/2991/map<col>_<row>.blp, 512 x 512 pixels for each
533 1/3-yard map tile, like the continents' (minimap.py): about 5.3 times the detail of the island's zone map
(zephras-isle.py, 5.55 yards a pixel). The island has no place on Azeroth (app.js puts it in the sky by ISLE_AT), so
the tiles are listed in the island's own zone-map pixels (UiMap 2521, 1002 x 668, the same pixels as "isleLocal")
and app.js moves them with the island. Only the island is kept: each tile's see-through parts come from the cut-out
the site uses for the island (zephras-isle-mask.png), so what shows past the coast is the island's own halo; tiles
with no island on them (the plain filler tiles round it) are left out. That cut-out follows the zone map's coast,
which is drawn a little wide, with a parchment margin, so the minimap's own coast trims it too: the minimap draws
the sky round the island pure black, and everything joined to that black (the island's dark rim fading into it,
not the shadows inside) is cut away, with a soft edge.

Inputs, from the WoW: Forever client (build 1.60.1.71139) via wago.tools:
  <work>/all.txt                 lines "<FileDataID> map<col>_<row>", every world/minimaps/2991/ file in
                                 https://wago.tools/files?search=world/minimaps/2991/&version=1.60.1.71139
  <work>/fid/<FileDataID>.blp    https://wago.tools/api/casc/<FileDataID>?download&version=1.60.1.71139
  <work>/db/UiMapAssignment.csv  https://wago.tools/db2/UiMapAssignment/csv?build=1.60.1.71139
Run:  python zephras-minimap.py <work>          (Pillow; run from the repository)
"""
import csv, json, re, sys
from pathlib import Path
from PIL import Image
import numpy as np

work = Path(sys.argv[1]); here = Path(__file__).resolve().parent; repo = here.parents[1]
out = repo / "docs" / "zephras"; out.mkdir(exist_ok=True)
gpath = repo / "source/src/gdata.js"; g = gpath.read_text(encoding="utf-8")
T = 1600 / 3  # yards per map tile
LOSSLESS = dict(lossless=True, quality=100, method=6)

# the island's zone map (UiMap 2521) over the world: UiMin 0..1 -> Region, 1002 x 668 pixels
r = next(r for r in csv.DictReader(open(work / "db" / "UiMapAssignment.csv", encoding="utf-8"))
         if r["UiMapID"] == "2521" and r["OrderIndex"] == "0")
X0, Y0, X1, Y1 = (float(r[f"Region_{i}"]) for i in (0, 1, 3, 4))
sx, sy = (Y1 - Y0) / 1002, (X1 - X0) / 668   # yards a zone-map pixel (5.55 both ways)
px = lambda Y: (Y1 - Y) / sx                 # zone-map columns run west to east (world Y falling)
py = lambda X: (X1 - X) / sy                 # rows north to south (world X falling)

CROP = (283, 26)  # where the island's cut-out sits in the zone map (zephras-isle.py)
mask = Image.open(here / "zephras-isle-mask.png").convert("L")

from PIL import ImageDraw, ImageFilter
files = {}
for line in open(work / "all.txt"):
    if line.strip():
        fid, name = line.split(); files[tuple(map(int, re.match(r"map(\d+)_(\d+)", name).groups()))] = fid
C0, R0 = min(c for c, r in files), min(r for c, r in files)
nc, nr = max(c for c, r in files) - C0 + 1, max(r for c, r in files) - R0 + 1
def blp(fid):
    im = Image.open(work / "fid" / f"{fid}.blp").convert("RGB")
    return im if im.size == (512, 512) else im.resize((512, 512), Image.BICUBIC)
# the minimap's own coast, over the whole island at once (so tiles meet without seams): pixels darker than DARK
# that join the black sky round the island are sky; the rest is island
DARK = 40
whole = Image.new("RGB", (nc * 512, nr * 512))
for (c, r), fid in files.items(): whole.paste(blp(fid), ((c - C0) * 512, (r - R0) * 512))
lit = whole.convert("L").point(lambda v: 255 if v >= DARK else 0)
pad = Image.new("L", (lit.width + 2, lit.height + 2)); pad.paste(lit, (1, 1))
ImageDraw.floodfill(pad, (0, 0), 128)
coast = pad.crop((1, 1, lit.width + 1, lit.height + 1)).point(lambda v: 0 if v == 128 else 255)
coast = coast.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(2))

for old in out.glob("*.webp"): old.unlink()
tiles = []
for (col, row), fid in sorted(files.items()):
    x0, y0, x1, y1 = px((32 - col) * T), py((32 - row) * T), px((31 - col) * T), py((31 - row) * T)
    im = blp(fid)
    # the cut-out over the same ground, smoothly enlarged to the tile's size (see-through past its edge)
    bx0, by0, bx1, by1 = x0 - CROP[0], y0 - CROP[1], x1 - CROP[0], y1 - CROP[1]
    cx0, cy0 = int(np.floor(bx0)) - 2, int(np.floor(by0)) - 2
    piece = Image.new("L", (int(bx1) + 3 - cx0, int(by1) + 3 - cy0))
    piece.paste(mask, (-cx0, -cy0))
    a = piece.resize(im.size, Image.BICUBIC, box=(bx0 - cx0, by0 - cy0, bx1 - cx0, by1 - cy0))
    own = coast.crop(((col - C0) * 512, (row - R0) * 512, (col - C0 + 1) * 512, (row - R0 + 1) * 512))
    a = Image.fromarray(np.minimum(np.asarray(a), np.asarray(own)))
    an = np.asarray(a)
    if an.max() < 8: continue
    if an.min() < 250: im.putalpha(a)
    f = f"zephras/{col}_{row}.webp"
    im.save(repo / "docs" / f, "webp", **LOSSLESS)
    tiles.append([f, round(x0, 3), round(y0, 3), round(x1 - x0, 3), round(y1 - y0, 3)])
tiles.sort()
g = re.sub(r'"isleMini":\[\[.*?\]\],', "", g)
g = g.replace('"isleLocal":', f'"isleMini":{json.dumps(tiles, separators=(",", ":"))},"isleLocal":', 1)
gpath.write_text(g, encoding="utf-8")
print(len(tiles), "tiles written")
