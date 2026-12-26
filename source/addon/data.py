"""Write the addon's Data.lua from the website's own data, so the two always plan with the same numbers.

    python ../build.py --test
    python data.py            (needs playwright, like the site's tests; set CHROME to use an installed Chrome)

The page is opened and its places, flights, boats and roads are read after app.js has prepared them (dungeon
entrances, Zephras Isle's place on the map and so on). Rerun after any change to gdata.js or to the data in app.js.
"""
import json, os, pathlib
from playwright.sync_api import sync_playwright
here = pathlib.Path(__file__).resolve().parent
out = here.parent.parent / "addon" / "FlightMasterForever" / "Data.lua"

# Site map units -> yards in the game's world, for each continent (0 Eastern Kingdoms, 1 Kalimdor):
# north = N0 - y * NK, west = W0 - x * WK. Fitted to the flight points' positions in the client's TaxiNodes table
# (every one lands within a yard or two).
YARDS = {}

def fit(pairs):
    n = len(pairs); mx = sum(a for a, _ in pairs) / n; my = sum(b for _, b in pairs) / n
    k = sum((a - mx) * (b - my) for a, b in pairs) / sum((a - mx) ** 2 for a, _ in pairs)
    return my - k * mx, -k

def lua(v):
    if v is None: return "nil"
    if v is True: return "true"
    if v is False: return "false"
    if isinstance(v, str): return json.dumps(v, ensure_ascii=False)
    if isinstance(v, (int, float)): return repr(int(v)) if v == int(v) else repr(v)
    if isinstance(v, dict): return "{" + ",".join(f"[{lua(k)}]={lua(x)}" for k, x in v.items()) + "}"
    return "{" + ",".join(lua(x) for x in v) + "}"

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None)
    pg = b.new_page()
    pg.goto((here.parent / "test" / "index.html").as_uri()); pg.wait_for_timeout(1500)
    D = pg.evaluate("""() => { const F = window.__fm, G = F.G;
      return { nodes: Object.values(F.N).map(o => [o.id, o.name, o.zone, [...o.f].join(""), o.x, o.y,
          o.inst ? (o.raid ? "raid" : "dungeon") : o.fp ? "flight" : o.dock ? "dock" : "town", o.druid ? 1 : 0, o.lv || ""]),
        edges: G.edges.map(e => e.slice(0, 5)), rides: F.TR, sails: G.sails, walks: G.walks, towns: G.towns,
        roadP: G.roads.p, roadE: G.roads.e, isle: G.isle, ypu: F.YPU,
        alias: Object.entries(F.ALIAS).map(([k, v]) => [+k, v]), townNick: F.TOWNNICK, zoneNick: F.ZONENICK } }""")
    b.close()

# the flight points' own world positions, in yards (TaxiNodes, build 1.60.1.70245, as listed in OpenMap's FlightData.lua, MIT)
import csv
TAXI = {}
with open(here / "taxinodes.csv", encoding="utf-8") as f:
    for r in csv.DictReader(f): TAXI[int(r["id"])] = (int(r["continent"]), float(r["north"]), float(r["west"]))
worst = 0
for c in (0, 1):
    ps = [(n, TAXI[n[0]]) for n in D["nodes"] if n[0] in TAXI and TAXI[n[0]][0] == c]
    N0, NK = fit([(n[5], t[1]) for n, t in ps]); W0, WK = fit([(n[4], t[2]) for n, t in ps])
    YARDS[c] = [round(N0, 3), round(NK, 6), round(W0, 3), round(WK, 6)]
    worst = max(worst, max(max(abs(N0 - NK * n[5] - t[1]), abs(W0 - WK * n[4] - t[2])) for n, t in ps))
print("yards fit", YARDS, "worst %.2f yd" % worst)
assert worst < 3

L = ["-- Places, flights, boats, zeppelins and roads. Written by source/addon/data.py from the website's data; don't edit.",
     "-- The numbers come from the WoW: Forever client's own tables; docks, sailing paths and dungeon entrances from",
     "-- OpenMap (MIT license, see LICENSE-OpenMap.txt). x, y are the website's map units; `yards` turns them into the game's.",
     "local _, ns = ...", "local D = {}", "ns.Data = D"]
L.append("-- id, name, zone, factions, x, y, kind, druids only, levels\nD.nodes = {\n" + "".join(lua(n) + ",\n" for n in D["nodes"]) + "}")
L.append("-- from, to, copper, yards, { x, y, ... }\nD.edges = {\n" + "".join(lua(e) + ",\n" for e in D["edges"]) + "}")
L.append("-- kind, route, factions, from, to\nD.rides = {\n" + "".join(lua(r) + ",\n" for r in D["rides"]) + "}")
L.append("D.sails = {\n" + "".join(f"[{lua(k)}]={lua(v)},\n" for k, v in D["sails"].items()) + "}")
for k in ("walks", "towns", "roadP", "roadE", "isle", "ypu", "alias", "townNick", "zoneNick"): L.append(f"D.{k} = {lua(D[k])}")
L.append("-- continent -> north at y = 0, yards north per unit, west at x = 0, yards west per unit\nD.yards = " + lua(YARDS))
out.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
print("wrote", out, out.stat().st_size // 1024, "KB;", len(D["nodes"]), "places,", len(D["edges"]), "flights,", len(D["roadE"]) // 2, "road stretches")
