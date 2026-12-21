"""The world map shown when zoomed out: source/old-map/azeroth.webp, the game's own pixels with no compression loss.

The game draws its world map (interface/worldmap/world/world1-12.blp, 4 x 3 tiles of 256 px) cropped to 1002x668.
This pastes the tiles together, crops, and saves a lossless WebP, so the picture on the site is exactly the game's.

Inputs, from the WoW: Forever client (build 1.60.1.71139) via wago.tools:
  <work>/world<N>.blp   N = 1..12, https://wago.tools/api/casc/<FileDataID>?download&version=1.60.1.71139
                        (FileDataIDs 273212 273219 273216 273209 273217 273210 273220 273218 273211 273213 273214 273215)
Run:  python world-map.py <work>          (Pillow; run from the repository)
"""
import sys
from pathlib import Path
from PIL import Image

work = Path(sys.argv[1]); docs = Path(__file__).resolve().parents[1] / "old-map"
im = Image.new("RGB", (1024, 768))
for i in range(12):
    im.paste(Image.open(work / f"world{i + 1}.blp").convert("RGB"), ((i % 4) * 256, (i // 4) * 256))
im.crop((0, 0, 1002, 668)).save(docs / "azeroth.webp", lossless=True, quality=100, method=6)
print("wrote", docs / "azeroth.webp")
