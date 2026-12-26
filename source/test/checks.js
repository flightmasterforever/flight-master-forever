// Route-finder test suite: run inside the test page (window.__fm).
(() => {
  const F = window.__fm, N = F.N, R = { data: [], pairs: {}, options: [], spot: [], perf: {} };
  const name = id => N[id] ? N[id].name : String(id);
  const nodes = Object.values(N);
  const edgeKey = (a, b) => a + ">" + b;
  const EDGE = new Map(F.EDG.map(e => [edgeKey(e[0], e[1]), e]));

  // ---------- A. data sanity ----------
  for (const e of F.EDG) {
    const [a, b, , len, pts] = e, A = N[a], B = N[b];
    const share = [...A.f].some(f => B.f.has(f));
    if (!share) R.data.push(`flight ${name(a)} -> ${name(b)} links nodes with no faction in common`);
    if (!EDGE.has(edgeKey(b, a))) R.data.push(`flight ${name(a)} -> ${name(b)} has no return flight`);
    const straight = Math.hypot(A.x - B.x, A.y - B.y) * F.YPU;
    if (len < straight * 0.97) R.data.push(`flight ${name(a)} -> ${name(b)} is shorter (${len|0} yd) than the straight line (${straight|0} yd)`);
    if (len > straight * 3.2 && straight > 300) R.data.push(`flight ${name(a)} -> ${name(b)} is ${(len / straight).toFixed(1)}x the straight line`);
    if (pts && pts.length >= 4) {
      const d0 = Math.hypot(pts[0] - A.x, pts[1] - A.y), d1 = Math.hypot(pts[pts.length - 2] - B.x, pts[pts.length - 1] - B.y);
      if (d0 > 12 || d1 > 12) R.data.push(`flight path ${name(a)} -> ${name(b)} starts/ends ${d0.toFixed(0)}/${d1.toFixed(0)} units off its nodes`);
    }
    if (!(F.secs(e) > 0)) R.data.push(`flight ${name(a)} -> ${name(b)} has a bad time`);
  }

  // ---------- B. every pair, both factions, no extras ----------
  const base = { hearth: { A: null, H: null }, mage: 0, druid: false, gadget: false, ever: false, gnome: false };
  const t0 = performance.now();
  for (const fac of ["A", "H"]) {
    F.setFac(fac); F.setCh(base);
    const pts = nodes.filter(o => o.f.has(fac) && !o.druid);
    const out = R.pairs[fac] = { pairs: 0, unreachable: [], problems: [], slowest: null };
    for (const a of pts) for (const b of pts) {
      if (a.id === b.id || (a.name === b.name && a.zone === b.zone)) continue;
      out.pairs++;
      F.set(a.id, b.id); F.solve();
      const rs = F.routes;
      if (!rs.length || rs[0].none) { out.unreachable.push(`${a.name} -> ${b.name}`); continue; }
      const P = m => out.problems.length < 60 && out.problems.push(`${a.name} -> ${b.name}: ${m}`);
      rs.forEach((r, i) => {
        let cur = a.id, seen = new Set([a.id]), sum = 0;
        for (const l of r.legs) {
          if (l.a !== cur) P(`route ${i + 1} legs don't chain`);
          if (!(l.t >= 0) || !isFinite(l.t)) P(`route ${i + 1} has a leg with a bad time`);
          sum += l.t;
          if (seen.has(l.b)) P(`route ${i + 1} visits ${name(l.b)} twice`);
          seen.add(l.b); cur = l.b;
          const B = N[l.b];
          if (!B.f.has(fac)) P(`route ${i + 1} goes through ${B.name}, which ${fac} can't use`);
          if (B.inst && l.b !== b.id) P(`route ${i + 1} passes through the entrance ${B.name}`);
          if (l.kind === "fly") {
            const dir = EDGE.has(edgeKey(l.a, l.b)), game = gameChain(l.a, l.b, r.ex);
            const want = dir ? [] : game;
            if (!want) P(`route ${i + 1} flies ${name(l.a)} -> ${name(l.b)}, which the game can't book`);
            else if (JSON.stringify(want) !== JSON.stringify(l.via || [])) P(`route ${i + 1} flight ${name(l.a)} -> ${name(l.b)} stops don't match the game`);
            const seq = [l.a, ...(l.via || []), l.b]; let tt = 0; for (let q = 0; q + 1 < seq.length; q++) { const e = EDGE.get(edgeKey(seq[q], seq[q + 1])); if (!e) P(`missing hop`); else tt += F.secs(e) }
            if (Math.abs(tt + 8 - l.t) > 0.5) P(`route ${i + 1} flight time doesn't match its hops`);
            if ([l.a, ...(l.via || []), l.b].some(x => N[x].druid)) P(`route ${i + 1} uses the druid flight master without Druid`);
          }
          if (l.kind === "ride") {
            const ok = F.TR.some(t => t[1] === l.route && F.tUse(t) &&
              (N[t[3]].name === N[l.a].name) && (N[t[4]].name === N[l.b].name));
            if (!ok) P(`route ${i + 1} takes ${l.label} ${name(l.a)} -> ${name(l.b)}, which doesn't sail that way for ${fac}`);
          }
          if (l.kind === "tele") P(`route ${i + 1} uses ${l.label} with no teleports enabled`);
          if (l.kind === "walk") {
            const ends = [N[l.a], N[l.b]];
            if (!ends.some(o => o.inst || o.town || o.dock || o.druid) && !F.G.walks.some(w => (w[0] === l.a && w[1] === l.b) || (w[1] === l.a && w[0] === l.b)))
              P(`route ${i + 1} rides overland ${name(l.a)} -> ${name(l.b)} between two flight points`);
            if (l.t > 900) P(`route ${i + 1} has a ${Math.round(l.t / 60)} min ride ${name(l.a)} -> ${name(l.b)}`);
          }
        }
        if (cur !== b.id) P(`route ${i + 1} doesn't end at the destination`);
        if (Math.abs(sum - r.total) > 0.01) P(`route ${i + 1} total ${r.total} != sum of legs ${sum}`);
        // a landing to book again only counts as faster when it saves at least REBOOK seconds
        // and a cheaper route within NEAR seconds of the fastest is shown as the fastest
        const w = F.wt;
        if (i > 0 && w(r) + 1.01 < w(rs[0]) && (r.fare <= rs[0].fare || w(r) + F.NEAR + 1.01 < w(rs[0]))) P(`an alternative is faster than the first route`);
        // fares: each flight costs the sum of its hops, a route the sum of its flights
        let fare = 0;
        for (const l of r.legs) {
          if (l.kind === "fly") { const seq = [l.a, ...(l.via || []), l.b]; let c = 0; for (let q = 0; q + 1 < seq.length; q++) { const e = EDGE.get(edgeKey(seq[q], seq[q + 1])); if (e) c += e[2] } if (c !== l.cost) P(`route ${i + 1} flight ${name(l.a)} -> ${name(l.b)} costs ${l.cost}, its hops ${c}`) }
          else if (l.cost) P(`route ${i + 1} charges for a ${l.kind} leg`);
          fare += l.cost || 0;
        }
        if (fare !== r.fare) P(`route ${i + 1} fare ${r.fare} != sum of legs ${fare}`);
        if (r.cheap != null) {
          if (i !== 1) P(`cheaper route is not second`);
          if (r.cheap !== rs[0].fare - r.fare) P(`cheaper route's saving is wrong`);
          if (!F.worthIt(r, rs[0])) P(`cheaper route isn't worth it: saves ${r.cheap}c for ${Math.round(r.total - rs[0].total)} sec more`);
        }
      });
      // "Cheapest" only on the first route, never next to a Cheaper card, and only when every other way shown costs
      // at least 1 silver more (or anything at all, when it's free)
      rs.forEach((r, i) => { if (r.cheapest && (i !== 0 || rs.some((o, k) => k > 0 && (o.fare < r.fare + (r.fare ? 100 : 1) || o.cheap != null)))) P(`route ${i + 1} is marked cheapest but isn't`) });
      if (rs.length > 1 && !rs[0].cheapest && rs[0].fare === 0 && rs.slice(1).every(o => o.fare > 0)) P(`a free fastest route isn't marked cheapest`);
      out.cheapest = (out.cheapest || 0) + (rs[0].cheapest ? 1 : 0); out.shown = (out.shown || 0) + (rs.length > 1 ? 1 : 0);
      const sigs = rs.map(r => r.legs.map(l => l.kind + [l.a, ...(l.via || []), l.b].join(">")).join("|"));
      if (new Set(sigs).size !== sigs.length) P(`duplicate alternatives`);
      const direct = EDGE.get(edgeKey(a.id, b.id));
      if (direct && fly(a.id) && fly(b.id) && rs[0].total > F.secs(direct) + 8.5) P(`best route (${rs[0].total | 0}s) is slower than the direct flight (${F.secs(direct) | 0}s)`);
      if (!out.slowest || rs[0].total > out.slowest.t) out.slowest = { t: rs[0].total, pair: `${a.name} -> ${b.name}` };
    }
  }
  function fly(id) { return F.fly(id) }
  // the game's booking rule, worked out independently of the app: direct if there's a direct flight,
  // otherwise the shortest chain by flight-path length over the faction's flight points
  function gameChain(a, b, ex) {
    const ok = id => N[id] && N[id].fp && F.fly(id) && !(ex && ex.has(id));
    const D = new Map([[a, 0]]), P = new Map(), done = new Set();
    for (;;) { let u = null; for (const [k, d] of D) if (!done.has(k) && (u === null || d < D.get(u))) u = k; if (u === null) break; done.add(u);
      for (const e of F.G.edges) if (e[0] === u && ok(e[1])) { const nd = D.get(u) + e[3]; if (!D.has(e[1]) || nd < D.get(e[1])) { D.set(e[1], nd); P.set(e[1], u) } } }
    if (!D.has(b)) return null; const via = []; let c = P.get(b); while (c !== a) { via.unshift(c); c = P.get(c) } return via
  }
  R.perf.pairsMs = Math.round(performance.now() - t0);

  // ---------- C. options: only help, and are used correctly ----------
  const best = (fac, f, t, o) => { F.setFac(fac); F.setCh({ ...base, ...o }); F.set(f, t); F.solve(); return F.routes[0] };
  const ids = fac => nodes.filter(o => o.f.has(fac) && !o.druid && !o.inst).map(o => o.id);
  const sample = (arr, n) => { const s = []; for (let i = 0; i < n; i++)s.push(arr[(i * 7919) % arr.length]); return s };
  const OPTS = {
    A: [{ hearth: { A: 26, H: null } }, { mage: 20 }, { mage: 30 }, { mage: 50 }, { druid: true }, { gadget: true }, { ever: true }],
    H: [{ hearth: { A: null, H: 23 } }, { mage: 20 }, { mage: 30 }, { mage: 50 }, { druid: true }, { gadget: true }, { ever: true }, { gnome: true }]
  };
  for (const fac of ["A", "H"]) {
    const I = ids(fac), S = sample(I, 40), T = sample(I.slice().reverse(), 40);
    for (const o of OPTS[fac]) {
      let worse = 0, used = 0, bad = [];
      for (let i = 0; i < S.length; i++) {
        const f = S[i], t = T[i]; if (f === t) continue;
        const b0 = best(fac, f, t, {}), b1 = best(fac, f, t, o);
        if (b0.none || b1.none) continue;
        // (a cheaper route within NEAR sec of the fastest is shown as the fastest, so allow that much)
        if (b1.total > b0.total + 0.5 && !(b1.fare <= b0.fare && F.wt(b1) <= F.wt(b0) + F.NEAR + 0.5)) { worse++; bad.push(`${name(f)} -> ${name(t)} got slower (${b0.total | 0}s -> ${b1.total | 0}s)`) }
        b1.legs.forEach((l, k) => {
          if (l.kind !== "tele") return; used++;
          if (l.label !== "Gnomeregan Teleporter" && k !== 0) bad.push(`${name(f)} -> ${name(t)}: ${l.label} used mid-route`);
          if (l.label !== "Gnomeregan Teleporter" && l.a !== f) bad.push(`${name(f)} -> ${name(t)}: ${l.label} not cast from the start`);
        });
      }
      R.options.push({ fac, option: JSON.stringify(o), sampled: S.length, teleportsUsed: used, slower: worse, issues: bad.slice(0, 5) });
    }
  }

  // ---------- E. "Not learned?": leaving out a flight point the fastest route uses ----------
  R.avoid = { tried: 0, unreachable: [], problems: [] };
  for (const fac of ["A", "H"]) {
    F.setFac(fac); F.setCh(base);
    const pts = nodes.filter(o => o.f.has(fac) && !o.druid && !o.inst);
    for (let i = 0; i < 150; i++) {
      const a = pts[(i * 37) % pts.length], b = pts[(i * 89 + 7) % pts.length];
      if (a.id === b.id || a.name === b.name) continue;
      F.setAvoid([]); F.set(a.id, b.id); F.solve();
      const r0 = F.routes[0]; if (!r0 || r0.none) continue;
      const used = [];
      for (const l of r0.legs) if (l.kind === "fly") for (const id of [...(l.via || []), l.b]) if (id !== a.id && N[id].fp && !used.includes(id)) used.push(id);
      for (const x of used) {
        F.setAvoid([x]); F.solve(); R.avoid.tried++;
        const P = m => R.avoid.problems.length < 40 && R.avoid.problems.push(`${fac} ${a.name} -> ${b.name} without ${name(x)}: ${m}`);
        const rs = F.routes;
        if (!rs.length || rs[0].none) { R.avoid.unreachable.push(`${fac} ${a.name} -> ${b.name} without ${name(x)}`); continue }
        rs.forEach((r, k) => {
          let cur = a.id, sum = 0;
          if (!r.ex || !r.ex.has(x)) P(`route ${k + 1} doesn't record ${name(x)} as left out`);
          r.legs.forEach((l, j) => {
            if (l.a !== cur) P(`route ${k + 1} legs don't chain`); cur = l.b; sum += l.t;
            if (l.kind === "fly") {
              if (l.a === x || l.b === x || (l.via || []).includes(x)) P(`route ${k + 1} still flies to or through ${name(x)}`);
              const dir = EDGE.has(edgeKey(l.a, l.b)), game = gameChain(l.a, l.b, r.ex);
              if (!game) P(`route ${k + 1} flies ${name(l.a)} -> ${name(l.b)}, which the game can't book`);
              else if (JSON.stringify(dir ? [] : game) !== JSON.stringify(l.via || [])) P(`route ${k + 1} flight ${name(l.a)} -> ${name(l.b)} stops don't match the game`);
            }
          });
          if (cur !== b.id) P(`route ${k + 1} doesn't end at the destination`);
          if (Math.abs(sum - r.total) > 0.01) P(`route ${k + 1} total doesn't add up`);
          // (running across to somewhere the flights no longer reach can beat flying all the way round)
          const known = l => [...F.G.walks, ...F.G.towns].some(w => (w[0] === l.a && w[1] === l.b) || (w[1] === l.a && w[0] === l.b));
          const ranIn = r.legs.some(l => l.kind === "walk" && !known(l));
          if (!ranIn && r.total + 0.5 < r0.total && !(r.fare > r0.fare && F.wt(r) + F.NEAR + 0.5 >= F.wt(r0))) P(`route ${k + 1} is faster than the route with every flight point`);
        });
      }
    }
  }
  F.setAvoid([]);

  // ---------- D. spot checks against known in-game journeys ----------
  const byName = (n, fac) => nodes.find(o => o.name === n && o.f.has(fac) && (!o.druid || n === 'Nighthaven'));
  const spot = (fac, a, b, expect, o = {}) => {
    const A = byName(a, fac), B = byName(b, fac);
    if (!A || !B) { R.spot.push({ fac, route: `${a} -> ${b}`, ok: false, got: "node missing" }); return }
    const r = best(fac, A.id, B.id, o);
    const got = r.none ? "no route" : F.steps(r).map(s => (s.kind === "fly" ? "Fly" : s.kind === "ride" ? s.label : s.kind === "tele" ? s.label : "Ride") + " " + name(s.b)).join(" · ") + ` (${Math.round(r.total / 6) / 10} min)`;
    R.spot.push({ fac, route: `${a} -> ${b}${Object.keys(o).length ? " " + JSON.stringify(o) : ""}`, ok: expect(r, got), got });
  };
  const has = (lab) => (r, g) => g.includes(lab);
  spot("A", "Ironforge", "Stormwind", (r, g) => !g.includes("Tram"), {});
  spot("A", "Stormwind", "Ironforge", (r, g) => !g.includes("Tram"), {});
  spot("H", "Orgrimmar", "Undercity", has("Zeppelin"));
  spot("H", "Orgrimmar", "Grom'gol", has("Zeppelin Grom'gol"));
  spot("A", "Rut'theran Village", "Auberdine", (r, g) => !r.none);
  spot("A", "Menethil Harbor", "Theramore", has("Boat Theramore"));
  spot("A", "Theramore", "Menethil Harbor", has("Boat Menethil"));
  spot("A", "Menethil Harbor", "Southshore", (r, g) => !r.none);
  // the direct Ironforge - Southshore flight beats landing at Menethil Harbor to book again (about 20 sec quicker, twice the fare)
  spot("A", "Ironforge", "Southshore", (r, g) => g.startsWith("Fly Southshore ("));
  spot("A", "Southshore", "Menethil Harbor", (r, g) => !g.includes("Boat Menethil Harbor") || g.includes("Auberdine"));
  spot("H", "Ratchet", "Booty Bay", (r, g) => !r.none);
  spot("A", "Feathermoon", "Thalanaar", (r, g) => !r.none);
  spot("A", "Steamwheedle Port", "Powderfuse Port", has("Boat Powderfuse"));
  spot("A", "Darnassus", "Stormwind", (r, g) => !r.none);
  spot("H", "Thunder Bluff", "Undercity", (r, g) => !r.none);
  spot("A", "Stormwind", "Scholomance", (r, g) => g.endsWith(")") && g.includes("Scholomance"));
  spot("H", "Orgrimmar", "Gnomeregan", has("Gnomeregan Teleporter"), { gnome: true });
  spot("A", "Auberdine", "Nighthaven", has("Ride Nighthaven"));
  spot("A", "Auberdine", "Nighthaven", has("Teleport: Moonglade"), { druid: true });
  spot("A", "Theramore", "Dalaran Skydock", has("Teleport: Dalaran"), { mage: 50 });
  spot("H", "Thunder Bluff", "Orgrimmar", (r, g) => !r.none);
  spot("A", "Ironforge", "Ratchet", (r, g) => !r.none);
  spot("A", "Stormwind", "Valanaar", has("Skyship Valanaar"));
  spot("H", "Orgrimmar", "Shen'dar Village", has("Skyship Valanaar"));
  // each faction has a skyship of its own: Dalaran's for the Alliance, Mulgore's for the Horde
  const via = (yes, no) => (r, g) => g.includes(yes) && !g.includes(no) && g.includes("Skyship");
  for (const a of ["Stormwind", "Gadgetzan", "Auberdine"]) spot("A", a, "Valanaar", via("Dalaran Skydock", "Skywatcher"));
  for (const a of ["Undercity", "Hammerfall", "Orgrimmar"]) spot("H", a, "Valanaar", via("Skywatcher", "Dalaran Skydock"));
  spot("H", "Valanaar", "Thunder Bluff", (r, g) => !r.none);
  spot("H", "Thendal Village", "Undercity", (r, g) => !r.none);
  // the hearthstone isn't spent to save a few seconds or a little silver, but is where it really helps
  for (const [f, t, use] of [[-104, -212, false], [80, 2, true]]) {
    F.setFac("A"); F.setCh({ ...base, hearth: { A: 2, H: null } }); F.set(f, t); F.solve();
    const r = F.routes[0], got = r.legs.some(l => l.label === "Hearthstone");
    R.spot.push({ fac: "A", route: `${name(f)} -> ${name(t)}, hearthstone to Stormwind`, ok: got === use, got: got ? "uses it" : "doesn't use it" });
  }
  F.setCh(base);
  // ---------- F. trips with stops: the planner's trip against every way of sharing out the teleports ----------
  {
    const ONCE = ["Hearthstone", "Teleport: Stormwind", "Teleport: Ironforge", "Teleport: Orgrimmar", "Teleport: Undercity", "Teleport: Darnassus", "Teleport: Thunder Bluff",
      "Teleport: Dalaran", "Teleport: Moonglade", "Ultrasafe Transporter: Gadgetzan", "Dimensional Ripper - Everlook"];
    const out = R.stops = { trips: 0, problems: [], better: 0, saved: 0, slowestMs: 0 };
    let seed = window.__stopSeed || 1; const rnd = n => (seed = (seed * 48271) % 2147483647) % n;
    const chars = [{}, { mage: 60 }, { druid: true }, { gadget: true, ever: true }, { mage: 60, gadget: true, ever: true }, { mage: 30, ever: true, gnome: true }];
    for (let k = 0; k < (window.__stopTrips || 240); k++) {
      const fac = k % 2 ? "H" : "A"; F.setFac(fac);
      const pts = nodes.filter(o => o.f.has(fac) && !o.druid), homes = pts.filter(o => !o.inst), pick = a => a[rnd(a.length)].id;
      F.setCh({ ...base, ...chars[rnd(chars.length)], hearth: { A: null, H: null, [fac]: pick(homes) } });
      const trip = [pick(pts)]; for (const n = 3 + rnd(3); trip.length < n;) { const p = pick(pts); if (p !== trip[trip.length - 1]) trip.push(p) }
      F.set(trip[0], trip[trip.length - 1]); F.setVias(trip.slice(1, -1));
      F.setAvoid(rnd(4) ? [] : [pick(homes.filter(o => o.fp))]); F.setCool(rnd(4) ? [] : ["Hearthstone"]);
      const t = performance.now(); F.solve(); out.slowestMs = Math.max(out.slowestMs, performance.now() - t); out.trips++;
      const r = F.routes[0], P = m => out.problems.push(`${fac} ${trip.map(name).join(" > ")}: ${m}`);
      // cost[i][l]: leg i with only teleport l to hand (the last one: none at all)
      const ls = ONCE.filter(l => !F.cool.has(l)), only = l => new Set(ONCE.filter(x => x !== l)), leg = (i, used) => { F.set(trip[i], trip[i + 1]); return F.route({ tele: 1, ride: 1, used, ex: F.avoid }) };
      const cost = trip.slice(1).map((_, i) => [...ls, null].map(l => { const q = leg(i, only(l)); return q ? q.w : Infinity }));
      const all = (i, left) => i === cost.length ? 0 : Math.min(...cost[i].map((c, j) => j === ls.length ? c + all(i + 1, left) : left & 1 << j ? c + all(i + 1, left & ~(1 << j)) : Infinity).filter(x => x === x));
      const want = all(0, (1 << ls.length) - 1);
      // the old way, for comparison: each leg takes the best teleport still left
      const used = new Set(F.cool); let greedy = 0, greedyW = 0;
      for (let i = 0; i < cost.length; i++) { const q = leg(i, used); if (!q) { greedy = Infinity; break } greedy += q.total; greedyW += q.w; q.legs.forEach(l => ONCE.includes(l.label) && used.add(l.label)) }
      F.set(trip[0], trip[trip.length - 1]);
      if (!r || r.none) { if (want < Infinity) P("no route, but there is one"); continue }
      let cur = trip[0], w = 0; const tele = [], seen = [];
      for (const l of r.legs) { if (l.a !== cur) P("legs don't join up"); cur = l.b; if (l.kind === "tele" && ONCE.includes(l.label)) tele.push(l.label); if (l.stopEnd) seen.push(l.b) }
      if (cur !== trip[trip.length - 1]) P("doesn't end at the destination");
      if (seen.join() !== trip.slice(1, -1).join()) P("misses a stop or changes the order");
      if (new Set(tele).size !== tele.length) P("uses a teleport twice");
      if (tele.some(l => F.cool.has(l))) P("uses a teleport on cooldown");
      if (Math.abs(r.w - want) > 0.01) P(`weighs ${r.w}, the best is ${want}`);
      if (r.w > greedyW + 0.01) P(`${Math.round(r.w - greedyW)} sec slower than taking teleports as they come`);
      if (greedy - r.total > 60) { out.better++; out.saved = Math.max(out.saved, greedy - r.total) }
    }
    F.setVias([]); F.setAvoid([]); F.setCool([]); F.setCh(base);
  }
  return R;
})()
