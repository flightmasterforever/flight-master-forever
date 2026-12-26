--------------------------------------------------------------------------------
-- The route planner: the website's (source/src/app.js, "routing"), in Lua. It uses nothing from the game, so
-- source/addon/test.py can run it on every trip and compare it with the website's answers.
--
-- A place ("node") is { id, name, zone, f = { A = true, H = true }, x, y, fp, dock, town, inst, raid, druid }.
-- A route is { nodes, legs, total (seconds), fare (copper) }; a leg is { a, b, kind = "fly" | "ride" | "walk" |
-- "tele", label, cost, t, via, route }.
--------------------------------------------------------------------------------

local _, ns = ...
local D = ns.Data
local R = {}
ns.Router = R

local INF = math.huge
local sqrt, floor, min, max, abs = math.sqrt, math.floor, math.min, math.max, math.abs
local function hypot(x, y) return sqrt(x * x + y * y) end

-- table.sort isn't stable, and places that tie must keep their order (the website's sort does)
local function sorted(list, less)
	for i = 2, #list do
		local v, j = list[i], i - 1
		while j > 0 and less(v, list[j]) do list[j + 1] = list[j] j = j - 1 end
		list[j + 1] = v
	end
	return list
end

--------------------------------------------------------------------------------
-- Places
--------------------------------------------------------------------------------

