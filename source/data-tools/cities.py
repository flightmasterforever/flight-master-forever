"""The capital city maps shown up close: source/old-map/cities/<slug>.webp, the game's own pixels with no compression loss.

Each city's map is the game's 1002x668 picture (UiMapArtTile: 4 x 3 tiles of 256 px, cropped), saved as lossless WebP.
Five of them are cut down to the city itself and its name banner, so the zone's own painting of the land round the
city shows instead of the blank parchment round the city's plan. The outlines are the OpenMap addon's (MIT license,
https://github.com/openmap-world/openmap, tools/map-preview/banners.py: CITIES, CITY_TITLES, BANNERS), traced on
the 1002x668 art; the cut is made here at the art's full size (OpenMap ships it at 256x256). Where the zone's map
has its own name banner for the city (Durotar's "ORGRIMMAR" ...), that banner's outline, moved onto the city's art,
is kept in the cut too, with the old soft edge where it runs off the art, so the city covers it as before. Darnassus keeps the soft edge (city-mask.png) the site
has always used, as OpenMap does (Teldrassil's banner lies across the foot of its map).

Inputs, from the WoW: Forever client (build 1.60.1.71139) via wago.tools:
  <work>/db/UiMapXMapArt.csv, UiMapArtTile.csv   https://wago.tools/db2/<table>/csv?build=1.60.1.71139
  <work>/f/<FileDataID>.blp                      https://wago.tools/api/casc/<FileDataID>?download&version=1.60.1.71139
Run:  python cities.py <work>          (Pillow + numpy; run from the repository)
      python cities.py --recut          (only the see-through edge again, on the pictures already in source/old-map/cities)
"""
import csv, json, re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

here = Path(__file__).resolve().parent; docs = here.parent / "old-map"
CITIES = {"stormwind-city": "1453", "orgrimmar": "1454", "ironforge": "1455", "thunder-bluff": "1456",
          "darnassus": "1457", "undercity": "1458"}
NAMES = {"stormwind-city": "Stormwind City", "orgrimmar": "Orgrimmar", "ironforge": "Ironforge",
         "thunder-bluff": "Thunder Bluff", "undercity": "Undercity"}
