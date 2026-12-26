--------------------------------------------------------------------------------
-- The flight masters on the map, with the planner open or closed: click one to start or end a trip there, or to see its direct
-- flights. While a box in the panel is being filled in, a click puts the place in that box.
--------------------------------------------------------------------------------

local _, ns = ...
local R = ns.Router
local C = R.C
local P = {}
ns.Places = P

local SIZE, WIDTH = 22, 240               -- (as big as OpenMap's own flight icons, which these cover)
local root, card
local pins, shown = {}, {}               -- the icons made so far, by place, and the places to show
local wanted                             -- the box being filled in, or nil
local quiet                              -- the planner is closed: only as far in as OpenMap shows its own flight icons
local NEAR = 2.5

local ATLAS = { dungeon = "Dungeon", raid = "Raid" }
local CIRCLE = "Interface\\CharacterFrame\\TempPortraitAlphaMask"
local function look(p, o)
	local kind = o.inst and (o.raid and "raid" or "dungeon")
	if kind and C_Texture and C_Texture.GetAtlasInfo and C_Texture.GetAtlasInfo(ATLAS[kind]) then
		p.icon:SetAtlas(ATLAS[kind])
	elseif o.fp then
		p.icon:SetTexture("Interface\\TaxiFrame\\UI-Taxi-Icon-Green")
	else
		p.icon:SetTexture(CIRCLE)
		p.icon:SetVertexColor(0.6, 0.35, 0.9)
		p.icon:ClearAllPoints()
		p.icon:SetPoint("TOPLEFT", 4, -4)
		p.icon:SetPoint("BOTTOMRIGHT", -4, 4)
	end
end

local function kindOf(o)
	if o.inst then return (o.raid and "Raid" or "Dungeon") .. (o.lv ~= "" and ", level " .. o.lv or "") end
	return o.druid and "Druid flight point" or "Flight point"
end
local function where(o)
	local kind = kindOf(o)
	if o.zone == "" or o.zone == o.name then return kind end
	return o.zone .. ", " .. kind:sub(1, 1):lower() .. kind:sub(2)
end

local function Pin(o)
	local p = pins[o.id]
	if p then return p end
	p = CreateFrame("Button", nil, root)
	p:SetSize(SIZE, SIZE)
	-- (and their dark edge: a click near the rim would pick OpenMap's icon under this one)
	p:SetHitRectInsets(-4, -4, -4, -4)
	p.back = p:CreateTexture(nil, "BACKGROUND")
	p.back:SetTexture(CIRCLE)
	p.back:SetVertexColor(0.05, 0.04, 0.03, 0.8)
	p.back:SetAllPoints()
	p.icon = p:CreateTexture(nil, "ARTWORK")
	p.icon:SetAllPoints()
	look(p, o)
	p.hi = p:CreateTexture(nil, "HIGHLIGHT")
	p.hi:SetTexture(CIRCLE)
	p.hi:SetVertexColor(1, 0.9, 0.5, 0.45)
	p.hi:SetAllPoints()
	p:SetScript("OnClick", function()
		GameTooltip:Hide()
		if wanted then wanted:Pick(o) else P.Open(o) end
	end)
	p:SetScript("OnEnter", function()
		GameTooltip:SetOwner(p, "ANCHOR_RIGHT")
		GameTooltip:AddLine(o.name, 1, 0.82, 0)
		GameTooltip:AddLine(where(o), 1, 1, 1)
		if C.avoid[o.id] then GameTooltip:AddLine("Not learned", 1, 0.38, 0.31) end
		GameTooltip:AddLine(wanted and "Click to choose it" or "Click to start or end a trip here", 0.72, 0.69, 0.63)
		GameTooltip:Show()
	end)
	p:SetScript("OnLeave", function() GameTooltip:Hide() end)
	pins[o.id] = p
	return p
end

-- put the icons where the map shows their places now. at(continent, north, west) -> the point on the canvas, 0..1
function P.Place(canvas, scale, level, at, zoom)
	if not root then return end
	local far = quiet and zoom and zoom < NEAR
	root:SetShown(not far)
	if far then
		if card then card:Hide() end
		return
	end
	if level then root:SetFrameLevel(level) end
	local w, h = canvas:GetWidth(), canvas:GetHeight()
	for id, p in pairs(pins) do if not shown[id] then p:Hide() end end
	for id, o in pairs(shown) do
		local c, north, west = R.World(o.x, o.y)
		local x, y
		if c then x, y = at({ c, north, west }) end
		local p = pins[id]
		if x then
			p = Pin(o)
			p:SetScale(1 / scale)
			p:ClearAllPoints()
			p:SetPoint("CENTER", canvas, "TOPLEFT", x * w * scale, -y * h * scale)
			p.icon:SetDesaturated(C.avoid[id] and true or false)
			p.icon:SetAlpha(C.avoid[id] and 0.75 or 1)
		end
		if p then p:SetShown(x ~= nil) end
	end
end

-- which places to show: flight points, and dungeons and raids while a box that takes them is being filled in (box).
-- Towns and docks without a flight master aren't on the map, only in the search
function P.Update(open, box, closed)
	wanted, quiet = open and box or nil, closed
	shown = {}
	if open and (wanted or ns.db.places ~= false) then
		for _, o in ipairs(R.order) do
			local ok
			if wanted then ok = wanted.only(o) else ok = not o.inst and (not o.druid or C.druid) end
			if ok and (o.fp or o.inst) and o.f[C.fac] then shown[o.id] = o end
		end
	end
	if card and (not open or wanted) then card:Hide() end
	ns.MapLayer.Place(true)
	if card and card:IsShown() then P.Open(card.o) end
end

function P.Any() return next(shown) ~= nil end

--------------------------------------------------------------------------------
-- The card of a clicked place
--------------------------------------------------------------------------------

local function Card()
	card = CreateFrame("Frame", "FlightMasterForeverPlace", UIParent, "BackdropTemplate")
	card:SetFrameStrata("DIALOG")
	card:SetClampedToScreen(true)
	card:EnableMouse(true)
	card:SetSize(WIDTH, 100)
	ns.Backdrop(card, 0.1, 0.09, 0.07, 0.98)
	card.name = ns.Text(card, "GameFontNormal")
	card.name:SetPoint("TOPLEFT", 10, -9)
	card.name:SetWidth(WIDTH - 40)
	card.where = ns.Text(card, "GameFontHighlightSmall")
	card.where:SetPoint("TOPLEFT", card.name, "BOTTOMLEFT", 0, -3)
	card.where:SetWidth(WIDTH - 20)
	local x = CreateFrame("Button", nil, card, "UIPanelCloseButton")
	x:SetSize(22, 22)
	x:SetPoint("TOPRIGHT", -1, -1)
	x:SetScript("OnClick", function() card:Hide() end)
	local function button(text, left, click)
		local b = CreateFrame("Button", nil, card, "UIPanelButtonTemplate")
		b:SetSize(WIDTH / 2 - 13, 24)
		b.left = left
		b:SetText(text)
		b:SetScript("OnClick", function() card:Hide() click(card.o) end)
		return b
	end
	card.from = button("Start here", 10, function(o) ns.Panel.Choose("from", o) end)
	card.to = button("Go here", WIDTH / 2 + 3, function(o) ns.Panel.Choose("to", o) end)
	card.learned = ns.Link(card, WIDTH - 20, function()
		ns.SetLearned(card.o.id, C.avoid[card.o.id] and true or false)
	end)
	card.head = ns.Text(card, "GameFontNormalSmall")
	card.rides = ns.Text(card, "GameFontHighlightSmall")
	card.rides:SetWidth(WIDTH - 20)
	card.rides:SetTextColor(0.72, 0.69, 0.63)
	card.rows = {}
end

local function Row(i)
	local r = card.rows[i]
	if r then return r end
	r = {}
	r.name = ns.Text(card, "GameFontHighlightSmall")
	r.name:SetWidth(WIDTH - 130)
	r.name:SetWordWrap(false)
	r.time = ns.Text(card, "GameFontHighlightSmall", "RIGHT")
	r.fare = ns.Text(card, "GameFontHighlightSmall", "RIGHT")
	card.rows[i] = r
	return r
end

function P.Open(o)
	if not card then Card() end
	card.o = o
	card:ClearAllPoints()
	card:SetPoint("TOPLEFT", pins[o.id], "BOTTOMRIGHT", 4, -4)
	card:Show()
	card.name:SetText(o.name)
	card.where:SetText(where(o))
	local y = -9 - card.name:GetStringHeight() - 3 - card.where:GetStringHeight() - 9
	for _, b in ipairs({ card.from, card.to }) do b:SetPoint("TOPLEFT", b.left, y) end
	y = y - 32
	card.learned:SetShown(o.fp and true or false)
	if o.fp then
		card.learned.text:SetText(C.avoid[o.id] and "Not learned. I have this one" or "I haven't learned this one")
		card.learned:SetPoint("TOPLEFT", 10, y)
		y = y - 20
	end
	local list = R.Direct(o.id)
	card.head:SetShown(#list > 0)
	if #list > 0 then
		card.head:SetPoint("TOPLEFT", 10, y - 2)
		card.head:SetText(#list == 1 and "1 direct flight" or #list .. " direct flights")
		y = y - 18
	end
	for i, e in ipairs(list) do
		local r = Row(i)
		r.name:SetPoint("TOPLEFT", 10, y)
		r.time:SetPoint("TOPRIGHT", -74, y)
		r.fare:SetPoint("TOPRIGHT", -10, y)
		r.name:SetText(ns.PlaceName(e.b))
		r.time:SetText(ns.Time(e.t))
		r.fare:SetText(ns.Money(e.cost))
		local a = C.avoid[e.b] and 0.5 or 1
		for _, k in ipairs({ "name", "time", "fare" }) do r[k]:Show() r[k]:SetAlpha(a) end
		y = y - 15
	end
	for i = #list + 1, #card.rows do for _, t in pairs(card.rows[i]) do t:Hide() end end
	local rides = R.Rides(o.id)
	card.rides:SetShown(rides ~= "")
	if rides ~= "" then
		card.rides:SetPoint("TOPLEFT", 10, y - 3)
		card.rides:SetText("Also " .. rides .. " from here")
		y = y - 5 - card.rides:GetStringHeight()
	end
	card:SetHeight(-y + 9)
end
function P.Close() if card then card:Hide() end end

function P.Attach(canvas)
	root = CreateFrame("Frame", nil, canvas)
	root:SetAllPoints(canvas)
end
