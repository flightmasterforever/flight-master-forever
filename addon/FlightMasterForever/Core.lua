--------------------------------------------------------------------------------
-- Shared bits: events, settings, colors, text, and reading the game's values safely.
--
-- The addon only ever shows things. It never books a flight, casts a spell, uses an item, moves the character or
-- sends a message: the player does all of that.
--------------------------------------------------------------------------------

local NAME, ns = ...

--------------------------------------------------------------------------------
-- Events
--------------------------------------------------------------------------------

local handlers, frame = {}, CreateFrame("Frame")
function ns.On(event, fn)
	if not handlers[event] then
		handlers[event] = {}
		-- (an event this client doesn't have raises an error when registered: then it just never comes)
		pcall(frame.RegisterEvent, frame, event)
	end
	table.insert(handlers[event], fn)
end
frame:SetScript("OnEvent", function(_, event, ...)
	for _, fn in ipairs(handlers[event]) do fn(...) end
end)

-- told when something the routes depend on changes (learned flights, the hearthstone ...)
local listeners = {}
function ns.OnChange(fn) listeners[#listeners + 1] = fn end
function ns.Changed() for _, fn in ipairs(listeners) do fn() end end

--------------------------------------------------------------------------------
-- The game's values. This client can hand addons "secret" values (a position, a cooldown) that raise an error when
-- compared or added up: those count as not known.
--------------------------------------------------------------------------------

local function plain(ok, ...)
	if not ok then return end
	if issecretvalue then
		for i = 1, select("#", ...) do if issecretvalue((select(i, ...))) then return end end
	end
	return ...
end
function ns.Read(fn, ...)
	if type(fn) ~= "function" then return end
	return plain(pcall(fn, ...))
end

-- where the player is, on the website's map: x, y. Nil inside instances, on the tram and on Zephras Isle
function ns.MyPlace()
	local north, west, _, continent = ns.Read(UnitPosition, "player")
	if type(north) ~= "number" or type(west) ~= "number" or (north == 0 and west == 0) then return end
	return ns.Router.FromWorld(continent, north, west)
end

--------------------------------------------------------------------------------
-- Text and looks
--------------------------------------------------------------------------------

-- (the website's colors: black glass, thin gold lines)
ns.GOLD, ns.GREEN, ns.GREY = "|cffd6a860", "|cff7fd68f", "|cffa8a196"
ns.Art = "Interface\\AddOns\\" .. NAME .. "\\Art\\"        -- this addon's own pictures (source/addon/art.py)

function ns.Time(seconds)
	if seconds < 30 then return "<1 min" end
	return ("%d min"):format(math.floor(seconds / 60 + 0.5))
end

local COINS = { { 10000, "Gold" }, { 100, "Silver" }, { 1, "Copper" } }
function ns.Money(copper)
	local out = {}
	for _, c in ipairs(COINS) do
		local n = math.floor(copper / c[1])
		copper = copper - n * c[1]
		if n > 0 then out[#out + 1] = ("%d|TInterface\\MoneyFrame\\UI-%sIcon:12:12:1:0|t"):format(n, c[2]) end
	end
	return #out > 0 and table.concat(out, " ") or "Free"
end

-- Boxes and thin lines are put on whole pixels of the screen. The game rounds each side of a picture by itself, so a side
-- that falls halfway between two pixels goes either way, and a line one pixel wide comes out as none or two. Where a
-- frame ends up depends on the map's place, the text in it and the player's UI scale, so each is looked at again as it moves
local placed = {}
-- ...and the game's own rounding is turned off for them: it can still push one side over by a pixel. Without it, something
-- one pixel wide always covers one pixel. (A new color or picture turns it on again)
local function Exact(t)
	if t.SetSnapToPixelGrid then
		t:SetSnapToPixelGrid(false)
		t:SetTexelSnappingBias(0)
	end
end
local function Settle(p)
	local f = p.f
	if not f:IsVisible() then return end
	local l, b, w, h = f:GetRect()
	if not l then return end
	local _, screen = ns.Read(GetPhysicalScreenSize)
	local px = 768 / (type(screen) == "number" and screen > 0 and screen or 1080) / f:GetEffectiveScale()
	if p.l == l and p.b == b and p.w == w and p.h == h and p.px == px then return end
	p.l, p.b, p.w, p.h, p.px = l, b, w, h, px
	p.Place(px, function(v) return math.floor(v / px + 0.5) * px end, l, b, l + w, b + h)
end
CreateFrame("Frame"):SetScript("OnUpdate", function() for _, p in ipairs(placed) do Settle(p) end end)
local function Placed(f, place)
	local p = { f = f, Place = place }
	placed[#placed + 1] = p
	return p
end

-- a thin gold line across a frame, y down from its top (or up from its bottom, with up)
function ns.Rule(f, inset, alpha, y, up)
	local t = f:CreateTexture(nil, "ARTWORK")
	t:SetColorTexture(0.84, 0.66, 0.38, alpha)
	local p
	p = Placed(f, function(px, snap, _, b, _, top)
		local from = up and b or top
		local at = snap(from + p.y) - from
		t:SetHeight(math.max(1, math.floor(1 / px + 0.5)) * px)
		t:SetPoint("TOPLEFT", f, up and "BOTTOMLEFT" or "TOPLEFT", inset, at)
		t:SetPoint("TOPRIGHT", f, up and "BOTTOMRIGHT" or "TOPRIGHT", -inset, at)
		Exact(t)
	end)
	function t:At(v)
		p.y, p.l = v, nil
		Settle(p)
	end
	t:At(y or 0)
	return t
end

-- a filled box with rounded corners: a quarter of a disc in each corner, and plain color between them
local ROUND = 5
local CORNERS = { TOPLEFT = { 0, 0.5, 0, 0.5 }, TOPRIGHT = { 0.5, 1, 0, 0.5 }, BOTTOMLEFT = { 0, 0.5, 0.5, 1 }, BOTTOMRIGHT = { 0.5, 1, 0.5, 1 } }
local function Shape(f, sub)
	local s = { all = {}, corner = {} }
	local function piece(file)
		local t = f:CreateTexture(nil, "BACKGROUND", nil, sub)
		t:SetTexture(file)
		s.all[#s.all + 1] = t
		return t
	end
	for at, c in pairs(CORNERS) do
		s.corner[at] = piece(ns.Art .. "Disc")
		s.corner[at]:SetTexCoord(c[1], c[2], c[3], c[4])
	end
	for _, k in ipairs({ "left", "middle", "right" }) do s[k] = piece("Interface\\Buttons\\WHITE8X8") end
	-- (every piece hangs on its neighbor, so rounding to the pixel grid leaves no gap between them)
	local c = s.corner
	s.middle:SetPoint("TOPLEFT", c.TOPLEFT, "TOPRIGHT")
	s.middle:SetPoint("BOTTOMRIGHT", c.BOTTOMRIGHT, "BOTTOMLEFT")
	s.left:SetPoint("TOPLEFT", c.TOPLEFT, "BOTTOMLEFT")
	s.left:SetPoint("BOTTOMRIGHT", c.BOTTOMLEFT, "TOPRIGHT")
	s.right:SetPoint("TOPLEFT", c.TOPRIGHT, "BOTTOMLEFT")
	s.right:SetPoint("BOTTOMRIGHT", c.BOTTOMRIGHT, "TOPRIGHT")
	-- how far in from each side of the frame its edges are
	function s:Place(left, right, top, bottom, round)
		for at, t in pairs(self.corner) do
			t:SetSize(round, round)
			t:SetPoint(at, f, at, at:find("LEFT") and left or -right, at:find("TOP") and -top or bottom)
		end
	end
	function s:Color(r, g, b, a)
		for _, t in ipairs(self.all) do
			t:SetVertexColor(r, g, b, a)
			Exact(t)
		end
	end
	return s
end
-- a box with a thin edge: its color, and the edge's (gold unless said otherwise). The edge is a box of its own under a
-- slightly smaller one, not a thin line in a picture, so the game can't lose a side of it. Faint colors are mixed with the
-- panel's black here, as the edge would show through. An edge of 0 is no edge
local DARK = 0.043
function ns.Backdrop(f, r, g, b, a, er, eg, eb, ea)
	a, ea = a or 1, ea or 0.6
	local box = f.box
	if not box then
		box = { edge = Shape(f, -8), fill = Shape(f, -7) }
		f.box = box
		box.at = Placed(f, function(px, snap, l, b, r, t)
			local left, right, top, bottom = snap(l) - l, r - snap(r), t - snap(t), snap(b) - b
			local line, round = math.max(1, math.floor(1 / px + 0.5)) * px, snap(ROUND)
			box.edge:Place(left, right, top, bottom, round)
			if not box.lined then line = 0 end
			box.fill:Place(left + line, right + line, top + line, bottom + line, round - line)
		end)
	end
	local function mix(v, k) return DARK + (v - DARK) * k end
	for _, t in ipairs(box.edge.all) do t:SetShown(ea > 0) end
	if ea > 0 then
		box.edge:Color(mix(er or 0.84, ea), mix(eg or 0.66, ea), mix(eb or 0.38, ea), 1)
		box.fill:Color(mix(r, a), mix(g, a), mix(b, a), 1)
	else box.fill:Color(r, g, b, a) end
	if box.lined ~= (ea > 0) then
		box.lined = ea > 0
		box.at.l = nil
	end
	Settle(box.at)
end
function ns.Glass(f) ns.Backdrop(f, DARK, DARK, DARK) end

function ns.Text(parent, font, justify)
	font = font or "GameFontHighlight"
	local fs = parent:CreateFontString(nil, "OVERLAY", font)
	if font:find("GameFontNormal") then fs:SetTextColor(0.84, 0.66, 0.38) end
	fs:SetJustifyH(justify or "LEFT")
	fs:SetJustifyV("TOP")
	return fs
end

-- one of this addon's pictures, in a color
function ns.Icon(parent, name, size, r, g, b, a, layer)
	local t = parent:CreateTexture(nil, layer or "ARTWORK")
	t:SetTexture(ns.Art .. name)
	t:SetSize(size, size)
	t:SetVertexColor(r or 0.66, g or 0.63, b or 0.59, a or 1)
	return t
end
-- a picture to click
function ns.IconButton(parent, name, size, click, tip)
	local b = CreateFrame("Button", nil, parent)
	b:SetSize(size + 8, size + 8)
	b.icon = ns.Icon(b, name, size)
	b.icon:SetPoint("CENTER")
	b:SetScript("OnClick", click)
	b:SetScript("OnEnter", function()
		b.icon:SetVertexColor(1, 0.9, 0.7, 1)
		if not tip then return end
		GameTooltip:SetOwner(b, "ANCHOR_RIGHT")
		GameTooltip:AddLine(tip, 1, 1, 1)
		GameTooltip:Show()
	end)
	b:SetScript("OnLeave", function() b.icon:SetVertexColor(0.66, 0.63, 0.59, 1) GameTooltip:Hide() end)
	return b
end
-- a button: filled gold for the main thing to do, else only an edge
function ns.Button(parent, text, w, h, main, click)
	local b = CreateFrame("Button", nil, parent)
	b:SetSize(w, h)
	b.text = ns.Text(b, main and "GameFontHighlight" or "GameFontNormal", "CENTER")
	b.text:SetPoint("CENTER")
	b.text:SetText(text)
	if main then
		b.text:SetTextColor(0.1, 0.07, 0.02)
		b.text:SetShadowOffset(0, 0)
	end
	local function look(over)
		if main then
			if over then ns.Backdrop(b, 0.95, 0.78, 0.48, 1, 0.95, 0.78, 0.48, 1) else ns.Backdrop(b, 0.84, 0.66, 0.38, 1, 0.84, 0.66, 0.38, 1) end
		else ns.Backdrop(b, 0.84, 0.66, 0.38, over and 0.14 or 0.03, 0.84, 0.66, 0.38, over and 0.8 or 0.35) end
	end
	look()
	b:SetScript("OnClick", click)
	b:SetScript("OnEnter", function() look(true) end)
	b:SetScript("OnLeave", function() look() end)
	function b:On(v) self:SetEnabled(v) self:SetAlpha(v and 1 or 0.4) end
	return b
end
-- a word on a colored pill
local CIRCLE = "Interface\\CharacterFrame\\TempPortraitAlphaMask"
function ns.Pill(parent, h)
	local p = CreateFrame("Frame", nil, parent)
	p:SetHeight(h)
	p.text = ns.Text(p, "GameFontHighlightSmall", "CENTER")
	p.text:SetPoint("CENTER")
	p.text:SetShadowOffset(0, 0)
	local l, m, r = p:CreateTexture(nil, "ARTWORK"), p:CreateTexture(nil, "ARTWORK"), p:CreateTexture(nil, "ARTWORK")
	l:SetTexture(CIRCLE)
	l:SetTexCoord(0, 0.5, 0, 1)
	l:SetSize(h / 2, h)
	l:SetPoint("LEFT")
	r:SetTexture(CIRCLE)
	r:SetTexCoord(0.5, 1, 0, 1)
	r:SetSize(h / 2, h)
	r:SetPoint("RIGHT")
	m:SetTexture("Interface\\Buttons\\WHITE8X8")
	m:SetPoint("TOPLEFT", h / 2, 0)
	m:SetPoint("BOTTOMRIGHT", -h / 2, 0)
	function p:Look(text, br, bg, bb, tr, tg, tb)
		self.text:SetText(text)
		self.text:SetTextColor(tr, tg, tb)
		self:SetWidth(self.text:GetStringWidth() + h)
		for _, t in ipairs({ l, m, r }) do t:SetVertexColor(br, bg, bb, 1) end
	end
	return p
end
-- a way of travel: its picture in white on its color, as on the website
local WAY = { fly = { "Fly", 0.78, 0.57, 0.16 }, Boat = { "Boat", 0.18, 0.5, 0.83 }, Zeppelin = { "Zeppelin", 0.6, 0.39, 0.19 }, Tram = { "Tram", 0.36, 0.42, 0.48 },
	walk = { "Run", 0.9, 0.28, 0.24 }, tele = { "Teleport", 0.54, 0.36, 0.96 }, Hearthstone = { "Home", 0.23, 0.56, 0.54 } }
function ns.Chip(parent, size)
	local c = CreateFrame("Frame", nil, parent)
	c:SetSize(size, size)
	c.back = ns.Icon(c, "Chip", size, 1, 1, 1, 1, "BORDER")
	c.back:SetPoint("CENTER")
	c.icon = ns.Icon(c, "Fly", size * 0.72, 1, 1, 1)
	c.icon:SetPoint("CENTER")
	function c:Look(l)
		local w = l.kind == "tele" and (l.label == "Hearthstone" and WAY.Hearthstone or WAY.tele) or l.kind == "ride" and (WAY[l.label] or WAY.Boat)
			or l.label == "portal" and WAY.tele or WAY[l.kind] or WAY.walk
		self.icon:SetTexture(ns.Art .. w[1])
		self.back:SetVertexColor(w[2], w[3], w[4], 1)
	end
	return c
end

-- a filled circle with a number in it: the steps in the panel, in the trip list and on the map
function ns.Badge(parent, size)
	local b = CreateFrame("Frame", nil, parent)
	b:SetSize(size, size)
	b.edge = b:CreateTexture(nil, "BORDER")
	b.edge:SetTexture(CIRCLE)
	b.edge:SetAllPoints()
	b.fill = b:CreateTexture(nil, "ARTWORK")
	b.fill:SetTexture(CIRCLE)
	b.fill:SetPoint("TOPLEFT", 1.5, -1.5)
	b.fill:SetPoint("BOTTOMRIGHT", -1.5, 1.5)
	b.num = ns.Text(b, "GameFontHighlightSmall", "CENTER")
	b.num:SetJustifyV("MIDDLE")
	b.num:SetPoint("CENTER", 0, 0)
	function b:Look(text, kind)
		self.num:SetText(text)
		if kind == "last" then self.edge:SetVertexColor(0.9, 0.3, 0.24) self.fill:SetVertexColor(0.84, 0.22, 0.18)
		elseif kind == "done" then self.edge:SetVertexColor(0.25, 0.88, 0.25) self.fill:SetVertexColor(0.11, 0.42, 0.11)
		elseif kind == "start" then self.edge:SetVertexColor(1, 1, 1) self.fill:SetVertexColor(0.1, 0.07, 0.03)
		else self.edge:SetVertexColor(0.84, 0.66, 0.38) self.fill:SetVertexColor(0.1, 0.085, 0.06) end
	end
	return b
end

function ns.Print(text) DEFAULT_CHAT_FRAME:AddMessage(ns.GOLD .. "Flight Master:|r " .. text) end

-- a place's name; where the player stands has none of its own
function ns.PlaceName(id)
	local o = ns.Router.N[id]
	return o and o.name ~= "" and o.name or "your location"
end

-- a line of text to click
function ns.Link(parent, width, click)
	local b = CreateFrame("Button", nil, parent)
	b:SetSize(width, 16)
	b.text = ns.Text(b, "GameFontNormalSmall")
	b.text:SetAllPoints()
	b:SetScript("OnClick", click)
	b:SetScript("OnEnter", function() b.text:SetTextColor(1, 1, 1) end)
	b:SetScript("OnLeave", function() b.text:SetTextColor(0.84, 0.66, 0.38) end)
	return b
end

local LOOP = "Menethil - Southshore - Auberdine"      -- this boat goes around one way only
-- what a route's step i tells you to do, and a line under it. full: with every stop a flight goes through
function ns.StepText(legs, i, full)
	local l, last = legs[i], legs[i - 1]
	local name = "|cffffffff" .. ns.PlaceName(l.b) .. "|r"
	local small = ns.Time(l.t)
	if l.kind == "fly" then
		-- (landing and booking again, on purpose: it's quicker than flying straight on)
		if last and last.kind == "fly" and not last.stopEnd then small = small .. ", new flight" end
		if #l.via > 0 then
			local via, n = {}, full and #l.via or math.min(2, #l.via)
			for k = 1, n do via[k] = ns.PlaceName(l.via[k]) end
			small = small .. ", via " .. table.concat(via, ", ") .. (#l.via > n and (" +%d more"):format(#l.via - n) or "")
		end
		return "Fly to " .. name, small
	elseif l.kind == "ride" then
		return l.label .. " to " .. name, "about 5 min with the wait" .. (l.route == LOOP and ", one-way loop" or "")
	elseif l.kind == "tele" then
		small = l.wait and (i == 1 and "ready in " .. ns.Time(l.wait) or "wait " .. ns.Time(l.wait) .. " for it") .. ", then a 10 sec cast"
			or l.soon and "ready by then, 10 sec cast" or "10 sec cast"
		if l.label == "Hearthstone" then return "Hearthstone to " .. name, small end
		return l.label, l.label == ns.Router.TRANSPONDER and "to " .. ns.PlaceName(l.b) or small
	end
	return (l.label == "portal" and "Take the portal to " or "Run to ") .. name, small
end

--------------------------------------------------------------------------------
-- Settings, and starting up
--------------------------------------------------------------------------------

ns.On("ADDON_LOADED", function(name)
	if name ~= NAME then return end
	FlightMasterForeverDB = FlightMasterForeverDB or {}
	FlightMasterForeverCharDB = FlightMasterForeverCharDB or {}
	ns.db, ns.char = FlightMasterForeverDB, FlightMasterForeverCharDB
	if ns.db.open == nil then ns.db.open = true end
	ns.db.places = nil              -- (a switch up to 0.5.2)
	-- learned: flight point -> true; scanned: continent -> true once one of its flight masters has been opened
	-- mine: flight point -> true or false, what the player says about it
	ns.char.learned, ns.char.scanned, ns.char.mine = ns.char.learned or {}, ns.char.scanned or {}, ns.char.mine or {}
end)

ns.On("PLAYER_LOGIN", function()
	ns.ReadCharacter()
	ns.ReadOpenMap()
	ns.Trip.Restore()
	if EventUtil and EventUtil.ContinueOnAddOnLoaded and not WorldMapFrame then
		EventUtil.ContinueOnAddOnLoaded("Blizzard_WorldMap", ns.Panel.Attach)
	else
		ns.Panel.Attach()
	end
end)

-- a report to send with a problem: versions, and the map's state. Nothing about the character or account
local report
function ns.Debug()
	local out = {}
	local function add(what, text) out[#out + 1] = what .. ": " .. tostring(text) end
	local function version(name) return ns.Read(C_AddOns and C_AddOns.GetAddOnMetadata, name, "Version") end
	local loaded = C_AddOns and C_AddOns.IsAddOnLoaded
	add("Flight Master: Forever", version("FlightMasterForever"))
	add("Game", table.concat({ tostring((ns.Read(GetBuildInfo))), tostring((select(2, ns.Read(GetBuildInfo)))) }, " "))
	local others = {}
	for _, name in ipairs({ "OpenMap", "TomTom", "Questie", "Leatrix_Maps", "HandyNotes", "ShortestPathForever", "Mapster" }) do
		if ns.Read(loaded, name) then others[#others + 1] = name .. " " .. tostring(version(name)) end
	end
	add("Map addons", #others > 0 and table.concat(others, ", ") or "none")
	local map = WorldMapFrame
	if map and map:IsShown() then
		local OM = ns.MapLayer.OpenMap()
		local zoom = OM and select(3, OM.GetView())
		add("Map", ("%s, map %s, zoom %s%s"):format(OM and "OpenMap's" or "the game's", tostring(map:GetMapID()),
			zoom and ("%.1f"):format(zoom) or "none", InCombatLockdown() and ", in combat" or ""))
		if OM then add("OpenMap's art level", tostring(OM.ArtTopLevel())) end
	else add("Map", "closed") end
	add("Planner", ns.db.open and "open" or "closed")
	if not report then
		report = CreateFrame("Frame", "FlightMasterForeverReport", UIParent)
		report:SetFrameStrata("DIALOG")
		report:SetFrameLevel(500)
		report:SetPoint("CENTER", UIParent, "CENTER", 0, 0)
		report:SetSize(560, 250)
		report:EnableMouse(true)
		ns.Glass(report)
		local head = ns.Text(report, "GameFontNormal")
		head:SetPoint("TOPLEFT", 12, -11)
		head:SetText("Press Ctrl+C to copy this, or send a screenshot of it")
		ns.IconButton(report, "Close", 14, function() report:Hide() end):SetPoint("TOPRIGHT", -5, -5)
		local b = CreateFrame("EditBox", nil, report)
		b:SetMultiLine(true)
		b:SetAutoFocus(false)
		b:SetFontObject("GameFontHighlightSmall")
		b:SetPoint("TOPLEFT", 12, -36)
		b:SetSize(536, 200)
		b:SetScript("OnEscapePressed", function() report:Hide() end)
		report.box = b
	end
	report.box:SetText(table.concat(out, "\n"))
	report:Show()
	report.box:SetFocus()
	report.box:HighlightText()
end

SLASH_FLIGHTMASTERFOREVER1, SLASH_FLIGHTMASTERFOREVER2 = "/fmf", "/flightmaster"
SlashCmdList.FLIGHTMASTERFOREVER = function(msg)
	msg = strtrim(msg or ""):lower()
	if msg == "stop" then ns.Trip.Stop()
	elseif msg == "reset" then
		ns.db.tripAt = nil
		ns.Trip.Place()
		ns.Print("The trip list is back in its usual place.")
	elseif msg == "forget" then
		ns.char.learned, ns.char.scanned, ns.char.mine = {}, {}, {}
		ns.ReadCharacter()
		ns.Changed()
		ns.Print("Learned flights forgotten. Open a flight master's map to read them again.")
	elseif msg == "debug" then ns.Debug()
	elseif msg == "help" then
		ns.Print("/fmf opens the planner. /fmf stop ends the trip, /fmf reset moves the trip list back, /fmf forget clears the flights this character has learned, /fmf debug shows a report to send with a problem.")
	else ns.Panel.Open() end
end
function FlightMasterForever_OnAddonCompartmentClick() ns.Panel.Open() end
