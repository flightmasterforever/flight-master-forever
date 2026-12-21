"""The open sea around the map sheet (docs/tv/sea.webp, lossless, half a pixel a map unit).

The page can show more than the 3006 x 2004 sheet: on wide screens it opens with both continents to the right of the
panel. This picture carries the sea on past the sheet's edges. Next to the sheet it mirrors the sheet's own sea, so no
edge shows; further out it goes over to the same soft noise, and at its own edge to one flat color, which is also the
page's background (SEA_END, `body` in shell.html). Only sea is drawn: nothing here pretends to be land.

    python surround.py           (run from source/data-tools/newmap, after pyramid.py, then run pyramid.py again; needs numpy and opencv)
"""
import pathlib
import cv2
import numpy as np
from PIL import Image

TV = pathlib.Path(__file__).resolve().parents[3] / "docs" / "tv"
MW, MH = 3006, 2004                 # the sheet, map units
X0, Y0, W, H = -1800, -1000, 6600, 4000   # this picture, map units (app.js artList has the same numbers)
S = 0.5                             # pixels a map unit
SEA_END = np.array([5, 23, 31], np.float32)


def sheet():
    """The sheet at S pixels a unit, from the quarter-size tiles (0.75 pixels a unit)."""
    out = np.zeros((6 * 256, 9 * 256, 3), np.uint8)
    for r in range(6):
        for c in range(9):
            t = np.array(Image.open(TV / f"d_{r}_{c}@4.webp").convert("RGB"))
            out[r * 256:r * 256 + t.shape[0], c * 256:c * 256 + t.shape[1]] = t
    out = out[:round(MH * .75), :round(MW * .75)].astype(np.float32)
    return cv2.resize(out, (round(MW * S), round(MH * S)), interpolation=cv2.INTER_AREA)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def main():
    sh = sheet()
    h, w = round(H * S), round(W * S)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = xx + X0 * S, yy + Y0 * S                          # sheet pixels
    sw, shh = sh.shape[1], sh.shape[0]
    dx = np.maximum(np.maximum(-x, x - (sw - 1)), 0)
    dy = np.maximum(np.maximum(-y, y - (shh - 1)), 0)
    d = np.hypot(dx, dy) / S                                 # map units outside the sheet
    # the sheet's own sea, mirrored at its edges
    mirror = cv2.remap(sh, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    # the sea as repaint.py makes it: deep color, soft noise, darker toward the corners
    rng = np.random.default_rng(11)
    n = cv2.resize(rng.random((H // 21 + 1, W // 21 + 1)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    n2 = cv2.resize(rng.random((H // 5 + 1, W // 5 + 1)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    v = np.minimum((np.clip(x / sw, 0, 1) - .5) ** 2 + (np.clip(y / shh, 0, 1) - .5) ** 2, .5)
    v += (.5 - v) * smooth(d / 700)
    deep = np.array([7, 32, 43], np.float32) * ((.88 + .18 * n + .06 * n2) * (1 - .55 * v))[..., None]
    out = mirror + (deep - mirror) * smooth((d - 15) / 85)[..., None]
    edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) / S
    out = SEA_END + (out - SEA_END) * smooth(edge / 350)[..., None]
    # under the sheet nothing shows: one flat color, but for a rim that the sheet's edge overlaps
    inside = np.minimum(np.minimum(x, sw - 1 - x), np.minimum(y, shh - 1 - y)) / S
    out[inside > 12] = SEA_END
    Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8)).save(TV / "sea.webp", "WEBP", lossless=True, quality=100, method=6)


if __name__ == "__main__":
    main()
