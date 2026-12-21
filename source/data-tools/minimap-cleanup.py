"""Second pass over the minimap close-up tiles (source/old-map/minimap, made by minimap.py): hide the game's black sea, and
blocks of unfinished terrain picked out by hand.

The game's minimap draws water as near-black. Over open sea minimap.py already leaves the tiles see-through (the
world map art is see-through there), but some coasts sit inside a zone's own map art (Stormwind harbor, the Vile
Reef off Stranglethorn), where the world map draws its parchment sea. There the minimap's black water showed as a
dark smudge over that sea at close zoom. This pass makes such water see-through, so the map's own sea shows:
dark water that is joined to open sea (already see-through, or no tile at all). Lakes and rivers inland keep the
game's look, because joins narrower than about 60 yards (rivers, channels) don't count.

HIDE lists the hand-picked blocks: walled-off squares of unfinished terrain the game's world map doesn't show
(south-east Stranglethorn, below Zul'Gurub: a framed plateau and a flat sand ramp). The world map art shows there.

Only the alpha channel changes; the game's pixels stay exactly as they were (WebP lossless).
Run:  python minimap-cleanup.py            (Pillow + numpy; after minimap.py, from the repository)
"""
import re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

repo = Path(__file__).resolve().parents[2]
mdir = repo / "source" / "old-map" / "minimap"
S = 64            # working pixels per tile (8 game pixels each, ~8 yards)
DARK = 40         # brightest channel below this (smoothed) counts as water
NARROW = 3        # joins narrower than 2*NARROW+1 working pixels (~60 yards) are cut
# hand-picked blocks: continent, then a rectangle in minimap chunks (16 per tile, 33 yards each) as
# (first column, first row, last column, last row), counted across the whole continent (tile column * 16 + chunk)
HIDE = [("e", 34 * 16 + 4, 55 * 16 + 9, 35 * 16 + 15, 56 * 16 + 7)]
LOSSLESS = dict(lossless=True, quality=100, method=6, exact=True)

def shift_or(m):
    o = m.copy(); o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]; return o

def grow(seed, within):
    """every pixel of `within` connected to `seed` (4-neighbors)"""
    cur = seed & within
    while True:
        nxt = shift_or(cur) & within
        if (nxt == cur).all(): return cur
        cur = nxt

def morph(m, r, op):
    im = Image.fromarray(m.astype(np.uint8) * 255)
    f = ImageFilter.MinFilter if op == "erode" else ImageFilter.MaxFilter
    return np.asarray(im.filter(f(2 * r + 1))) > 127

def run(pre, only=None):
    tiles = {}
    for f in mdir.glob(f"{pre}_*.webp"):
        _, c, r = f.stem.split("_"); tiles[(int(c), int(r))] = f
    cs = [k[0] for k in tiles]; rs = [k[1] for k in tiles]
    c0, r0 = min(cs) - 1, min(rs) - 1; W, H = (max(cs) - c0 + 2) * S, (max(rs) - r0 + 2) * S
    lum = np.zeros((H, W), np.float32); alpha = np.zeros((H, W), np.float32)
    for (c, r), f in tiles.items():
        im = Image.open(f).convert("RGBA"); a = np.asarray(im).astype(np.float32)
        small = np.asarray(im.resize((S, S), Image.BOX)).astype(np.float32)
        y, x = (r - r0) * S, (c - c0) * S
        lum[y:y + S, x:x + S] = small[..., :3].max(-1)
        alpha[y:y + S, x:x + S] = small[..., 3]
    water = (lum < DARK) & (alpha > 0)
    sea = morph(morph(alpha < 16, 6, "erode"), 8, "dilate")  # wide see-through areas only, not small holes (caves)
    core = morph(water, NARROW, "erode")                      # water away from narrow joins
    hit = grow(sea & core, core)                    # wide water touching open sea
    hide = grow(morph(hit, NARROW, "dilate") & water, water) & morph(hit, NARROW + 2, "dilate")  # back to its full shape
    for pc, x0, y0, x1, y1 in HIDE:
        if pc == pre:
            q = S // 16
            hide[(y0 - r0 * 16) * q:(y1 + 1 - r0 * 16) * q, (x0 - c0 * 16) * q:(x1 + 1 - c0 * 16) * q] = True
    # pure black (the minimap's "nothing", around city buildings by the harbor) touching what is hidden goes too,
    # however narrow
    black = (lum < 9) & (alpha > 0)
    hide |= grow(shift_or(hide | sea) & black, black)
    print(pre, "water px", int(water.sum()), "hidden", int(hide.sum()))
    if "--preview" in sys.argv:
        v = np.stack([lum, lum, lum], -1) * (alpha[..., None] > 0); v[hide] = [255, 0, 255]
        Image.fromarray(v.clip(0, 255).astype(np.uint8)).save(f"/tmp/qc/water-{pre}.png"); return []
    changed = []
    for (c, r), f in tiles.items():
        y, x = (r - r0) * S, (c - c0) * S
        h = hide[y - 1:y + S + 1, x - 1:x + S + 1] if y > 0 and x > 0 else None
        if h is None or not h.any(): continue
        if only and f.stem not in only: continue
        # keep mask at full size with a soft edge (neighbors' pixels count at the tile edge)
        k = Image.fromarray(((~h) * 255).astype(np.uint8)).resize(((S + 2) * 8,) * 2, Image.BILINEAR)
        k = k.filter(ImageFilter.GaussianBlur(6)).crop((8, 8, 8 + S * 8, 8 + S * 8))
        im = Image.open(f).convert("RGBA"); arr = np.asarray(im).copy()
        if im.size != (S * 8, S * 8): k = k.resize(im.size, Image.BILINEAR)
        na = np.minimum(arr[..., 3], np.asarray(k)).astype(np.uint8)
        if (na == arr[..., 3]).all(): continue
        arr[..., 3] = na
        Image.fromarray(arr, "RGBA").save(f, "webp", **LOSSLESS); changed.append(f.name)
    return changed

if __name__ == "__main__":
    ch = run("e") + run("k")
    print(len(ch), "tiles changed"); print(" ".join(sorted(ch)))