local N, order = {}, {}
R.N, R.order = N, order
for _, n in ipairs(D.nodes) do
	local kind = n[7]
	local o = { id = n[1], name = n[2], zone = n[3], f = {}, x = n[5], y = n[6], kind = kind, druid = n[8] == 1, lv = n[9],
		fp = kind == "flight", dock = kind == "dock", town = kind == "town", inst = kind == "dungeon" or kind == "raid", raid = kind == "raid" }
	for f in n[4]:gmatch(".") do o.f[f] = true end
	N[o.id] = o
	order[#order + 1] = o
end

-- where the player is, when that isn't one of the places: set by R.SetHere
local HERE = 100000
R.HERE = HERE

local DALARAN, GNOMER, DARNASSUS, TRANSPONDER = -227, -208, -104, "Gnomeregan Teleporter"
R.TRANSPONDER = TRANSPONDER
-- capital cities' flight points: almost every character has them, so no backup route goes around them
local CAPITAL = { [2] = true, [6] = true, [27] = true, [11] = true, [22] = true, [23] = true }

-- names both factions have a place by
local shared = {}
do
	local by = {}
	for _, o in ipairs(order) do
		by[o.name] = by[o.name] or {}
		for f in pairs(o.f) do by[o.name][f] = true end
	end
	for name, f in pairs(by) do if f.A and f.H then shared[name] = true end end
end

--------------------------------------------------------------------------------
-- What the routes are for: the character, and the trip
--   fac       "A" | "H"
--   tele      { ["Hearthstone"] = node id, ["Teleport: Stormwind"] = true, ... }: what this character can cast
--   druid     Nighthaven's flight master is theirs alone
--   gnome     Horde with the Goblin Transponder
--   avoid     { [node id] = true }: flight points not learned
--   learned   { [node id] = true }: flight points known to be learned (no backup route goes around those)
--   cool      { [label] = seconds until it can be used again }: teleports on cooldown. true: don't count on it at all
--------------------------------------------------------------------------------

local C = { fac = "A", tele = {}, avoid = {}, learned = {}, cool = {} }
R.C = C
local from, to

local function vis(id)
	local o = N[id]
	return o and o.f[C.fac] and (not o.druid or C.druid or id == from or id == to) and true or false
end
local function fly(id) return vis(id) and (not N[id].druid or C.druid) or false end
local function findNode(name)
	for _, o in ipairs(order) do if o.name == name and o.f[C.fac] and not o.druid then return o.id end end
end
local function nighthaven()
	for _, o in ipairs(order) do if o.druid and o.f[C.fac] then return o.id end end
end
-- the flight points left out: never the start, as you learn that one by talking to its flight master
local function noFrom(set)
	local out
	for id in pairs(set) do if id ~= from then out = out or {} out[id] = true end end
	return out
end

--------------------------------------------------------------------------------
-- Runs: along the traced roads
--------------------------------------------------------------------------------

local YPU, RUN_SPEED = D.ypu, 9
local RUN_OFFROAD, RUN_ACCESS, RUN_MAX = 25, 40, 15
local OFF = 4           -- leaving the road weighs this many times its length, so runs keep to the roads
local P, E = D.roadP, D.roadE
local adj               -- road point -> { point, length, point, length, ... }
local function px(i) return P[2 * i + 1] end
local function py(i) return P[2 * i + 2] end

local function Roads()
	adj = {}
	for i = 0, #P / 2 - 1 do adj[i] = {} end
	for i = 1, #E, 2 do
		local a, b = E[i], E[i + 1]
		local w = hypot(px(a) - px(b), py(a) - py(b))
		local s, t = adj[a], adj[b]
		s[#s + 1], s[#s + 2] = b, w
		t[#t + 1], t[#t + 2] = a, w
	end
end

-- the points on the roads near a place, one a stretch, nearest first: { distance, stretch's ends, x, y }
local nearCache = {}
local function near(o)
	local hit = nearCache[o.id]
	if hit then return hit end
	local x, y, all, best = o.x, o.y, {}, INF
	for i = 1, #E, 2 do
		local a, b = E[i], E[i + 1]
		local ax, ay = px(a), py(a)
		local dx, dy = px(b) - ax, py(b) - ay
		local L = dx * dx + dy * dy
		if L == 0 then L = 1 end
		local t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / L))
		local qx, qy = ax + t * dx, ay + t * dy
		local d = hypot(x - qx, y - qy)
		if d < best then best = d end
		if d <= best + 20 then all[#all + 1] = { d, a, b, qx, qy } end
	end
	local list = {}
	for _, q in ipairs(all) do if q[1] <= best + 20 then list[#list + 1] = q end end
	sorted(list, function(u, v) return u[1] < v[1] end)
	for i = #list, 9, -1 do list[i] = nil end
	nearCache[o.id] = list
	return list
end

local function plen(q)
	local L = 0
	for i = 2, #q do L = L + hypot(q[i][1] - q[i - 1][1], q[i][2] - q[i - 1][2]) end
	return L
end

-- cut the little Vs where two traced roads meet slightly off each other
local function trim(q)
	for _ = 1, 4 do
		local cut, i = false, 3
		while i < #q - 1 do
			local a, b, c = q[i - 1], q[i], q[i + 1]
			local ux, uy, vx, vy = a[1] - b[1], a[2] - b[2], c[1] - b[1], c[2] - b[2]
			local lu, lv = hypot(ux, uy), hypot(vx, vy)
			if lu > 0 and lv > 0 and min(lu, lv) < 4 and (ux * vx + uy * vy) / (lu * lv) > 0.342 then
				table.remove(q, i)
				cut = true
			else
				i = i + 1
			end
		end
		if not cut then break end
	end
	return q
end

local function roadPath(A, B)
	if not adj then Roads() end
	local SS, TT = near(A), near(B)
	if #SS == 0 or #TT == 0 then return end
	local best, res = INF, nil
	-- both ends on the same stretch of road
	for _, S in ipairs(SS) do
		for _, T in ipairs(TT) do
			if (S[2] == T[2] and S[3] == T[3]) or (S[2] == T[3] and S[3] == T[2]) then
				local L = OFF * S[1] + hypot(S[4] - T[4], S[5] - T[5]) + OFF * T[1]
				if L < best then best, res = L, { { A.x, A.y }, { S[4], S[5] }, { T[4], T[5] }, { B.x, B.y } } end
			end
		end
	end
	local d, prev, start = {}, {}, {}
	local hk, hv, hn = {}, {}, 0          -- a heap: keys and road points
	local function push(v, k)
		hn = hn + 1
		local i = hn
		while i > 1 do
			local q = floor(i / 2)
			if hk[q] <= k then break end
			hk[i], hv[i] = hk[q], hv[q]
			i = q
		end
		hk[i], hv[i] = k, v
	end
	local function pop()
		local k0, v0, k, v = hk[1], hv[1], hk[hn], hv[hn]
		hk[hn], hv[hn] = nil, nil
		hn = hn - 1
		if hn > 0 then
			local i = 1
			while true do
				local l = 2 * i
				if l > hn then break end
				if l < hn and hk[l + 1] < hk[l] then l = l + 1 end
				if hk[l] >= k then break end
				hk[i], hv[i] = hk[l], hv[l]
				i = l
			end
			hk[i], hv[i] = k, v
		end
		return k0, v0
	end
	local function toPoint(i, q) return hypot(px(i) - q[4], py(i) - q[5]) end
	for _, S in ipairs(SS) do
		for e = 2, 3 do
			local v = S[e]
			local k = OFF * S[1] + toPoint(v, S)
			if k < (d[v] or INF) then d[v], start[v] = k, S push(v, k) end
		end
	end
	local goal = {}
	for _, T in ipairs(TT) do
		for e = 2, 3 do
			local v = T[e]
			local k = toPoint(v, T) + OFF * T[1]
			if not goal[v] or k < goal[v][1] then goal[v] = { k, T } end
		end
	end
	local last
	while hn > 0 do
		local k, u = pop()
		if k <= d[u] then
			if k >= best then break end
			local g = goal[u]
			if g and k + g[1] < best then best, last = k + g[1], u end
			local a = adj[u]
			for i = 1, #a, 2 do
				local v, nk = a[i], k + a[i + 1]
				if nk < (d[v] or INF) then d[v], prev[v] = nk, u push(v, nk) end
			end
		end
	end
	if not last then return res, res and plen(res) end
	local ids, u = { last }, last
	while prev[u] do u = prev[u] ids[#ids + 1] = u end
	local S, T = start[u], goal[last][2]
	local pts = { { A.x, A.y }, { S[4], S[5] } }
	for i = #ids, 1, -1 do pts[#pts + 1] = { px(ids[i]), py(ids[i]) } end
	pts[#pts + 1] = { T[4], T[5] }
	pts[#pts + 1] = { B.x, B.y }
	trim(pts)
	return pts, plen(pts)
end

local runs = {}
-- the run between two places: its points and its length (infinite where there's no running)
local function Run(a, b)
	local k = a .. ">" .. b
	local r = runs[k]
	if r then return r end
	local A, B = N[a], N[b]
	local s = hypot(A.x - B.x, A.y - B.y)
	local pts, len
	if s >= 6 then pts, len = roadPath(A, B) end
	if pts then
		local n = #pts
		local a0 = hypot(pts[2][1] - pts[1][1], pts[2][2] - pts[1][2])
		local a1 = hypot(pts[n][1] - pts[n - 1][1], pts[n][2] - pts[n - 1][2])
		if a0 > 150 and a1 > 150 then pts, len = { { A.x, A.y }, { B.x, B.y } }, s
		elseif max(a0, a1) > RUN_ACCESS then len = INF end
	else
		pts, len = { { A.x, A.y }, { B.x, B.y } }, s < RUN_OFFROAD and s or INF
	end
	if len * YPU / RUN_SPEED > RUN_MAX * 60 then len = INF end
	local back = {}
	for i = #pts, 1, -1 do back[#back + 1] = pts[i] end
	r = { pts = pts, len = len }
	runs[k], runs[b .. ">" .. a] = r, { pts = back, len = len }
	return r
end
R.Run = Run
local function runT(a, b) return Run(a, b).len * YPU / RUN_SPEED end

-- the k places of a list nearest to id: the 5 nearest in a straight line, best by run first
local function near2(id, list, k)
	local o, c = N[id], {}
	for _, h in ipairs(list) do if h.id ~= id then c[#c + 1] = { h, hypot(o.x - h.x, o.y - h.y) } end end
	sorted(c, function(p, q) return p[2] < q[2] end)
	local out = {}
	for i = 1, min(5, #c) do
		local t = runT(id, c[i][1].id)
		if t < INF then out[#out + 1] = { c[i][1], t } end
	end
	sorted(out, function(p, q) return p[2] < q[2] end)
	for i = #out, (k or 2) + 1, -1 do out[i] = nil end
	return out, c[1] and c[1][1], c[1] and c[1][2]
end

--------------------------------------------------------------------------------
-- Flights, booked the way the game books them: the direct one if there is one, else the shortest chain by length
--------------------------------------------------------------------------------

local SPEED = 30        -- yards a second
local EDGE, out = {}, {}
R.EDGE = EDGE
for _, e in ipairs(D.edges) do
	EDGE[e[1] .. ">" .. e[2]] = e
	out[e[1]] = out[e[1]] or {}
	table.insert(out[e[1]], e)
end

local flightCache = {}
local function flights(ex)
	local ks = {}
	for id in pairs(ex or {}) do ks[#ks + 1] = id end
	table.sort(ks)
	local key = C.fac .. (C.druid and "d" or "") .. ":" .. table.concat(ks, ",")
	if N[from] and N[from].druid or N[to] and N[to].druid then key = key .. "n" end
	if flightCache[key] then return flightCache[key] end
	local list, ids, ok = {}, {}, {}
	for _, o in ipairs(order) do
		if o.fp and fly(o.id) and not (ex and ex[o.id]) then ids[#ids + 1] = o.id ok[o.id] = true end
	end
	for _, a in ipairs(ids) do
		local dist, prev, done = { [a] = 0 }, {}, {}
		while true do
			local u
			for _, k in ipairs(ids) do if dist[k] and not done[k] and (not u or dist[k] < dist[u]) then u = k end end
			if not u then break end
			done[u] = true
			for _, e in ipairs(out[u] or {}) do
				local v = e[2]
				if ok[v] then
					local nd = dist[u] + e[4]
					if not dist[v] or nd < dist[v] then dist[v], prev[v] = nd, u end
				end
			end
		end
		for _, b in ipairs(ids) do
			if a ~= b and dist[b] then
				local via = {}
				if not EDGE[a .. ">" .. b] then
					local c = prev[b]
					while c ~= a do table.insert(via, 1, c) c = prev[c] end
				end
				local t, cost, p = 0, 0, a
				for i = 1, #via + 1 do
					local q = via[i] or b
					local e = EDGE[p .. ">" .. q]
					t, cost, p = t + e[4] / SPEED, cost + e[3], q
				end
				list[#list + 1] = { a = a, b = b, t = t, cost = cost, via = via }
			end
		end
	end
	flightCache[key] = list
	return list
end

-- the direct flights out of a place, the shortest first: { b, t, cost }
function R.Direct(id)
	local list = {}
	for _, e in ipairs(out[id] or {}) do
		if fly(e[1]) and fly(e[2]) then list[#list + 1] = { b = e[2], t = e[4] / SPEED, cost = e[3] } end
	end
	table.sort(list, function(p, q) if p.t ~= q.t then return p.t < q.t end return p.b < q.b end)
	return list
end
-- the boats and the like from a place, in words: "2 boats, 1 zeppelin"
function R.Rides(id)
	local n, seen, kinds, words = {}, {}, {}, {}
	local name = N[id].name
	for _, t in ipairs(D.rides) do
		if t[3]:find(C.fac, 1, true) and (N[t[4]].name == name or N[t[5]].name == name) and not seen[t[2]] then
			seen[t[2]] = true
			if not n[t[1]] then n[t[1]] = 0 kinds[#kinds + 1] = t[1] end
			n[t[1]] = n[t[1]] + 1
		end
	end
	for i, k in ipairs(kinds) do words[i] = n[k] .. " " .. k:lower() .. (n[k] > 1 and "s" or "") end
	return table.concat(words, ", ")
end

--------------------------------------------------------------------------------
-- The ways from place to place, and the quickest through them
--------------------------------------------------------------------------------

-- The cheaper route: searched at a few rates (seconds a copper is worth), and shown when it's worth it (WorthIt)
local CHEAP_W, CHEAP_MIN, CHEAP_PART, CHEAP_MAXT, CHEAP_TPART, NEAR = { 0.6, 0.3, 0.15, 0.075 }, 100, 0.2, 300, 0.5, 30
local REBOOK = 30       -- landing to book again has to beat flying on by this much
-- a teleport nearly off cooldown is offered with the wait for it counted in: up to WAIT_MAX, and when it's still
-- WAIT_WORTH quicker than going without
local WAIT_MAX, WAIT_WORTH = 600, 60
R.WAIT_MAX = WAIT_MAX
local RIDE = 300        -- a boat, zeppelin or the tram, the wait included

local function rebooks(r)
	local n = 0
	for i = 2, #r.legs do
		if r.legs[i].kind == "fly" and r.legs[i - 1].kind == "fly" and not r.legs[i - 1].stopEnd then n = n + 1 end
	end
	return n
end
local function waits(r)
	for _, l in ipairs(r.legs) do if l.wait then return true end end
end
local function wt(r) return r.total + rebooks(r) * REBOOK + (waits(r) and WAIT_WORTH or 0) end
local function WorthIt(c, f)
	local save, dt = f.fare - c.fare, max(0, wt(c) - wt(f))
	return save >= CHEAP_MIN and save >= f.fare * CHEAP_PART and dt <= CHEAP_MAXT and dt <= f.total * CHEAP_TPART and save / 100 >= dt / 60
end

-- places joined by flight paths or on foot are one land: nobody runs across the sea
local LAND = {}
do
	local function up(x)
		if not LAND[x] or LAND[x] == x then LAND[x] = x return x end
		LAND[x] = up(LAND[x])
		return LAND[x]
	end
	for _, list in ipairs({ D.edges, D.walks, D.towns }) do for _, e in ipairs(list) do LAND[up(e[1])] = up(e[2]) end end
	local size = {}
	for _, o in ipairs(order) do local u = up(o.id) size[u] = (size[u] or 0) + 1 end
	for _, t in ipairs(D.rides) do
		for _, p in ipairs({ { t[4], t[5] }, { t[5], t[4] } }) do
			local a, b = up(p[1]), up(p[2])
			if size[a] == 1 and (size[b] or 0) > 1 then LAND[a] = b end
		end
	end
	for _, o in ipairs(order) do up(o.id) end
end

local NONE = {}
local function graph(opt)
	local g, ex = {}, noFrom(opt.ex or NONE)
	local function add(a, b, c, kind, label, cost, t, via, route, wait)
		if not (c < INF) or (opt.ban == a .. ">" .. b) then return end
		if opt.cheap then c = c + cost * opt.cheap end
		g[a] = g[a] or {}
		table.insert(g[a], { b = b, c = c, kind = kind, label = label, cost = cost, t = t, via = via, route = route, wait = wait })
	end
	for _, f in ipairs(flights(ex)) do add(f.a, f.b, f.t + 8, "fly", "", f.cost, f.t + 8, f.via) end
	-- a dock tied to one faction's flight master in a shared town is used from this faction's flight master there
	local function rv(id)
		if vis(id) then return id end
		if not shared[N[id].name] then return end
		for _, o in ipairs(order) do if o.name == N[id].name and vis(o.id) then return o.id end end
	end
	if opt.ride then
		for _, t in ipairs(D.rides) do
			if t[3]:find(C.fac, 1, true) then
				local a, b = rv(t[4]), rv(t[5])
				if a and b then add(a, b, RIDE, "ride", t[1], 0, RIDE, nil, t[2]) end
			end
		end
	end
	local function walk(a, b, tt, label)
		if not vis(a) or not vis(b) then return end
		local c = tt or runT(a, b)
		add(a, b, c, "walk", label or "", 0, c)
		add(b, a, c, "walk", label or "", 0, c)
	end
	for _, w in ipairs(D.walks) do walk(w[1], w[2]) end
	for _, w in ipairs(D.towns) do
		if w[1] == DARNASSUS then walk(w[1], w[2], 60, "portal") else walk(w[1], w[2]) end
	end
	local hubs = {}
	for _, o in ipairs(order) do if not o.inst and fly(o.id) then hubs[#hubs + 1] = o end end
	if opt.tele and C.tele["Teleport: Dalaran"] and from ~= DALARAN then
		for _, h in ipairs(near2(DALARAN, hubs)) do add(DALARAN, h[1].id, h[2], "walk", "", 0, h[2]) end
	end
	-- an entrance is only ever the start or the end of a route, reached from its two nearest travel points
	for _, o in ipairs(order) do
		if o.inst and (o.id == from or o.id == to) then
			for _, h in ipairs((near2(o.id, hubs))) do
				if o.id == to then add(h[1].id, o.id, h[2], "walk", "", 0, h[2]) else add(o.id, h[1].id, h[2], "walk", "", 0, h[2]) end
			end
		end
	end
	-- from where the player stands: to the nearest travel points, and straight to the destination when that's near
	if from == HERE then
		local list, close, d = near2(HERE, hubs, 3)
		for _, h in ipairs(list) do add(HERE, h[1].id, h[2], "walk", "", 0, h[2]) end
		-- off the roads: make for the nearest, over land the roads don't tell about, so a rough guess of the time
		if #list == 0 and close then local t = d * 1.3 * YPU / RUN_SPEED add(HERE, close.id, t, "walk", "", 0, t) end
		local t = runT(HERE, to)
		local there
		for _, h in ipairs(list) do if h[1].id == to then there = true end end
		if t < INF and not there then add(HERE, to, t, "walk", "", 0, t) end
	end
	-- a destination whose flight point isn't learned: fly to one of the two nearest that are, and run the rest
	if ex and ex[to] and N[to].fp then
		local list = {}
		for _, h in ipairs(hubs) do if h.id ~= to and not ex[h.id] and LAND[h.id] == LAND[to] then list[#list + 1] = h end end
		for _, h in ipairs((near2(to, list))) do add(h[1].id, to, h[2], "walk", "", 0, h[2]) end
	end
	local nh, mg = nighthaven(), findNode("Moonglade")
	if nh and mg then walk(nh, mg, 20) end
	if C.fac == "H" and C.gnome then
		local bb = findNode("Booty Bay")
		if bb then
			add(bb, GNOMER, 20, "tele", TRANSPONDER, 0, 20)
			add(GNOMER, bb, 20, "tele", TRANSPONDER, 0, 20)
		end
	end
	if opt.tele then
		local function T(id, label)
			if not C.tele[label] or not id or not vis(id) or id == from then return end
			local wait = opt.used and opt.used[label]
			if not wait then add(from, id, 10, "tele", label, 0, 10)
			elseif wait ~= true and wait <= WAIT_MAX then add(from, id, wait + 10 + WAIT_WORTH, "tele", label, 0, wait + 10, nil, nil, wait) end
		end
		T(C.tele.Hearthstone, "Hearthstone")
		if C.fac == "A" then
			T(2, "Teleport: Stormwind") T(6, "Teleport: Ironforge") T(DARNASSUS, "Teleport: Darnassus")
		else
			T(23, "Teleport: Orgrimmar") T(11, "Teleport: Undercity") T(22, "Teleport: Thunder Bluff")
		end
		T(DALARAN, "Teleport: Dalaran")
		T(nh, "Teleport: Moonglade")
		T(findNode("Gadgetzan"), "Ultrasafe Transporter: Gadgetzan")
		T(findNode("Everlook"), "Dimensional Ripper - Everlook")
	end
	return g
end

-- leaving flight points out can cut places off: each is then joined on foot to the nearest place still in reach
local function runIn(g, ex)
	local seen, q = { [from] = true }, { from }
	while #q > 0 do
		local u = table.remove(q)
		for _, e in ipairs(g[u] or NONE) do if not seen[e.b] then seen[e.b] = true q[#q + 1] = e.b end end
	end
	local hubs = {}
	for _, o in ipairs(order) do if not o.inst and fly(o.id) and not ex[o.id] and seen[o.id] then hubs[#hubs + 1] = o end end
	for _, o in ipairs(order) do
		if not seen[o.id] and not (o.inst and o.id ~= to) and vis(o.id) then
			local list = {}
			for _, h in ipairs(hubs) do if LAND[h.id] == LAND[o.id] then list[#list + 1] = h end end
			local h = near2(o.id, list, 1)[1]
			if h then
				local a = h[1].id
				g[a] = g[a] or {}
				table.insert(g[a], { b = o.id, c = h[2], kind = "walk", label = "", cost = 0, t = h[2] })
			end
		end
	end
end

-- a state is a place and whether you got there by flight: booking straight on from one costs REBOOK on top
local function search(g)
	local d, prev, done, keys = {}, {}, {}, {}
	local function key(id, fl) return id * 2 + (fl and 1 or 0) end
	local k0, last = key(from), nil
	d[k0], keys[1] = 0, k0
	while true do
		local u
		for _, k in ipairs(keys) do if not done[k] and (not u or d[k] < d[u]) then u = k end end
		if not u then return end
		local n = floor(u / 2)
		local flown = u % 2 == 1
		if n == to then last = u break end
		done[u] = true
		for _, e in ipairs(g[n] or NONE) do
			local v = key(e.b, e.kind == "fly")
			local nd = d[u] + e.c + (flown and e.kind == "fly" and REBOOK or 0)
			if not d[v] then keys[#keys + 1] = v end
			if not d[v] or nd < d[v] then d[v], prev[v] = nd, { u, e } end
		end
	end
	local legs, c = {}, last
	while c ~= k0 do
		local u, e = prev[c][1], prev[c][2]
		table.insert(legs, 1, { a = floor(u / 2), b = e.b, kind = e.kind, label = e.label, cost = e.cost, t = e.t, via = e.via or {}, route = e.route, wait = e.wait })
		c = u
	end
	local r = { nodes = { from }, legs = legs, w = d[last], total = 0, fare = 0 }
	for _, l in ipairs(legs) do
		r.nodes[#r.nodes + 1] = l.b
		r.total, r.fare = r.total + l.t, r.fare + l.cost
	end
	return r
end

local function route(opt)
	local g = graph(opt)
	local r = search(g)
	local ex = noFrom(opt.ex or NONE)
	if not r and ex then runIn(g, ex) r = search(g) end
	return r
end

local function sig(r)
	local s = {}
	for _, l in ipairs(r.legs) do
		s[#s + 1] = l.kind .. l.a .. ">" .. table.concat(l.via, ">") .. ">" .. l.b
	end
	return table.concat(s, "|")
end
R.Signature = sig

--------------------------------------------------------------------------------
-- Trips
--------------------------------------------------------------------------------

local function copy(set, extra)
	local s = {}
	for k in pairs(set) do s[k] = true end
	if extra then s[extra] = true end
	return s
end
local function empty(set) return next(set) == nil end

-- a trip with stops: the quickest whole trip through them in order, each teleport used at most once, on the leg
-- where it saves the most
local function solveChain(all)
	local pts = {}
	for _, p in ipairs(all) do if p ~= pts[#pts] then pts[#pts + 1] = p end end
	if #pts < 2 then return {} end
	local f0, t0, n, memo = from, to, #pts - 1, {}
	-- (a cooldown runs on during the trip: `at` seconds into it, there's that much less to wait)
	local off = {}
	for l, s in pairs(C.cool) do if s == true then off[l] = true end end
	local function leg(i, out, at)
		local used = copy(out)
		for l, s in pairs(C.cool) do
			if s ~= true and not used[l] and s > at then used[l] = s - at > WAIT_MAX or s - at end
		end
		local ks = {}
		for l, s in pairs(used) do ks[#ks + 1] = l .. (s == true and "" or s) end
		table.sort(ks)
		local k = i .. "|" .. table.concat(ks, "|")
		if memo[k] == nil then
			from, to = pts[i], pts[i + 1]
			local r = route({ tele = true, ride = true, used = used, ex = C.avoid })
			if r then
				for _, l in ipairs(r.legs) do if not r.once and l.kind == "tele" and l.label ~= TRANSPONDER then r.once = l.label end end
			end
			memo[k] = r or false
		end
		return memo[k]
	end
	local least = { [n + 1] = 0 }
	for i = n, 1, -1 do
		local r = leg(i, off, INF)
		least[i] = least[i + 1] + (r and r.w or INF)
	end
	local best, bestW = nil, INF
	local function go(i, used, w, rs, at)
		if i > n then
			if w < bestW then best, bestW = rs, w end
			return
		end
		local skip = used
		while true do
			local r = leg(i, skip, at)
			if not r or w + r.w + least[i + 1] >= bestW then return end
			local nrs = {}
			for j = 1, i - 1 do nrs[j] = rs[j] end
			nrs[i] = r
			go(i + 1, r.once and copy(used, r.once) or used, w + r.w, nrs, at + r.total)
			if not r.once then return end
			skip = copy(skip, r.once)
		end
	end
	go(1, off, 0, {}, 0)
	from, to = f0, t0
	if not best then return {} end
	local r = { nodes = { pts[1] }, legs = {}, total = 0, fare = 0, w = bestW, stops = {} }
	for i, part in ipairs(best) do
		if i < n then
			if #part.legs > 0 then part.legs[#part.legs].stopEnd = true end
			r.stops[i] = pts[i + 1]
		end
		for _, l in ipairs(part.legs) do
			r.legs[#r.legs + 1], r.nodes[#r.nodes + 1] = l, l.b
			l.soon = l.kind == "tele" and not l.wait and C.cool[l.label] and true or nil
			r.total, r.fare = r.total + l.t, r.fare + l.cost
		end
	end
	return { r }
end

-- up to three ways from a to b (through the stops, when there are any), the fastest first. Empty: there's none.
-- r.now: the quickest without waiting for a cooldown, when the fastest does;
-- r.cheap: copper saved on the fastest; r.cheapest: the fastest is the cheapest too; r.without: the flight point it avoids
function R.Solve(a, b, stops)
	from, to = a, b
	if not a or not b then return {} end
	if stops and #stops > 0 then
		local all = { a }
		for _, s in ipairs(stops) do all[#all + 1] = s end
		all[#all + 1] = b
		return solveChain(all)
	end
	if a == b then return {} end
	local routes, cands = {}, {}
	local AV = not empty(C.avoid) and C.avoid or nil
	local function try(tele, ride, ban)
		local r = route({ tele = tele, ride = ride, ban = ban, ex = AV, used = C.cool })
		if r then cands[#cands + 1] = r end
	end
	try(true, true) try(false, true) try(true, false) try(false, false)
	if cands[1] then
		local legs = cands[1].legs
		for i = 1, min(3, #legs) do try(true, true, legs[i].a .. ">" .. legs[i].b) end
	end
	sorted(cands, function(p, q)
		if abs(wt(p) - wt(q)) <= 1 then return p.fare < q.fare end
		return wt(p) < wt(q)
	end)
	local cheaps = {}
	if cands[1] then
		for _, k in ipairs(CHEAP_W) do
			local c, dup = route({ tele = true, ride = true, ex = AV, used = C.cool, cheap = k }), false
			if c then
				for _, p in ipairs(cheaps) do if sig(p) == sig(c) then dup = true end end
				if not dup then cheaps[#cheaps + 1] = c end
			end
		end
	end
	-- a cheaper route about as quick as the fastest takes its place
	local best = cands[1]
	if best then
		local ties = {}
		for _, list in ipairs({ cands, cheaps }) do
			for _, c in ipairs(list) do
				if c.fare <= best.fare - CHEAP_MIN and c.total <= best.total + NEAR and wt(c) <= wt(best) + NEAR then ties[#ties + 1] = c end
			end
		end
		sorted(ties, function(p, q) if p.fare ~= q.fare then return p.fare < q.fare end return wt(p) < wt(q) end)
		best = ties[1] or best
		routes[1] = best
	end
	local function listed(r)
		for i, p in ipairs(routes) do if sig(p) == sig(r) then return i end end
	end
	if best then
		-- the quickest without the wait, for who'd rather get going
		if waits(best) then
			local out = {}
			for l in pairs(C.cool) do out[l] = true end
			local r = route({ tele = true, ride = true, ex = AV, used = out })
			if r and not listed(r) then r.now = true routes[2] = r end
		end
		-- the best way around each flight point the fastest one needs, unless the game has shown it's learned
		local need, has = {}, {}
		for _, l in ipairs(best.legs) do
			if l.kind == "fly" then
				for i = 1, #l.via + 1 do
					local id = l.via[i] or l.b
					if id ~= from and id ~= to and N[id].fp and not CAPITAL[id] and not has[id] and not C.learned[id] then
						has[id] = true
						need[#need + 1] = id
					end
				end
			end
		end
		for _, id in ipairs(need) do
			if #routes >= 3 then break end
			local r = search(graph({ tele = true, ride = true, ex = copy(C.avoid, id), used = C.cool }))
			if r and not listed(r) then r.without = id routes[#routes + 1] = r end
		end
		-- the cheaper way that saves the most, second in the list
		local worth = {}
		for _, c in ipairs(cheaps) do if WorthIt(c, best) then worth[#worth + 1] = c end end
		sorted(worth, function(p, q) if p.fare ~= q.fare then return p.fare < q.fare end return p.total < q.total end)
		local c = worth[1]
		if c then
			local k = listed(c)
			local r = c
			if k == 1 then r = nil elseif k then r = table.remove(routes, k) end
			if r then
				r.cheap = best.fare - r.fare
				table.insert(routes, 2, r)
				routes[4] = nil
			end
		end
	end
	-- the flight the game books if you just pick the destination, if there's room
	if fly(from) and fly(to) and #routes < 3 then
		for _, f in ipairs(flights(noFrom(C.avoid))) do
			if f.a == from and f.b == to then
				local r = { nodes = { from }, legs = { { a = from, b = to, kind = "fly", label = "", cost = f.cost, t = f.t + 8, via = f.via } }, total = f.t + 8, fare = f.cost }
				for _, v in ipairs(f.via) do r.nodes[#r.nodes + 1] = v end
				r.nodes[#r.nodes + 1] = to
				if not listed(r) then routes[#routes + 1] = r end
				break
			end
		end
	end
	if best and #routes > 1 then
		local yes = true
		for i = 2, #routes do if routes[i].fare < best.fare + (best.fare > 0 and CHEAP_MIN or 1) then yes = false end end
		for _, c in ipairs(cheaps) do if c.fare < best.fare then yes = false end end
		best.cheapest = yes or nil
	end
	return routes
end

--------------------------------------------------------------------------------
-- Where the player stands
--------------------------------------------------------------------------------

-- whether a place is within `reach` map units of a spot
function R.Near(o, x, y, reach) return hypot(o.x - x, o.y - y) <= reach end

-- a spot on the map as the start: the place itself when it's one (within `close` map units), else R.HERE.
-- Returns the node id to start from
function R.SetHere(x, y, close)
	local best, bd
	for _, o in ipairs(order) do
		if o.f[C.fac] and not o.inst and (not o.druid or C.druid) then
			local d = hypot(o.x - x, o.y - y)
			if not bd or d < bd then best, bd = o, d end
		end
	end
	if best and bd <= (close or 5) then return best.id end
	local h = N[HERE]
	if not h or h.x ~= x or h.y ~= y then
		N[HERE] = { id = HERE, name = "", zone = "", f = { A = true, H = true }, x = x, y = y, inst = true, kind = "here" }
		nearCache[HERE] = nil
		local mine = "^" .. HERE .. ">"
		for k in pairs(runs) do if k:find(mine) or k:find(">" .. HERE .. "$") then runs[k] = nil end end
	end
	return HERE, best and best.id
end

--------------------------------------------------------------------------------
-- The line a leg draws, as lists of points on the website's map
--------------------------------------------------------------------------------

local LOOP = "Menethil - Southshore - Auberdine"
function R.LegPoints(l)
	local a, b = N[l.a], N[l.b]
	local pts = {}
	if l.kind == "fly" then
		local p = l.a
		for i = 1, #l.via + 1 do
			local q = l.via[i] or l.b
			local e = EDGE[p .. ">" .. q]
			for k = 1, #e[5] - 1, 2 do pts[#pts + 1] = { e[5][k], e[5][k + 1] } end
			p = q
		end
	elseif l.kind == "walk" and l.label ~= "portal" and Run(l.a, l.b).len < INF then
		return Run(l.a, l.b).pts
	elseif l.kind == "ride" and D.sails[l.route] then
		local all = {}
		for _, piece in ipairs(D.sails[l.route]) do for _, q in ipairs(piece) do all[#all + 1] = q end end
		local function at(o)
			local bi, bd = 1, INF
			for i, q in ipairs(all) do local d = hypot(q[1] - o.x, q[2] - o.y) if d < bd then bi, bd = i, d end end
			return bi
		end
		local ia, ib = at(a), at(b)
		pts[1] = { a.x, a.y }
		if ia <= ib then for i = ia, ib do pts[#pts + 1] = all[i] end
		elseif l.route == LOOP then
			for i = ia, #all do pts[#pts + 1] = all[i] end
			for i = 1, ib do pts[#pts + 1] = all[i] end
		else for i = ia, ib, -1 do pts[#pts + 1] = all[i] end end
		pts[#pts + 1] = { b.x, b.y }
	else
		pts = { { a.x, a.y }, { b.x, b.y } }
	end
	return pts
end

-- a point of the website's map in the game's world: continent (0, 1), yards north, yards west. Nil on Zephras Isle,
-- which has no place on the game's world map
function R.World(x, y)
	local i = D.isle
	if x >= i[1] and x <= i[1] + i[3] and y >= i[2] and y <= i[2] + i[4] then return end
	local c = x < 1700 and 1 or 0
	local k = D.yards[c]
	return c, k[1] - y * k[2], k[3] - x * k[4]
end

-- and back, for the two continents
function R.FromWorld(continent, north, west)
	local k = D.yards[continent]
	if not k then return end
	return (k[3] - west) / k[4], (k[1] - north) / k[2]
end