# (from OpenMap's banners.py, in the city's 1002x668 art px) the city's plan
PLAN = {
    "Orgrimmar": [(300, 205), (430, 200), (560, 172), (610, 80), (700, 30), (800, 40), (845, 120),
                  (830, 250), (760, 300), (655, 340), (630, 420), (600, 500), (575, 560), (575, 662),
                  (440, 662), (440, 600), (330, 618), (240, 565), (200, 515), (120, 505), (85, 420),
                  (125, 330), (230, 340), (320, 300)],
    "Stormwind City": [(190, 40), (340, 40), (400, 70), (465, 90), (495, 125), (530, 170), (575, 180),
                       (625, 160), (730, 160), (770, 185), (820, 200), (870, 215), (915, 250), (915, 300),
                       (870, 310), (830, 320), (810, 340), (830, 370), (870, 440), (860, 480), (810, 500),
                       (810, 560), (800, 610), (720, 625), (620, 625), (560, 590), (480, 610), (400, 600),
                       (340, 560), (320, 600), (250, 600), (240, 480), (210, 400), (150, 330), (140, 290),
                       (85, 285), (85, 230), (140, 225), (140, 200)],
    "Undercity": [(120, 200), (170, 165), (300, 165), (350, 140), (430, 135), (430, 60), (470, 50),
                  (560, 45), (580, 35), (740, 35), (760, 55), (850, 55), (905, 95), (905, 200),
                  (870, 260), (880, 380), (910, 440), (900, 520), (830, 530), (760, 470), (660, 480),
                  (620, 520), (630, 600), (595, 625), (525, 625), (470, 610), (430, 560), (420, 470),
                  (420, 400), (450, 330), (400, 290), (330, 250), (270, 320), (170, 330), (110, 280)],
    "Thunder Bluff": [(125, 110), (170, 80), (260, 72), (330, 95), (380, 130), (440, 100), (500, 110),
                      (540, 170), (600, 165), (650, 140), (700, 115), (800, 110), (865, 150), (875, 215),
                      (845, 280), (760, 300), (700, 290), (690, 340), (690, 420), (650, 470), (690, 520),
                      (695, 580), (660, 615), (560, 620), (505, 590), (495, 500), (470, 475), (420, 480),
                      (330, 475), (265, 450), (255, 395), (290, 350), (310, 295), (270, 255), (200, 245),
                      (140, 215), (115, 160)],
    "Ironforge": [(178, 112), (208, 98), (212, 14), (240, 6), (300, 8), (360, 3), (402, 8), (410, 22),
                  (470, 18), (545, 22), (568, 45), (596, 10), (672, 4), (705, 42), (760, 46), (795, 62),
                  (812, 120), (812, 192), (792, 232), (735, 238), (740, 288), (892, 290), (895, 412),
                  (812, 414), (760, 408), (748, 440), (752, 520), (778, 556), (790, 600), (772, 645),
                  (700, 655), (640, 652), (612, 628), (600, 600), (340, 598), (300, 580), (250, 602),
                  (190, 620), (150, 600), (110, 548), (140, 492), (148, 440), (172, 390), (178, 300),
                  (182, 200), (172, 150)],
}
# its own name banner
TITLE = {
    "Orgrimmar": [(218, 160), (240, 152), (298, 150), (298, 140), (527, 140), (527, 150), (560, 154),
                  (566, 168), (556, 180), (527, 190), (300, 193), (252, 199), (226, 196), (215, 180)],
    "Stormwind City": [(522, 78), (540, 66), (570, 64), (600, 64), (600, 43), (830, 43), (830, 64), (870, 64),
                       (900, 70), (910, 90), (905, 108), (890, 112), (870, 100), (830, 92), (600, 92), (560, 100),
                       (540, 112), (525, 108), (518, 92)],
    "Undercity": [(30, 95), (45, 84), (108, 80), (108, 63), (338, 63), (338, 80), (400, 84), (415, 95),
                  (412, 118), (395, 129), (338, 119), (110, 119), (50, 129), (32, 118)],
    "Thunder Bluff": [(322, 58), (340, 50), (398, 48), (398, 32), (627, 32), (627, 48), (680, 52), (698, 64),
                      (702, 82), (694, 100), (680, 98), (668, 86), (627, 80), (398, 80), (350, 84), (340, 96),
                      (325, 92), (318, 74)],
    "Ironforge": [(318, 622), (330, 606), (360, 598), (400, 597), (400, 586), (623, 586), (623, 598), (660, 599),
                  (690, 608), (699, 625), (690, 642), (665, 648), (623, 640), (400, 640), (340, 648), (320, 640)],
}
# its zone's name banner for it, on the zone's 1002x668 art: plate, left and right scroll ends
ZBANNER = {
    "Orgrimmar": ("Durotar", [
        [(352, 10), (584, 10), (584, 55), (352, 55)],
        [(354, 24), (318, 26), (292, 30), (279, 40), (279, 54), (286, 66), (298, 74), (310, 72), (306, 62), (318, 58), (354, 55)],
        [(582, 24), (620, 26), (648, 30), (661, 40), (662, 56), (656, 70), (646, 77), (640, 72), (646, 62), (640, 55), (582, 55)]]),
    "Undercity": ("Tirisfal Glades", [
        [(540, 487), (696, 487), (696, 522), (540, 522)],
        [(541, 499), (520, 500), (500, 505), (489, 513), (487, 524), (492, 532), (500, 535), (505, 528), (513, 521), (541, 521)],
        [(695, 499), (716, 500), (736, 505), (747, 513), (750, 524), (745, 532), (737, 535), (731, 528), (723, 521), (695, 521)]]),
    "Thunder Bluff": ("Mulgore", [
        [(340, 229), (458, 229), (458, 254), (340, 254)],
        [(341, 236), (326, 237), (318, 239), (312, 243), (309, 249), (311, 256), (316, 261), (322, 262), (326, 258), (330, 252), (341, 253)],
        [(457, 236), (470, 237), (482, 239), (490, 244), (494, 250), (493, 258), (489, 262), (484, 261), (482, 255), (476, 252), (457, 253)]]),
    "Stormwind City": ("Elwynn Forest", [
        [(122, 123), (348, 123), (348, 170), (122, 170)],
        [(123, 133), (95, 136), (70, 142), (55, 155), (52, 170), (58, 185), (70, 194), (85, 192), (82, 180), (95, 172), (123, 170)],
        [(347, 133), (380, 136), (405, 143), (420, 155), (424, 172), (418, 188), (405, 195), (395, 190), (400, 178), (390, 172), (347, 170)]]),
}
IN_FRAME = {"Ironforge", "Orgrimmar"}   # plans that run into the art's torn frame: fade out inside it
SOFT = 50                               # art px over which the cut fades, out from the outline
FRAME = (10, 28)                        # art px from the art's edge where a cut is gone / whole (the torn frame)

