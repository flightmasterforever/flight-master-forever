"""The capital city maps shown up close: docs/cities/<slug>.webp, the game's own pixels with no compression loss.

Each city's map is the game's 1002x668 picture (UiMapArtTile: 4 x 3 tiles of 256 px, cropped), with the soft
see-through edge the site has always used (city-mask.png, the same for every city), saved as lossless WebP.

Inputs, from the WoW: Forever client (build 1.60.1.71139) via wago.tools:
  <work>/db/UiMapXMapArt.csv, UiMapArtTile.csv   https://wago.tools/db2/<table>/csv?build=1.60.1.71139
  <work>/f/<FileDataID>.blp                      https://wago.tools/api/casc/<FileDataID>?download&version=1.60.1.71139
Run:  python cities.py <work>          (Pillow; run from the repository)
"""
import csv, sys
from pathlib import Path
from PIL import Image

work = Path(sys.argv[1]); here = Path(__file__).resolve().parent; docs = here.parents[1] / "docs"
CITIES = {"stormwind-city": "1453", "orgrimmar": "1454", "ironforge": "1455", "thunder-bluff": "1456",
          "darnassus": "1457", "undercity": "1458"}
rd = lambda t: list(csv.DictReader(open(work / "db" / f"{t}.csv", encoding="utf-8")))
art = {r["UiMapID"]: r["UiMapArtID"] for r in rd("UiMapXMapArt")}
tiles = rd("UiMapArtTile")
mask = Image.open(here / "city-mask.png").convert("L")
for slug, ui in CITIES.items():
    im = Image.new("RGB", (1024, 768))
    for t in tiles:
        if t["UiMapArtID"] == art[ui]:
            im.paste(Image.open(work / "f" / f"{t['FileDataID']}.blp").convert("RGB"), (int(t["ColIndex"]) * 256, int(t["RowIndex"]) * 256))
    im = im.crop((0, 0, 1002, 668)).convert("RGBA"); im.putalpha(mask)
    im.save(docs / "cities" / f"{slug}.webp", lossless=True, quality=100, method=6)
    print("wrote", slug)
