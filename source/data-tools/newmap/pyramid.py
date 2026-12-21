"""Smaller copies of the map's big pictures for zoomed-out views (name@2.webp is half size, name@4 a quarter, ...).

A browser shrinking a 1024-pixel lossless tile (or the 3072-pixel Maelstrom) to a couple of hundred screen pixels
has to decode the whole picture again at every new zoom, which stalled the map after each zoom out. With copies
made here (Lanczos, lossless) the page loads the smallest copy that still has at least as many pixels as the
screen shows (app.js artSrc), so nothing is drawn coarser than before.

    python pyramid.py            (run from source/data-tools/newmap, after the pictures themselves are made)
"""
import pathlib, sys
from PIL import Image

DOCS = pathlib.Path(__file__).resolve().parents[3] / "docs"
# picture (glob, under docs/) -> how many halvings to make
SETS = {"tv/d_*.webp": 3, "tv/maelstrom1.webp": 4, "tv/maelstrom2.webp": 3, "tv/clouds.webp": 2, "tv/sea.webp": 2, "isle-baked.webp": 3}

def main():
    n = 0
    for pat, levels in SETS.items():
        for src in sorted(DOCS.glob(pat)):
            if "@" in src.stem:
                continue
            im = Image.open(src)
            im.load()
            for lv in range(1, levels + 1):
                div = 2 ** lv
                out = src.with_name(f"{src.stem}@{div}.webp")
                w, h = max(1, round(im.width / div)), max(1, round(im.height / div))
                im.resize((w, h), Image.LANCZOS).save(out, "WEBP", lossless=True, quality=100, method=4)
                n += 1
    print("wrote", n, "pictures")

if __name__ == "__main__":
    main()