g = (here.parents[1] / "source/src/gdata.js").read_text(encoding="utf-8")
RECT = {r[0]: r[1:5] for r in json.loads(re.search(r'"cities":(\[\[.*?\]\])', g).group(1))}
RECT.update({r[0]: r[2:6] for r in json.loads(re.search(r'"zones":(\[\[.*?\]\])', g).group(1))})
yy, xx = np.mgrid[0:668, 0:1002]
OLD = np.asarray(Image.open(here / "city-mask.png").convert("L")).astype(np.float32) / 255
INSIDE = np.clip((np.minimum(np.minimum(xx, 1001 - xx), np.minimum(yy, 667 - yy)) - FRAME[0]) / (FRAME[1] - FRAME[0]), 0, 1)

def soft(poly):
    m = Image.new("L", (1002, 668), 0); ImageDraw.Draw(m).polygon(poly, fill=255)
    m = m.filter(ImageFilter.MaxFilter(2 * (SOFT // 3) + 1)).filter(ImageFilter.GaussianBlur(SOFT / 3))
    return np.asarray(m).astype(np.float32)

def cut(city):
    m = soft(PLAN[city])
    if city in IN_FRAME: m *= INSIDE
    m = np.maximum(m, soft(TITLE[city]) * INSIDE)
    if city in ZBANNER:
        zone, shapes = ZBANNER[city]; cx, cy, cw, ch = RECT[city]; zx, zy, zw, zh = RECT[zone]
        to = lambda x, y: ((zx + x / 1002 * zw - cx) / cw * 1002, (zy + y / 668 * zh - cy) / ch * 668)
        # (that banner often runs past the city's art: there the cover fades out as the site's old soft edge did)
        for s_ in shapes: m = np.maximum(m, soft([to(*p) for p in s_]) * OLD)
    return Image.fromarray(np.clip(m + 0.5, 0, 255).astype(np.uint8))

def edge(slug):
    return cut(NAMES[slug]) if slug in NAMES else Image.open(here / "city-mask.png").convert("L")

if sys.argv[1] == "--recut":
    for slug in CITIES:
        f = docs / "cities" / f"{slug}.webp"; im = Image.open(f).convert("RGB").convert("RGBA")
        im.putalpha(edge(slug)); im.save(f, lossless=True, quality=100, method=6); print("recut", slug)
    sys.exit(0)
work = Path(sys.argv[1])
rd = lambda t: list(csv.DictReader(open(work / "db" / f"{t}.csv", encoding="utf-8")))
art = {r["UiMapID"]: r["UiMapArtID"] for r in rd("UiMapXMapArt")}
tiles = rd("UiMapArtTile")
for slug, ui in CITIES.items():
    im = Image.new("RGB", (1024, 768))
    for t in tiles:
        if t["UiMapArtID"] == art[ui]:
            im.paste(Image.open(work / "f" / f"{t['FileDataID']}.blp").convert("RGB"), (int(t["ColIndex"]) * 256, int(t["RowIndex"]) * 256))
    im = im.crop((0, 0, 1002, 668)).convert("RGBA"); im.putalpha(edge(slug))
    im.save(docs / "cities" / f"{slug}.webp", lossless=True, quality=100, method=6)
    print("wrote", slug)
