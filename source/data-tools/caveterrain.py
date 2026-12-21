"""The game's own minimap pictures for the caves Blizzard also drew a painted world-map micro map of:
docs/caves/t<uiMapID>.webp, in place of cavemaps.py's m<uiMapID>.webp in "caves" in src/gdata.js.

cavemaps.py draws Blizzard's painted cave maps (parchment-style art). The map is now the game's minimap terrain
(source/data-tools/newmap/), and the game's minimap also draws these caves from above, from the caves' own minimap
pictures, so they match the ground around them. This lays those pictures out the way caves.py does for the other
caves. Caves the game has no minimap pictures for keep their painted map.

Which pictures, and where each goes, comes from the OpenMap addon (MIT license, https://github.com/openmap-world/openmap),
OpenMap/Data/Forever/CaveTerrain.lua (v0.8.19.1), its MapCaveTerrain list:
  [cave uiMapID] = { continent, minX, minY, maxX, maxY (yards), { per picture: file ID, centre X, Y (yards),
    side (yards), rotation (radians), u1, v0 (texcoords 0..u1, v0..1) ... } }   (the same layout as CaveMinimap.lua)
Only the caves cavemaps.py lists (one floor a place) are swapped.

Inputs:
  <work>/CaveTerrain.lua          from OpenMap (above)
  <work>/blp/<FileDataID>.blp     438 pictures: 188 already in caves.py's set, 250 more (4.9 MB, backup
                                  /mnt/project-files/cave-terrain/blp-caveterrain.tgz)
                                  https://wago.tools/api/casc/<FileDataID>?download&version=1.60.1.71542
Run:  python caveterrain.py <work>      (Pillow; run from the repository, after caves.py and cavemaps.py)
"""
import json, math, re, sys
from pathlib import Path
from PIL import Image

work = Path(sys.argv[1]); repo = Path(__file__).resolve().parents[2]
out = repo / "docs" / "caves"
gpath = repo / "source/src/gdata.js"; g = gpath.read_text(encoding="utf-8")
cont = json.loads(re.search(r'"cont":(\{.*?\}),"W"', g).group(1))
REG = {"K": [-11733.299804688, -19733.2109375, 12799.900390625, 17066.599609375],
       "E": [-16000.0, -19199.900390625, 7466.6000976562, 16000.0]}
PPU = 32       # pixels a map unit, as caves.py
LOSSLESS = dict(lossless=True, quality=100, method=6)

def unit(c, X, Y):
    x0, y0, x1, y1 = REG[c]; cx, cy, cw, ch = cont[c]
    return cx + (y1 - Y) / (y1 - y0) * cw, cy + (x1 - X) / (x1 - x0) * ch

m = re.search(r'"caves":(\[\[.*?\]\]),', g)
caves = json.loads(m.group(1))
painted = {int(re.match(r"caves/m(\d+)\.webp", t[0]).group(1)): i for i, t in enumerate(caves) if t[0].startswith("caves/m")}
rows = re.findall(r'\[(\d+)\] = \{ (\d+), (-?[\d.]+), (-?[\d.]+), (-?[\d.]+), (-?[\d.]+), \{([^}]*)\}',
                  (work / "CaveTerrain.lua").read_text(encoding="utf-8"))
done = []
for mid, cn, *_, pics in rows:
    mid = int(mid)
    if mid not in painted: continue
    c = "E" if cn == "0" else "K"
    f = [v.strip() for v in pics.split(",") if v.strip()]
    a = unit(c, 0, 0); b = unit(c, 0, 1000); ypu = 1000 / abs(b[0] - a[0])
    items, us, vs = [], [], []
    for i in range(0, len(f), 7):
        fid, X, Y, side, rot, u1, v0 = f[i:i + 7]
        u, v = unit(c, float(X), float(Y)); sd = float(side) / ypu; h = sd / 2 * math.sqrt(2)
        us += [u - h, u + h]; vs += [v - h, v + h]; items.append((fid, u, v, sd, float(rot), float(u1), float(v0)))
    U0, V0 = min(us), min(vs); W = int(math.ceil((max(us) - U0) * PPU)) + 2; H = int(math.ceil((max(vs) - V0) * PPU)) + 2
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for fid, u, v, sd, rot, u1, v0 in items:
        S = max(2, int(round(sd * PPU))); sq = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        pic = Image.open(work / "blp" / f"{fid}.blp").convert("RGBA")
        pw = max(1, int(round(S / u1))); ph = max(1, int(round(S / (1 - v0))))
        sq.paste(pic.resize((pw, ph), Image.LANCZOS), (0, S - ph))
        sq = sq.rotate(math.degrees(rot), resample=Image.BICUBIC, expand=True)
        im.alpha_composite(sq, (int(round((u - U0) * PPU - sq.width / 2)), int(round((v - V0) * PPU - sq.height / 2))))
    box = im.getbbox()
    if not box: continue
    im = im.crop(box); U0 += box[0] / PPU; V0 += box[1] / PPU
    im.save(out / f"t{mid}.webp", **LOSSLESS)
    (out / f"m{mid}.webp").unlink(missing_ok=True)
    area = sum(1 for a in im.getchannel("A").tobytes() if a > 128) / PPU / PPU
    caves[painted[mid]] = [f"caves/t{mid}.webp", round(U0, 3), round(V0, 3), round(im.width / PPU, 3), round(im.height / PPU, 3), round(area)]
    done.append(mid)
g = g[:m.start(1)] + json.dumps(caves, separators=(",", ":")) + g[m.end(1):]
gpath.write_text(g, encoding="utf-8")
print("cave minimap pictures", len(done), sorted(done), "kept painted", sorted(set(painted) - set(done)))
