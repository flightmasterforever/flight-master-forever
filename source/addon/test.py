"""The addon's planner against the website's: the same trips, asked of both, have to come out the same.

    python ../build.py --test
    python data.py
    python test.py             (needs playwright and lupa; set CHROME to use an installed Chrome)

Every start and destination for both factions, then trips with teleports, stops, flight points not learned and
cooldowns. Expect "different 0" (a tie: other steps, but the same time and fare to the last digit).
"""
import multiprocessing, os, pathlib, re, sys, time
import lupa.lua51 as lupa
from playwright.sync_api import sync_playwright
here = pathlib.Path(__file__).resolve().parent
addon = here.parent.parent / "addon" / "FlightMasterForever"

JS = """() => { const F = window.__fm, N = F.N, base = { hearth: { A: null, H: null }, mage: 0, druid: false, gadget: false, ever: false, gnome: false };
  const show = () => F.routes.filter(r => !r.none).map(r => [r.legs.map(l => [l.kind, l.label, l.a, l.b, (l.via || []).join(",")].join(":")).join("|"),
    r.total.toFixed(3), r.fare, r.cheap || 0, r.cheapest ? 1 : 0, (/^If you/.test(r.why || "") ? r.why.slice(18) : "")].join(" "));
  const out = [];
  const run = (fac, ch, a, b, vias, avoid, cool) => { F.setFac(fac); F.setCh({ ...base, ...ch }); F.set(a, b); F.setVias(vias); F.setAvoid(avoid); F.setCool(cool); F.solve();
    out.push([fac, ch, a, b, vias, avoid, cool, show()]) };
  const of = f => Object.values(N).filter(o => o.f.has(f) && !o.druid);
  for (const f of ["A", "H"]) { const p = of(f).map(o => o.id); for (const a of p) for (const b of p) if (a != b) run(f, {}, a, b, [], [], []) }
  let seed = 7; const rnd = n => (seed = (seed * 48271) % 2147483647) % n, pick = a => a[rnd(a.length)];
  const chars = [{}, { mage: 20 }, { mage: 30 }, { mage: 60 }, { druid: true }, { gadget: true, ever: true }, { gnome: true, mage: 60, ever: true }];
  for (let k = 0; k < 3000; k++) { const f = k % 2 ? "H" : "A", p = of(f), homes = p.filter(o => !o.inst), fps = homes.filter(o => o.fp), id = a => pick(a).id;
    const trip = [id(p)]; for (const n = 2 + (k % 3 ? 0 : 1 + rnd(3)); trip.length < n;) { const q = id(p); if (q != trip[trip.length - 1]) trip.push(q) }
    const av = new Set(); for (let i = [0, 1, 3, 12][rnd(4)]; i > 0; i--) av.add(id(fps));
    run(f, { ...pick(chars), hearth: { A: null, H: null, [f]: rnd(3) ? id(homes) : null } }, trip[0], trip[trip.length - 1], trip.slice(1, -1), [...av], rnd(4) ? [] : ["Hearthstone"]) }
  return out }"""

ASK = """function(ns, fac, hearth, tele, druid, gnome, a, b, vias, avoid, cool)
  local R, C = ns.Router, ns.Router.C
  local function ids(s) local t = {} for x in s:gmatch("[^,]+") do t[#t + 1] = tonumber(x) end return t end
  C.fac, C.druid, C.gnome, C.tele, C.avoid, C.cool = fac, druid, gnome, {}, {}, {}
  for l in tele:gmatch("[^|]+") do C.tele[l] = true end
  if hearth then C.tele.Hearthstone = hearth end
  for _, id in ipairs(ids(avoid)) do C.avoid[id] = true end
  if cool then C.cool.Hearthstone = true end
  local out = {}
  for i, r in ipairs(R.Solve(a, b, ids(vias))) do
    local legs = {}
    for j, l in ipairs(r.legs) do legs[j] = table.concat({ l.kind, l.label, l.a, l.b, table.concat(l.via, ",") }, ":") end
    out[i] = ("%s %.3f %d %d %d %s"):format(table.concat(legs, "|"), r.total, r.fare, r.cheap or 0, r.cheapest and 1 or 0, r.without and R.N[r.without].name or "")
  end
  return table.concat(out, "\\n")
end"""

def compare(trips):
    """One share of the trips, in a planner of its own: [different], ties, seconds in all, slowest."""
    L = lupa.LuaRuntime(unpack_returned_tuples=True)
    load = L.eval("function(src, name, ns) return assert(loadstring(src, '@' .. name))('FlightMasterForever', ns) end")
    ns = L.eval("{}")
    for f in ("Data.lua", "Router.lua"): load((addon / f).read_text(encoding="utf-8"), f, ns)
    ask = L.eval(ASK); bad, ties, slow, total = [], 0, 0, 0.0
    j = lambda x: ",".join(map(str, x))
    # each route's time and fare: two answers with the same ones are a tie (the numbers' last digits decide it)
    sums = lambda rs: sorted(tuple(re.search(r" (\d+\.\d+) (\d+) \d+ [01]", r).groups()) for r in rs)
    for fac, ch, a, b, vias, avoid, cool, routes in trips:
        m = ch.get("mage", 0); A = fac == "A"; tele = []
        if m >= 20: tele += ["Teleport: Stormwind", "Teleport: Ironforge"] if A else ["Teleport: Orgrimmar", "Teleport: Undercity"]
        if m >= 30: tele += ["Teleport: Darnassus" if A else "Teleport: Thunder Bluff"]
        if m >= 50: tele += ["Teleport: Dalaran"]
        if ch.get("druid"): tele += ["Teleport: Moonglade"]
        if ch.get("gadget"): tele += ["Ultrasafe Transporter: Gadgetzan"]
        if ch.get("ever"): tele += ["Dimensional Ripper - Everlook"]
        t = time.perf_counter()
        got = ask(ns, fac, (ch.get("hearth") or {}).get(fac), "|".join(tele), bool(ch.get("druid")), bool(ch.get("gnome")), a, b, j(vias), j(avoid), bool(cool))
        t = time.perf_counter() - t; slow = max(slow, t); total += t
        got = [x.rstrip() for x in got.split("\n") if x]; want = [x.rstrip() for x in routes]
        if got != want:
            if sums(got) == sums(want): ties += 1
            else: bad.append((fac, ch, a, b, vias, avoid, cool, want, got))
    return bad, ties, total, slow

if __name__ == "__main__":
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None)
        pg = b.new_page(); pg.set_default_timeout(600000)
        pg.goto((here.parent / "test" / "index.html").as_uri()); pg.wait_for_timeout(1500)
        want = pg.evaluate(JS); b.close()
    n = os.cpu_count() or 1
    with multiprocessing.get_context("spawn").Pool(n) as pool: parts = pool.map(compare, [want[i::n] for i in range(n)])
    bad = [x for q in parts for x in q[0]]
    for x in bad[:6]: print("DIFFERENT", *x[:7], "\n  site ", "\n        ".join(x[7]), "\n  addon", "\n        ".join(x[8]))
    print(f"{len(want)} trips: different {len(bad)}, ties {sum(q[1] for q in parts)}; planning takes {sum(q[2] for q in parts) / len(want) * 1000:.1f} ms on average, {max(q[3] for q in parts) * 1000:.0f} ms at most")
    sys.exit(1 if bad else 0)
