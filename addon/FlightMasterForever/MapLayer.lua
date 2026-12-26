--------------------------------------------------------------------------------
-- The route on the world map: on OpenMap's stitched map through its own API for other addons (docs/api.md), or on
-- the game's map without it, where only the part on the map you're looking at shows.
--------------------------------------------------------------------------------

local _, ns = ...
local R = ns.Router
local M = {}
ns.MapLayer = M

local WIDTH, EDGE = 3.2, 5.6                    -- the line and its dark edge, in screen pixels
local PINS = 200                                -- how far over the map's art the numbers go: over its own icons
local ENDS = { Start = 30, End = 40 }           -- the ring at the start and the pin on the destination, in screen pixels
local TIP = 1.15 / 20.2                         -- the room under the pin's tip in its picture, as a part of its height
local DASH = 9                                  -- the dashes of a boat, a run or a teleport, in map units
local GOLD = { 1, 0.76, 0.16 }                  -- the line's color, as on the website: a run is red, a teleport purple
local COLOR = { walk = { 0.91, 0.25, 0.23 }, tele = { 0.73, 0.55, 1 } }
local under, over                               -- the lines, under the map's icons, and the numbers, over them
local lines, badges = {}, {}
local pieces, marks = {}, {}                    -- what's drawn: { { continent, north, west } ... } and the numbered places
local at = {}                                   -- the map and scale the drawing is placed for

local function OpenMap()
	local OM = OpenMapAPI
	if OM and OM.major == 1 and OM.version >= 2 and OM.IsStitched() then return OM end
end

