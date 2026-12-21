(() => {
  const F = window.__fm, N = F.N, bad = [];
  const all = Object.values(N);
  let n = 0;
  for (const fac of ["A", "H"]) {
    F.setFac(fac);
    F.setCh({ hearth: { A: 26, H: 23 }, mage: 50, druid: true, gadget: true, ever: true, gnome: true });
    const pts = all.filter(o => o.f.has(fac));
    for (let i = 0; i < 400; i++) {
      const a = pts[(i * 31) % pts.length], b = pts[(i * 97 + 13) % pts.length];
      if (a.id === b.id) continue;
      F.set(a.id, b.id); F.update(); n++;
      const card = document.getElementById("routes").innerText;
      if (/undefined|NaN|null/.test(card)) bad.push(`${fac} ${a.name} -> ${b.name}: card shows "${card.match(/.{0,30}(undefined|NaN|null).{0,20}/)[0]}"`);
      for (const p of document.querySelectorAll("#map path")) if (/NaN|undefined/.test(p.getAttribute("d") || "")) { bad.push(`${fac} ${a.name} -> ${b.name}: map line has NaN`); break }
      if (/No route/.test(card)) bad.push(`${fac} ${a.name} -> ${b.name}: no route shown`);
    }
  }
  // "Not learned?" adds a chip and re-plans without that flight point; the chip's ✕ puts it back
  F.setFac("A"); F.setCh({ hearth: { A: null, H: null }, mage: 0, druid: false, gadget: false, ever: false, gnome: false });
  const IF = all.find(o => o.name === "Ironforge" && o.f.has("A")), GZ = all.find(o => o.name === "Gadgetzan" && o.f.has("A"));
  F.set(IF.id, GZ.id); F.update();
  const box = document.getElementById("routes"), before = box.innerText, link = box.querySelector("[data-no]");
  if (!link) bad.push("no Not learned? link on Ironforge -> Gadgetzan");
  else {
    const x = +link.dataset.no; link.click();
    const chip = box.querySelector(`[data-un="${x}"]`);
    if (!chip) bad.push("no Not learned chip after Not learned?");
    if (F.routes[0].legs.some(l => l.kind === "fly" && (l.b === x || (l.via || []).includes(x)))) bad.push("route still flies through the left-out flight point");
    if (!/avoid=/.test(location.search)) bad.push("route link doesn't carry the left-out flight point");
    if (chip) { chip.click(); if (box.querySelector("[data-un]")) bad.push("chip didn't go away"); if (box.innerText !== before) bad.push("removing the chip didn't restore the route") }
    box.querySelector("[data-no]").click(); // leave one out again, then start a new trip
    F.set(IF.id, all.find(o => o.name === "Booty Bay" && o.f.has("A")).id); F.update();
    if (box.querySelector("[data-un]")) bad.push("left-out flight points carried over to a new trip");
  }
  // "On cooldown?" on a hearthstone step re-plans without it; the chip's ✕ brings it back
  {
    F.setFac("A"); F.setCh({ hearth: { A: 2, H: null }, mage: 0, druid: false, gadget: false, ever: false, gnome: false });
    const RA = all.find(o => o.name === "Ratchet" && o.f.has("A")), SW = all.find(o => o.name === "Stormwind" && o.f.has("A"));
    F.set(RA.id, SW.id); F.update();
    const box = document.getElementById("routes"), before = box.innerText, cd = box.querySelector('[data-cd="Hearthstone"]');
    if (!cd) bad.push("no On cooldown? link on the hearthstone step (Ratchet -> Stormwind, hearth Stormwind)");
    else {
      cd.click();
      if (F.routes.some(r => r.legs.some(l => l.label === "Hearthstone"))) bad.push("a route still uses the hearthstone on cooldown");
      if (!box.querySelector('[data-uc="Hearthstone"]')) bad.push("no On cooldown chip");
      if (!/cd=hearthstone/.test(location.search)) bad.push("route link doesn't carry the cooldown");
      box.querySelector('[data-uc="Hearthstone"]').click();
      if (box.innerText !== before) bad.push("removing the cooldown chip didn't restore the route");
    }
    F.setCh({ hearth: { A: null, H: null } });
  }
  // dungeon and raid nicknames find the instance, in either faction, and the list names the nickname that matched
  for (const fac of ["A", "H"]) {
    F.setFac(fac);
    for (const [q, want] of [["rfd", "Razorfen Downs"], ["RFK", "Razorfen Kraul"], ["vc", "The Deadmines"], ["van cleef", "The Deadmines"], ["st", "Sunken Temple"],
      ["brd", "Blackrock Depths"], ["ubrs", "Upper Blackrock Spire"], ["zf", "Zul'Farrak"], ["mc", "Molten Core"], ["aq40", "Temple of Ahn'Qiraj"], ["onyxias", "Onyxia's Lair"]]) {
      const r = F.searchList(q);
      if (!r.length || r[0].name !== want) bad.push(`${fac} search "${q}" starts with ${r.length ? r[0].name : "nothing"}, not ${want}`);
    }
    if (F.searchList("storm")[0].name !== "Stormwind" && fac === "A") bad.push("nicknames pushed Stormwind off the top of \"storm\"");
    if (!F.searchList("dm").some(o => o.name === "Dire Maul")) bad.push(`${fac} "dm" doesn't find Dire Maul`);
  }
  // city and zone nicknames: each belongs to one place, none is a dungeon nickname or the start of another place's name
  {
    const owner = new Map(), all = Object.values(F.N), clash = (q, who) => { const k = F.plain(q); if (owner.has(k) && owner.get(k) !== who) bad.push(`nickname "${q}" means both ${owner.get(k)} and ${who}`); owner.set(k, who) };
    const towns = Object.entries(F.TOWNNICK), zones = F.ZONENICK.map(([z, l]) => [z[z.length - 1], l, z]);
    for (const [t, l] of towns) { if (!all.some(o => o.name === t)) bad.push(`nickname for ${t}, which isn't on the map`); l.forEach(q => clash(q, t)) }
    for (const [t, l, z] of zones) { if (!z.every(x => all.some(o => o.zone === x))) bad.push(`nickname for zone ${z}, which isn't on the map`); l.forEach(q => clash(q, t)) }
    for (const [q, who] of owner) {
      for (const id in F.ALIAS) if (F.ALIAS[id].some(a => F.plain(a) === q)) bad.push(`nickname "${q}" (${who}) is also a nickname of ${F.N[id].name}`);
      // (SW is Stormwind to everyone; Swamp of Sorrows still shows below it)
      if (q !== "sw") for (const o of all) for (const n of [o.name, o.zone]) if (n !== who && F.plain(n.replace(/^The /, "")).startsWith(q) && !F.plain(n).startsWith(F.plain(who)) && !F.plain(who).startsWith(F.plain(n))) bad.push(`nickname "${q}" (${who}) is how ${n} starts`);
    }
    for (const fac of ["A", "H"]) {
      F.setFac(fac); const seen = o => o.f.has(fac), groups = q => F.searchList(q).map(o => F.catOf(o)).filter((g, i, a) => g !== a[i - 1]);
      for (const [t, l] of towns) for (const q of l) { const r = F.searchList(q); if (all.some(o => o.name === t && seen(o)) && (r[0] || {}).name !== t) bad.push(`${fac} search "${q}" starts with ${(r[0] || {}).name}, not ${t}`); }
      for (const [t, l, z] of zones) for (const q of l) {
        const r = F.searchList(q), want = new Set(all.filter(o => seen(o) && z.includes(o.zone)).map(o => o.name)), got = r.slice(0, want.size).map(o => o.name);
        for (const w of want) if (!r.some(o => o.name === w)) bad.push(`${fac} search "${q}" misses ${w}`);
        if (want.size && !want.has(got[0])) bad.push(`${fac} search "${q}" starts with ${got[0]}, not a place in ${t}`);
      }
      for (const q of [...owner.keys(), "st", "dm", "sm", "brs"]) { const g = groups(q); if (new Set(g).size !== g.length) bad.push(`${fac} search "${q}" lists a group twice: ${g}`) }
    }
    F.setFac("A"); { const r = F.searchList("sw").map(o => o.name); if (r[0] !== "Stormwind" || !r.includes("Sunken Temple")) bad.push(`A search "sw" lists ${r}, not Stormwind first and Swamp of Sorrows after`) }
    if ((F.hearthList("if")[0] || {}).name !== "Ironforge") bad.push("hearthstone search \"if\" doesn't find Ironforge");
    F.setFac("H"); if ((F.hearthList("uc")[0] || {}).name !== "Undercity") bad.push("hearthstone search \"uc\" doesn't find Undercity");
  }
  F.setFac("A");
  { const inp = document.getElementById("toIn"); inp.focus(); inp.value = "vc"; inp.dispatchEvent(new Event("input"));
    const li = document.querySelector("#toIn ~ ul li[data-i='0']");
    if (!li || !/Deadmines/.test(li.textContent) || !li.querySelector(".aka")) bad.push("typing vc doesn't list The Deadmines with its nickname");
    inp.value = ""; inp.blur(); }
  return { rendered: n, bad: bad.slice(0, 30), badCount: bad.length };
})()
