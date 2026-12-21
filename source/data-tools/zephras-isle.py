"""Zephras Isle, drawn in the sky north of the Maelstrom: source/old-map/zephras-isle.webp, the game's own pixels, lossless.

The game's Zephras Isle map (UiMap 2521: UiMapArtTile base tiles plus its WorldMapOverlay explored-area tiles,
4 x 3 tiles of 256 px) cut to the island: 459 x 616 pixels from (283, 26), with the cut-out the site has always used
(zephras-isle-mask.png). Then run bake-sprites.js for its halo and shadow (isle-baked.webp).

Inputs, from the WoW: Forever client (build 1.60.1.71139) via wago.tools:
  <work>/db/UiMapArtTile.csv, WorldMapOverlay.csv, WorldMapOverlayTile.csv
                                     https://wago.tools/db2/<table>/csv?build=1.60.1.71139
  <work>/f/<FileDataID>.blp          https://wago.tools/api/casc/<FileDataID>?download&version=1.60.1.71139
Run:  python zephras-isle.py <work>          (Pillow; run from the repository)
"""
import csv, sys
from pathlib import Path
from PIL import Image

work = Path(sys.argv[1]); here = Path(__file__).resolve().parent; docs = here.parent / "old-map"
ART = "2031"  # UiMapArt of Zephras Isle (UiMap 2521)
rd = lambda t: list(csv.DictReader(open(work / "db" / f"{t}.csv", encoding="utf-8")))
blp = lambda f: Image.open(work / "f" / f"{f}.blp").convert("RGBA")
im = Image.new("RGBA", (1024, 768))
for r in rd("UiMapArtTile"):
    if r["UiMapArtID"] == ART: im.paste(blp(r["FileDataID"]), (int(r["ColIndex"]) * 256, int(r["RowIndex"]) * 256))
tiles = rd("WorldMapOverlayTile")
for o in rd("WorldMapOverlay"):
    if o["UiMapArtID"] != ART: continue
    for t in tiles:
        if t["WorldMapOverlayID"] == o["ID"]:
            x, y = int(o["OffsetX"]) + int(t["ColIndex"]) * 256, int(o["OffsetY"]) + int(t["RowIndex"]) * 256
            if x < 1024 and y < 768: im.alpha_composite(blp(t["FileDataID"]), (x, y))
isle = im.convert("RGB").crop((283, 26, 283 + 459, 26 + 616)).convert("RGBA")
isle.putalpha(Image.open(here / "zephras-isle-mask.png").convert("L"))
isle.save(docs / "zephras-isle.webp", lossless=True, quality=100, method=6)
print("wrote", docs / "zephras-isle.webp")
