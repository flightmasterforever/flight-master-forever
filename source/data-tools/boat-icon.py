"""Boat icon from the game: the world map's boat (atlas "Ships_CargoShip-Map", 94x94 at 1,1 in
interface file 1119116, a 128x128 BLP), trimmed to its artwork and centered on a square, into docs/icons/boat-m.png.

    curl -o 1119116.blp "https://wago.tools/api/casc/1119116?download"
    python boat-icon.py 1119116.blp

Then run bake-sprites.js to bake the map's glowing boat (docs/icons/boat-glow.png) from it.
(The zeppelin, "vehicle-air-horde", is 64x64 in the game, the size docs/icons/zeppelin-m.png already has.)
"""
import pathlib, sys
from PIL import Image
im = Image.open(sys.argv[1]).convert("RGBA").crop((1, 1, 95, 95))
art = im.crop(im.getchannel("A").getbbox())
s = max(art.size)
out = Image.new("RGBA", (s, s), (0, 0, 0, 0))
out.paste(art, ((s - art.width) // 2, (s - art.height) // 2))
dst = pathlib.Path(__file__).resolve().parents[2] / "docs" / "icons" / "boat-m.png"
out.save(dst, optimize=True)
print("wrote", dst, out.size)