-- a point of the game's world on the map's canvas, 0..1 (past that on OpenMap's map, which shows the zones around)
local function Project(OM, map, p)
	if OM then return OM.CanvasFromWorldPos(p[1], p[2], p[3]) end
	local _, pos = ns.Read(C_Map.GetMapPosFromWorldPos, p[1], CreateVector2D(p[2], p[3]), map)
	if not pos then return end
	local x, y = pos:GetXY()
	if x >= 0 and x <= 1 and y >= 0 and y <= 1 then return x, y end
end

-- flights bend: cut each corner once, keeping the ends
local function Smooth(pts)
	if #pts < 3 then return pts end
	local out = { pts[1] }
	for i = 1, #pts - 1 do
		local a, b = pts[i], pts[i + 1]
		if i > 1 then out[#out + 1] = { a[1] * 0.75 + b[1] * 0.25, a[2] * 0.75 + b[2] * 0.25 } end
		if i < #pts - 1 then out[#out + 1] = { a[1] * 0.25 + b[1] * 0.75, a[2] * 0.25 + b[2] * 0.75 } end
	end
	out[#out + 1] = pts[#pts]
	return out
end

-- a teleport's line: one bow, as on the website
local function Arc(a, b)
	local mx, my, out = (a.x + b.x) / 2, (a.y + b.y) / 2, {}
	my = my - math.min(300, math.sqrt((a.x - b.x) ^ 2 + (a.y - b.y) ^ 2) * 0.15)
	for i = 0, 16 do
		local t = i / 16
		local p, q, r = (1 - t) ^ 2, 2 * t * (1 - t), t ^ 2
		out[#out + 1] = { p * a.x + q * mx + r * b.x, p * a.y + q * my + r * b.y }
	end
	return out
end

local function Line(i)
	local l = lines[i]
	if not l then
		l = { edge = under:CreateLine(nil, "ARTWORK", nil, 0), core = under:CreateLine(nil, "ARTWORK", nil, 1) }
		l.edge:SetColorTexture(0.12, 0.08, 0.03, 0.85)
		lines[i] = l
	end
	return l
end

-- a place on the route: a number in a circle, or the picture for one of its ends
local function Mark(i)
	local b = badges[i]
	if not b then
		b = ns.Badge(over, 20)
		b.pic = ns.Icon(b, "Start", 20, 1, 1, 1)
		badges[i] = b
	end
	return b
end
local function Dress(b, text, pic)
	b:Look(pic and "" or text)
	b.edge:SetShown(not pic)
	b.fill:SetShown(not pic)
	b.pic:SetShown(pic ~= nil)
	if not pic then return end
	local size = ENDS[pic]
	b.pic:SetTexture(ns.Art .. pic)
	b.pic:SetSize(size, size)
	b.pic:ClearAllPoints()
	-- (the pin stands on its place, the ring lies around it)
	if pic == "End" then b.pic:SetPoint("BOTTOM", b, "CENTER", 0, -size * TIP) else b.pic:SetPoint("CENTER") end
end

local function Place(force)
	local map = WorldMapFrame
	if not (under and map:IsShown()) or (#marks == 0 and not force) then return end
	local OM, id, scale = OpenMap(), map:GetMapID(), map.ScrollContainer:GetCanvasScale()
	if not id or not scale or scale <= 0 then return end
	local moved = force or at.map ~= id or at.OM ~= OM
	if not moved and at.scale == scale then return end
	at.OM, at.map, at.scale = OM, id, scale
	local canvas = map:GetCanvas()
	local w, h = canvas:GetWidth(), canvas:GetHeight()
	if moved then
		local top = OM and OM.ArtTopLevel() or canvas:GetFrameLevel() + 100
		under:SetFrameLevel(math.min(9990, top + 1))
		over:SetFrameLevel(math.min(9995, top + PINS + 10))
	end
	local n = 0
	for _, piece in ipairs(pieces) do
		local px, py
		local color = piece.color
		for _, p in ipairs(piece) do
			local x, y = Project(OM, id, p)
			if x and px then
				n = n + 1
				local l = Line(n)
				l.core:SetColorTexture(color[1], color[2], color[3], 1)
				for _, k in ipairs({ "edge", "core" }) do
					l[k]:SetThickness((k == "edge" and EDGE or WIDTH) / scale)
					if moved then
						l[k]:SetStartPoint("TOPLEFT", canvas, px * w, -py * h)
						l[k]:SetEndPoint("TOPLEFT", canvas, x * w, -y * h)
					end
					l[k]:Show()
				end
			end
			px, py = x, y
		end
	end
	for i = n + 1, #lines do lines[i].edge:Hide() lines[i].core:Hide() end
	for i, m in ipairs(marks) do
		local b = Mark(i)
		local x, y = Project(OM, id, m)
		if x then
			Dress(b, m.text, m.pic)
			b:SetScale(1 / scale)
			b:ClearAllPoints()
			-- (its own scale applies to its offsets too)
			b:SetPoint("CENTER", canvas, "TOPLEFT", x * w * scale, -y * h * scale)
		end
		b:SetShown(x ~= nil)
	end
	for i = #marks + 1, #badges do badges[i]:Hide() end
end

M.Place, M.OpenMap = Place, OpenMap

-- draw a route, from its leg `first` on (nil: nothing). Zephras Isle has no place on the world map, so the way there isn't
-- drawn: only the steps up to it, and on from it
function M.Show(route, first)
	pieces, marks = {}, {}
	for i = first or 1, route and #route.legs or 0 do
		local l = route.legs[i]
		local a, b = R.N[l.a], R.N[l.b]
		if a and b and not (R.World(a.x, a.y) and R.World(b.x, b.y)) then a = nil end
		if a and b then
			-- (the portal in Darnassus is one too)
			local kind = l.label == "portal" and "tele" or l.kind
			local color = COLOR[kind] or GOLD
			local pts, piece = R.LegPoints(l), { color = color }
			if kind == "fly" then pts = Smooth(pts) elseif kind == "tele" then pts = Arc(a, b) end
			local function point(x, y)
				local c, north, west = R.World(x, y)
				if c then piece[#piece + 1] = { c, north, west } end
			end
			if kind ~= "fly" then
				-- dashes, walked off along the way (between the two continents the way is one straight stretch)
				local on, left = true, DASH
				point(pts[1][1], pts[1][2])
				for k = 2, #pts do
					local ax, ay, bx, by = pts[k - 1][1], pts[k - 1][2], pts[k][1], pts[k][2]
					local d = math.sqrt((bx - ax) ^ 2 + (by - ay) ^ 2)
					local gone = 0
					while d - gone > left do
						gone = gone + left
						local t = gone / d
						point(ax + (bx - ax) * t, ay + (by - ay) * t)
						if on then pieces[#pieces + 1] = piece piece = { color = color } else piece = { piece[#piece], color = color } end
						on, left = not on, DASH
					end
					left = left - (d - gone)
					if on then point(bx, by) end
				end
				if not on then piece = { color = color } end
			else
				for _, p in ipairs(pts) do point(p[1], p[2]) end
			end
			if #piece > 1 then pieces[#pieces + 1] = piece end
			local c, north, west = R.World(b.x, b.y)
			marks[#marks + 1] = { c, north, west, text = i, pic = i == #route.legs and "End" or nil }
			if i == (first or 1) then
				c, north, west = R.World(a.x, a.y)
				marks[#marks + 1] = { c, north, west, text = "", pic = "Start" }
			end
		end
	end
	if #pieces == 0 and under then
		for _, l in ipairs(lines) do l.edge:Hide() l.core:Hide() end
		for _, b in ipairs(badges) do b:Hide() end
	end
	Place(true)
end

-- glide OpenMap's view to the whole route
function M.Fit()
	local OM = OpenMap()
	if not OM or #marks == 0 then return end
	local u0, u1, v0, v1 = 1, 0, 1, 0
	local id = WorldMapFrame:GetMapID()
	local function take(p)
		local x, y = OM.CanvasFromWorldPos(p[1], p[2], p[3])
		local u, v
		if x then u, v = OM.WorldFromMap(id, x, y) end
		if u then u0, u1, v0, v1 = math.min(u0, u), math.max(u1, u), math.min(v0, v), math.max(v1, v) end
	end
	for _, piece in ipairs(pieces) do for _, p in ipairs(piece) do take(p) end end
	for _, p in ipairs(marks) do take(p) end
	if u1 < u0 then return end
	local zoom = 0.8 / math.max(u1 - u0, v1 - v0, 0.05)
	OM.ShowWorld((u0 + u1) / 2, (v0 + v1) / 2, math.max(1, math.min(8, zoom)))
end

function M.Attach()
	local map = WorldMapFrame
	local canvas = map:GetCanvas()
	under, over = CreateFrame("Frame", nil, canvas), CreateFrame("Frame", nil, canvas)
	under:SetAllPoints(canvas)
	over:SetAllPoints(canvas)
	if hooksecurefunc and map.OnMapChanged then hooksecurefunc(map, "OnMapChanged", function() Place(true) end) end
	map:HookScript("OnShow", function() Place(true) end)
	local OM = OpenMapAPI
	if OM and OM.major == 1 and OM.RegisterCallback then
		OM.RegisterCallback(M, "OpenMap_ViewChanged", function() Place() end)
		OM.RegisterCallback(M, "OpenMap_StitchedChanged", function() Place(true) end)
	end
	-- the lines keep their width on screen while the map zooms
	local wait = 0
	under:SetScript("OnUpdate", function(_, elapsed)
		wait = wait - elapsed
		if wait > 0 then return end
		wait = 0.05
		Place()
	end)
end
