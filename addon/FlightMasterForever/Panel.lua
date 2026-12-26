--------------------------------------------------------------------------------
-- The planner beside the world map: from, to and stops, what the addon knows about the character, and up to three
-- routes. It stands on whichever side of the map has room, or over the map's edge when neither has (a full-screen map).
--------------------------------------------------------------------------------

local _, ns = ...
local R, D = ns.Router, ns.Data
local C, N = R.C, R.N
local Panel = {}
ns.Panel = Panel

local WIDTH, PAD = 340, 12
local INNER = WIDTH - 2 * PAD
local ROOM = 4                          -- kept free around what scrolls
local RAIL, BOXW = 22, WIDTH - 2 * PAD - 22 - 30      -- the dots beside the boxes, and the boxes' width
local HEAD, FOOT = 42, 30                -- the title above what scrolls, and the line below it
local tallest = 700                      -- how tall the panel may get beside this map
local MARKS = 5                          -- how many flight points marked as not learned are listed
local f, tab, body, list
local boxes, cards = {}, {}
local here = true                        -- start from where the player is
local from, to, stops = nil, nil, {}     -- places picked; stops[i] is false while its box is empty
local routes, picked = {}, 1
local settings = false                   -- the gear's page is open instead of the routes
local asking = false                     -- whether the picked route lists its flight points to say which are missing
local Refresh

--------------------------------------------------------------------------------
-- Finding places by name or nickname (the website's search)
--------------------------------------------------------------------------------

local function tight(s) return (s:lower():gsub("[^%w\128-\255]", "")) end
local nick = {}                          -- node id -> { nickname, as typed, ... }
for _, a in ipairs(D.alias) do
	nick[a[1]] = {}
	for _, n in ipairs(a[2]) do table.insert(nick[a[1]], n) end
end
for _, o in ipairs(R.order) do
	local own = nick[o.id] or {}
	nick[o.id] = own
	if not o.inst then for _, n in ipairs(D.townNick[o.name] or {}) do own[#own + 1] = n end end
	for _, z in ipairs(D.zoneNick) do
		for _, zone in ipairs(z[1]) do if zone == o.zone then for _, n in ipairs(z[2]) do own[#own + 1] = n end end end
	end
end

local function score(o, q)
	if q == "" then return 0 end
	local name = tight(o.name)
	local s
	for _, n in ipairs(nick[o.id]) do
		local t = tight(n)
		if t == q then return -1 elseif #q > 2 and t:sub(1, #q) == q then s = 1 end
	end
	if name:sub(1, #q) == q or name:gsub("^the", ""):sub(1, #q) == q then return 0 end
	if name:find(q, 1, true) then return 1 end
	return s or (tight(o.zone):find(q, 1, true) and 2) or nil
end

local function Find(text, only)
	local q, out, seen = tight(text), {}, {}
	for _, o in ipairs(R.order) do
		if o.f[C.fac] and (not only or only(o)) then
			local s = score(o, q)
			if s then out[#out + 1] = { o = o, s = s, k = o.inst and (o.raid and 2 or 1) or 0 } end
		end
	end
	table.sort(out, function(a, b)
		if (a.s == -1) ~= (b.s == -1) then return a.s == -1 end
		if a.k ~= b.k then return a.k < b.k end
		if a.s ~= b.s then return a.s < b.s end
		if a.o.name ~= b.o.name then return a.o.name < b.o.name end
		return a.o.id < b.o.id
	end)
	local list2 = {}
	for _, e in ipairs(out) do
		local key = e.o.name .. e.o.zone
		if not seen[key] then seen[key] = true list2[#list2 + 1] = e.o end
	end
	return list2
end
Panel.Find = Find

--------------------------------------------------------------------------------
-- The list under a box
--------------------------------------------------------------------------------

local ROWS, ROW = 12, 20
local function List()
	if list then return list end
	list = CreateFrame("Frame", nil, f)
	list:SetFrameStrata("DIALOG")
	list:SetSize(BOXW, ROWS * ROW + 8)
	ns.Glass(list)
	list:EnableMouse(true)
	list:EnableMouseWheel(true)
	list.rows, list.top = {}, 0
	for i = 1, ROWS do
		local r = CreateFrame("Button", nil, list)
		r:SetSize(BOXW - 8, ROW)
		r:SetPoint("TOPLEFT", 4, -4 - (i - 1) * ROW)
		r.hi = r:CreateTexture(nil, "HIGHLIGHT")
		r.hi:SetAllPoints()
		r.hi:SetColorTexture(0.84, 0.66, 0.38, 0.2)
		r.right = ns.Text(r, "GameFontNormalSmall", "RIGHT")
		r.right:SetPoint("TOPRIGHT", -4, -4)
		r.text = ns.Text(r, "GameFontHighlightSmall")
		r.text:SetPoint("TOPLEFT", 4, -4)
		r.text:SetPoint("RIGHT", r.right, "LEFT", -4, 0)
		r.text:SetWordWrap(false)
		r:SetScript("OnClick", function() if r.pick then list.box:Pick(r.pick) end end)
		list.rows[i] = r
	end
	function list:Fill()
		for i, r in ipairs(self.rows) do
			local o = self.items[i + self.top]
			r.pick = o
			r:SetShown(o ~= nil)
			if o then
				r.text:SetText(o.name .. (o.zone ~= "" and o.zone ~= o.name and ns.GREY .. ", " .. o.zone .. "|r" or ""))
				r.right:SetText(o.inst and o.lv or "")
			end
		end
	end
	list:SetScript("OnMouseWheel", function(self, d)
		self.top = math.max(0, math.min(#self.items - ROWS, self.top - d * 3))
		self:Fill()
	end)
	return list
end

local HEREITEM = { name = "Where I am", zone = "", here = true }
local function Box(label, set, extra, only)
	local b = CreateFrame("EditBox", nil, body)
	b:SetSize(BOXW, 30)
	b.only = only
	-- (gold while it's typed in, or where a dragged box will land)
	function b:Edge(on) ns.Backdrop(b, 0.09, 0.085, 0.075, 1, 0.84, 0.66, 0.38, on and 1 or 0.3) end
	b:Edge()
	b:SetFontObject("GameFontHighlight")
	b:SetTextInsets(58, 24, 0, 0)
	b:SetAutoFocus(false)
	b:SetMaxLetters(40)
	b.label = ns.Text(b, "GameFontNormalSmall")
	b.label:SetPoint("LEFT", 16, 0)
	b.label:SetText(label)
	b.hint = ns.Text(b, "GameFontDisable")
	b.hint:SetPoint("LEFT", 58, 0)
	b.x = ns.IconButton(b, "Close", 11, function() b:ClearFocus() set(nil) Refresh() end)
	b.x:SetPoint("RIGHT", -4, 0)
	function b:Offer(text)
		local l = List()
		l.items = Find(text, only)
		if extra and text == "" then table.insert(l.items, 1, extra) end
		l.top, l.box = 0, b
		l:SetHeight(math.max(1, math.min(ROWS, #l.items)) * ROW + 8)
		l:ClearAllPoints()
		l:SetPoint("TOPLEFT", b, "BOTTOMLEFT", 0, -2)
		l:Fill()
		l:SetShown(#l.items > 0)
	end
	function b:Pick(o)
		set(o)
		b:ClearFocus()
		Refresh(true)
	end
	b:SetScript("OnEditFocusGained", function() b:Edge(true) b.hint:Hide() b:HighlightText() b:Offer("") Panel.Places() end)
	b:SetScript("OnEditFocusLost", function()
		b:HighlightText(0, 0)
		b:Edge()
		-- (a click on the list takes the focus first: the list has to be there for the click to land)
		C_Timer.After(0.15, function()
			if list and list.box == b and not b:HasFocus() then list:Hide() end
			if not b:HasFocus() then Panel.Draw() end
			Panel.Places()
		end)
	end)
	b:SetScript("OnTextChanged", function(_, user) if user then b:Offer(b:GetText()) end end)
	b:SetScript("OnEnterPressed", function()
		local o = list and list.box == b and list:IsShown() and list.items[1]
		if o then b:Pick(o) else b:ClearFocus() end
	end)
	b:SetScript("OnEscapePressed", function() b:ClearFocus() end)
	return b
end

-- the trip's places in order: { here = true } for where the player is, false for an empty box
local function Rows()
	local list = { here and { here = true } or from or false }
	for _, s in ipairs(stops) do list[#list + 1] = s end
	list[#list + 1] = to or false
	return list
end
local function SetRows(list)
	-- (only a start can be "where I am": further on it's the place nearest to it)
	for i = 2, #list do
		if type(list[i]) == "table" then
			local x, y = ns.MyPlace()
			local near, best
			for _, o in ipairs(x and R.order or {}) do
				if o.f[C.fac] and not o.inst and Panel.Major(o) then
					local d = (o.x - x) ^ 2 + (o.y - y) ^ 2
					if not best or d < best then near, best = o.id, d end
				end
			end
			list[i] = near or false
		end
	end
	here = not list[1] or type(list[1]) == "table"          -- (without a start of its own, a trip starts where you are)
	from = not here and list[1] or nil
	to = list[#list] or nil
	stops = {}
	for i = 2, #list - 1 do stops[i - 1] = list[i] end
	Refresh(true)
end
function Panel.Swap()
	-- (nothing to swap with: the destination isn't "where I am")
	if here and not to and #stops == 0 then return end
	local list, back = Rows(), {}
	for i = #list, 1, -1 do back[#back + 1] = list[i] end
	SetRows(back)
end
function Panel.Move(i, j)
	local list = Rows()
	if i == j then return end
	table.insert(list, j, table.remove(list, i))
	SetRows(list)
end

-- drag a box to move it up or down: anywhere on it, or by the six dots at its left while it's being typed in. (By the
-- mouse's own presses, not the game's drag events: a text box takes a drag as selecting text)
local ROWH, PULL = 36, 4                 -- a row's height, and how far a press moves before it's a drag
local function RowAt()
	local _, y = GetCursorPosition()
	return math.max(1, math.min(#stops + 2, math.floor((body:GetTop() - y / body:GetEffectiveScale()) / ROWH) + 1))
end
local function Grip(b, row)
	local g = CreateFrame("Button", nil, b)
	local function wide(typing) g:SetSize(typing and 56 or BOXW - 26, 30) end
	wide(false)
	b:HookScript("OnEditFocusGained", function() wide(true) end)
	b:HookScript("OnEditFocusLost", function() wide(false) end)
	g:SetPoint("LEFT")
	local dots = {}
	for i = 0, 5 do
		local dot = g:CreateTexture(nil, "ARTWORK")
		dots[i + 1] = dot
		dot:SetAlpha(0.3)
		dot:SetSize(2, 2)
		dot:SetColorTexture(0.84, 0.66, 0.38, 1)
		dot:SetPoint("LEFT", 6 + (i % 2) * 4, (math.floor(i / 2) - 1) * 5)
	end
	local function mark(at)
		local all = { boxes.from }
		for i = 1, #stops do all[i + 1] = boxes[i] end
		all[#all + 1] = boxes.to
		for i, o in ipairs(all) do
			o:Edge(i == at)
		end
	end
	local pressed, moving                -- where the press was, and whether it has become a drag
	local function cursor()
		local _, y = GetCursorPosition()
		return y / body:GetEffectiveScale()
	end
	local function done(drop)
		if not pressed then return end
		local was = moving
		pressed, moving = nil, nil
		g:SetScript("OnUpdate", nil)
		if not was then
			if drop then b:SetFocus() end
			return
		end
		b:SetAlpha(1)
		b:SetFrameLevel(b.low)
		mark(0)
		if drop then Panel.Move(row(), RowAt()) end
		Panel.Draw()
	end
	local function follow()
		if not IsMouseButtonDown("LeftButton") then return done(true) end
		local by = cursor() - pressed
		if not moving and math.abs(by) < PULL then return end
		if not moving then
			moving = true
			GameTooltip:Hide()
			for _, o in pairs(boxes) do o:ClearFocus() end
			if list then list:Hide() end
			b.low = b:GetFrameLevel()
			b:SetFrameLevel(b.low + 20)
			b:SetAlpha(0.8)
		end
		b:SetPoint("TOPLEFT", RAIL, math.max(-(#stops + 1) * ROWH, math.min(0, -(row() - 1) * ROWH + by)))
		mark(RowAt())
	end
	g:SetScript("OnMouseDown", function(_, button)
		if button ~= "LeftButton" then return end
		pressed, moving = cursor(), nil
		g:SetScript("OnUpdate", follow)
	end)
	g:SetScript("OnMouseUp", function(_, button) if button == "LeftButton" then done(true) end end)
	g:SetScript("OnHide", function() done(false) end)
	g:SetScript("OnEnter", function()
		for _, d in ipairs(dots) do d:SetAlpha(1) end
		GameTooltip:SetOwner(g, "ANCHOR_RIGHT")
		GameTooltip:AddLine("Click to change it, drag to change the order", 1, 1, 1)
		GameTooltip:Show()
	end)
	g:SetScript("OnLeave", function() for _, d in ipairs(dots) do d:SetAlpha(0.3) end GameTooltip:Hide() end)
end

-- the last places gone to, for the empty planner
local function Remember(id)
	local r = ns.char.recent or {}
	ns.char.recent = r
	for i = #r, 1, -1 do if r[i] == id then table.remove(r, i) end end
	table.insert(r, 1, id)
	r[6] = nil
end

-- a place clicked on the map, as the start or the destination
function Panel.Choose(which, o)
	if not ns.db.open then Panel.Set(true) end
	if which == "from" then here, from = false, o.id else to = o.id Remember(to) end
	Refresh(true)
end
-- the switch for the flight masters on the map: what it does depends on whose icons they are
function Panel.Label()
	if not (body and body.set) then return end
	local off = ns.db.places == false
	body.set.places.text:SetText(ns.MapLayer.OpenMap() and "Click OpenMap's flight masters: " .. (off and "off" or "on")
		or "Flight master icons: " .. (off and "hidden" or "shown"))
end
-- the places on the map: the ones a box being filled in takes, or the ones to click
function Panel.Places()
	local box
	for _, b in pairs(boxes) do if b:HasFocus() then box = b end end
	ns.Places.Update(WorldMapFrame:IsShown(), box)
end

--------------------------------------------------------------------------------
-- The routes
--------------------------------------------------------------------------------

local function Start()
	if not here then return from end
	local x, y = ns.MyPlace()
	if x then return R.SetHere(x, y) end
end

local function Plan()
	routes, picked = {}, 1
	ns.ReadCharacter()
	local a = Start()
	if not a or not to then return end
	local via = {}
	for _, s in ipairs(stops) do if s then via[#via + 1] = s end end
	routes = R.Solve(a, to, via)
end

local function Title(r)
	if r.stops then
		local s = {}
		for i, id in ipairs(r.stops) do s[i] = ns.PlaceName(id) end
		return "Stops at " .. table.concat(s, ", ")
	end
	-- named by the places the other routes don't share
	local own, all = {}, {}
	for i = 2, #r.nodes - 1 do
		local id, common = r.nodes[i], #routes > 1
		for _, o in ipairs(routes) do
			local has
			for _, n in ipairs(o.nodes) do if n == id then has = true end end
			if not has then common = false end
		end
		all[#all + 1] = ns.PlaceName(id)
		if not common then own[#own + 1] = ns.PlaceName(id) end
	end
	if #own == 0 then own = all end
	if #own > 0 then return "via " .. own[1] .. (own[2] and ", " .. own[2] or "") .. (own[3] and "..." or "") end
	local l = r.legs[1]
	if l.kind == "fly" then return #l.via > 0 and ("One flight, %d stop%s"):format(#l.via, #l.via > 1 and "s" or "") or "Direct flight" end
	return l.kind == "walk" and "Run" or l.label
end

local function Card(i)
	local c = cards[i]
	if c then return c end
	c = CreateFrame("Button", nil, body)
	c:SetWidth(INNER)
	c.time = ns.Text(c, "GameFontNormalLarge", "RIGHT")
	c.time:SetPoint("TOPRIGHT", -10, -9)
	c.fare = ns.Text(c, "GameFontHighlightSmall", "RIGHT")
	c.fare:SetPoint("TOPRIGHT", c.time, "BOTTOMRIGHT", 0, -4)
	c.name = ns.Text(c, "GameFontHighlight")
	c.name:SetPoint("TOPLEFT", 11, -10)
	c.name:SetWidth(INNER - 95)
	c.tag = ns.Pill(c, 15)
	c.tag:SetPoint("TOPLEFT", c.name, "BOTTOMLEFT", 0, -5)
	c.why = ns.Text(c, "GameFontHighlightSmall")
	c.rule = ns.Rule(c, 10, 0.22)
	c.steps = {}
	function c:Edge(over)
		if self.on then ns.Backdrop(self, 0.12, 0.1, 0.07, 1, 0.84, 0.66, 0.38, 0.9)
		else ns.Backdrop(self, 0.84, 0.66, 0.38, over and 0.1 or 0.02, 0.84, 0.66, 0.38, over and 0.7 or 0.25) end
	end
	c:SetScript("OnEnter", function() c:Edge(true) end)
	c:SetScript("OnLeave", function() c:Edge() end)
	c:SetScript("OnClick", function()
		if picked == i then return end
		picked = i
		Panel.Draw()
		ns.MapLayer.Show(routes[picked])
	end)
	cards[i] = c
	return c
end

local STEP = 56                          -- where a step's text starts, past its number and picture
local function Step(c, i)
	local s = c.steps[i]
	if s then return s end
	s = CreateFrame("Frame", nil, c)
	s:SetWidth(INNER - 20)
	s.line = s:CreateTexture(nil, "BACKGROUND")
	s.line:SetColorTexture(0.84, 0.66, 0.38, 0.35)
	s.line:SetWidth(2)
	s.line:SetPoint("TOP", s, "TOPLEFT", 10, -22)
	s.line:SetPoint("BOTTOM", s, "BOTTOMLEFT", 10, 0)
	s.badge = ns.Badge(s, 20)
	s.badge:SetPoint("TOPLEFT", 0, -1)
	s.chip = ns.Chip(s, 22)
	s.chip:SetPoint("TOPLEFT", 27, 0)
	s.text = ns.Text(s, "GameFontHighlight")
	s.text:SetTextColor(0.72, 0.69, 0.63)
	s.text:SetPoint("TOPLEFT", STEP, 0)
	s.text:SetWidth(INNER - 22 - STEP)
	s.small = ns.Text(s, "GameFontHighlightSmall")
	s.small:SetPoint("TOPLEFT", s.text, "BOTTOMLEFT", 0, -3)
	s.small:SetWidth(INNER - 22 - STEP)
	s.small:SetTextColor(0.61, 0.58, 0.54)
	c.steps[i] = s
	return s
end

local function DrawCard(i, r, y)
	local c = Card(i)
	local on = i == picked
	-- (in place and shown first: text in a frame that isn't has no height to measure)
	c:SetPoint("TOPLEFT", 0, y)
	c:Show()
	c.on = on
	c:Edge()
	c.name:SetText(Title(r))
	c.time:SetText(ns.Time(r.total))
	c.fare:SetText(ns.Money(r.fare))
	-- what's good about it: a pill, or a line of text
	local best = i == 1 and #routes > 1
	local why = r.cheap and i > 1 and ns.GREEN .. "saves " .. ns.Money(r.cheap) .. "|r" or i > 1 and r.without and "If you don't have " .. ns.PlaceName(r.without)
		or i > 1 and r.now and "If you'd rather not wait" or ""
	local tag = best or i > 1 and r.cheap
	c.tag:SetShown(tag and true or false)
	if best then c.tag:Look(r.cheapest and "Fastest and cheapest" or "Fastest", 0.84, 0.66, 0.38, 0.1, 0.07, 0.02)
	elseif tag then c.tag:Look("Cheaper", 0.12, 0.3, 0.17, 0.56, 0.9, 0.63) end
	c.why:SetText(why)
	c.why:SetTextColor(0.61, 0.58, 0.54)
	c.why:ClearAllPoints()
	if tag then c.why:SetPoint("LEFT", c.tag, "RIGHT", 6, 0) else c.why:SetPoint("TOPLEFT", c.name, "BOTTOMLEFT", 0, -5) end
	local h = math.max(10 + c.name:GetStringHeight() + (tag and 20 or why ~= "" and 5 + c.why:GetStringHeight() or 0),
		9 + c.time:GetStringHeight() + 4 + c.fare:GetStringHeight()) + 10
	c.rule:SetShown(on)
	if on then
		c.rule:At(-h)
		h = h + 11
	end
	for k, l in ipairs(on and r.legs or {}) do
		local s = Step(c, k)
		s:SetPoint("TOPLEFT", 10, -h)
		s:Show()
		local text, small = ns.StepText(r.legs, k, true)
		s.badge:Look(k, k == #r.legs and "last" or nil)
		s.line:SetShown(k < #r.legs)
		s.chip:Look(l)
		s.text:SetText(text)
		s.small:SetText(small)
		local sh = math.max(24, s.text:GetStringHeight() + 3 + s.small:GetStringHeight()) + 9
		s:SetHeight(sh)
		h = h + sh
	end
	for k = (on and #r.legs or 0) + 1, #c.steps do c.steps[k]:Hide() end
	-- the flight points it needs that aren't known to be learned, to say which ones you're missing
	local ask, seen = {}, {}
	for _, l in ipairs(on and r.legs or {}) do
		if l.kind == "fly" then
			for n = 1, #l.via + 1 do
				local id = l.via[n] or l.b
				if id ~= r.nodes[1] and N[id].fp and not seen[id] and not C.learned[id] and not C.avoid[id] then
					seen[id] = true
					ask[#ask + 1] = id
				end
			end
		end
	end
	c.ask = c.ask or ns.Link(c, INNER - 20 - STEP, function() asking = not asking Panel.Draw() end)
	c.missing = c.missing or {}
	for n = 1, math.max(#c.missing, #ask) do
		local m = c.missing[n]
		if not m then
			m = ns.Link(c, INNER - 20 - STEP, function(self) ns.SetLearned(self.id, false) end)
			m.name = ns.Text(m, "GameFontHighlightSmall")
			m.name:SetPoint("TOPLEFT")
			m.text:SetJustifyH("RIGHT")
			m.text:SetText("Not learned?")
			c.missing[n] = m
		end
		m.id = ask[n]
		m:SetShown(asking and m.id ~= nil)
		if asking and m.id then
			m.name:SetText(ns.PlaceName(m.id))
			m:SetPoint("TOPLEFT", 10 + STEP, -h)
			h = h + 18
		end
	end
	c.ask:SetShown(#ask > 0)
	if #ask > 0 then
		c.ask:SetPoint("TOPLEFT", 10 + STEP, -h - 1)
		c.ask.text:SetText(asking and "Done" or "Haven't learned one of these?")
		h = h + 22
	end
	c:SetHeight(h)
	return y - h - 7
end

--------------------------------------------------------------------------------
-- The panel itself
--------------------------------------------------------------------------------

-- what to do for the addon to know the learned flights; nil once it does
local function Learn()
	local fl = ns.flights
	if fl.kalimdor and fl.east then return end
	if fl.kalimdor or fl.east then
		return ("Open a flight master in %s to add the flights you've learned there."):format(fl.kalimdor and "the Eastern Kingdoms" or "Kalimdor")
	end
	return "Open any flight master's map once and I'll know which flights you've learned. Until then I count them all."
end

local function Label(b, text, hint)
	if b:HasFocus() then return end
	b:SetText(text)
	b:SetCursorPosition(0)
	b.hint:SetText(hint or "")
	b.hint:SetShown(text == "")
end

-- the line of dots beside the boxes: a ring where the trip starts, smaller ones at its stops, a pin at its end
local function Rail()
	local r, n = body.rail, #stops + 2
	local function mid(i) return -(i - 1) * ROWH - 15 end
	r.ring:SetPoint("CENTER", body, "TOPLEFT", 8, mid(1))
	r.pin:SetPoint("CENTER", body, "TOPLEFT", 8, mid(n) + 1)
	for i = 1, 3 do
		r.stops[i]:SetShown(i <= #stops)
		r.stops[i]:SetPoint("CENTER", body, "TOPLEFT", 8, mid(i + 1))
	end
	for i, d in ipairs(r.dots) do
		local row, k = math.floor((i - 1) / 3) + 1, (i - 1) % 3
		d:SetShown(row < n)
		d:SetPoint("CENTER", body, "TOPLEFT", 8, mid(row) - 12 - k * 6)
	end
end

--------------------------------------------------------------------------------
-- The empty planner: places to pick with one click, and how long each takes from here
--------------------------------------------------------------------------------

local CAPITALS = { A = { "Stormwind", "Ironforge", "Darnassus" }, H = { "Orgrimmar", "Undercity", "Thunder Bluff" } }
local picks, pickKey, pickRun = {}, nil, 0

local function PlanPicks(a)
	local x, y = ns.MyPlace()
	local key = { a or 0, a == R.HERE and math.floor(x or 0) or 0, a == R.HERE and math.floor(y or 0) or 0, C.fac, ns.hearth.id or 0,
		math.ceil(math.min(ns.hearth.wait, R.WAIT_MAX + 1) / 60), ns.flights.got, #ns.flights.marked, unpack(ns.char.recent or {}) }
	key = table.concat(key, " ")
	if key == pickKey then return end
	pickKey, picks, pickRun = key, {}, pickRun + 1
	local seen = { [a or 0] = true }
	local function add(id, head, inn)
		local o = id and N[id]
		if not o or seen[id] or not o.f[C.fac] or #picks >= 7 then return end
		seen[id] = true
		picks[#picks + 1] = { o = o, head = head, inn = inn }
	end
	add(ns.hearth.id, "QUICK PICKS", true)
	for _, name in ipairs(CAPITALS[C.fac] or {}) do
		for _, o in ipairs(R.order) do if o.name == name and Panel.Major(o) and o.f[C.fac] then add(o.id, "QUICK PICKS") break end end
	end
	for _, id in ipairs(ns.char.recent or {}) do add(id, "RECENT") end
	-- (one a frame: seven routes at once would be felt)
	local run = pickRun
	local function time(i)
		local p = picks[i]
		if run ~= pickRun or not p or to then
			if to and run == pickRun then pickKey = nil end
			return
		end
		-- (the inn: that the hearthstone is ready, or how long the way home is without it)
		local cool = C.cool.Hearthstone
		if p.inn and cool then C.cool.Hearthstone = true end
		local best = R.Solve(a, p.o.id)[1]
		C.cool.Hearthstone = cool
		p.time = best and (p.inn and best.legs[1].label == "Hearthstone" and "Ready" or ns.Time(best.total)) or ""
		if p.row then p.row.time:SetText(p.time) end
		C_Timer.After(0, function() time(i + 1) end)
	end
	if a then C_Timer.After(0, function() time(1) end) end
end

local function PickRow(i)
	local r = body.picks[i]
	if r then return r end
	r = CreateFrame("Button", nil, body)
	r:SetSize(INNER, 34)
	r.hi = r:CreateTexture(nil, "HIGHLIGHT")
	r.hi:SetAllPoints()
	r.hi:SetColorTexture(0.84, 0.66, 0.38, 0.12)
	ns.Rule(r, 0, 0.18, 1, true)
	r.icon = r:CreateTexture(nil, "ARTWORK")
	r.icon:SetPoint("CENTER", r, "LEFT", 15, 0)
	r.time = ns.Text(r, "GameFontNormal", "RIGHT")
	r.time:SetPoint("RIGHT", -6, 0)
	r.name = ns.Text(r, "GameFontHighlight")
	r.name:SetPoint("TOPLEFT", 34, -5)
	r.zone = ns.Text(r, "GameFontHighlightSmall")
	r.zone:SetPoint("TOPLEFT", r.name, "BOTTOMLEFT", 0, -2)
	r.zone:SetTextColor(0.61, 0.58, 0.54)
	r:SetScript("OnClick", function() Panel.Choose("to", r.o) end)
	body.picks[i] = r
	return r
end

local CIRCLE = "Interface\\CharacterFrame\\TempPortraitAlphaMask"
local HEARTH = "Interface\\Icons\\INV_Misc_Rune_01"
local function DrawPicks(show, y)
	local head, heads = nil, 0
	for i, p in ipairs(show and picks or {}) do
		if p.head ~= head then
			head, heads = p.head, heads + 1
			local h = body.heads[heads] or ns.Text(body, "GameFontNormalSmall")
			body.heads[heads] = h
			h:SetText(head)
			h:SetPoint("TOPLEFT", 2, y - (heads > 1 and 10 or 2))
			h:Show()
			y = y - (heads > 1 and 26 or 18)
		end
		local r = PickRow(i)
		p.row, r.o = r, p.o
		r:SetPoint("TOPLEFT", 0, y)
		r:Show()
		r.name:SetText(p.o.name)
		r.time:SetText(p.time or "")
		local kind = p.inn and "Your inn" .. (ns.hearth.wait > 0 and ", hearthstone in " .. ns.Time(ns.hearth.wait) or ", by hearthstone")
			or p.o.inst and (p.o.raid and "raid" or "dungeon") .. (p.o.lv ~= "" and " " .. p.o.lv or "") or nil
		r.zone:SetText(p.inn and kind or (p.o.zone ~= p.o.name and p.o.zone or "") .. (kind and (p.o.zone ~= "" and ", " or "") .. kind or ""))
		local atlas = p.o.inst and (p.o.raid and "Raid" or "Dungeon")
		r.icon:SetTexCoord(0, 1, 0, 1)
		r.icon:SetVertexColor(1, 1, 1, 1)
		if p.inn then
			r.icon:SetTexture(HEARTH)
			r.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
			r.icon:SetSize(20, 20)
		elseif atlas and C_Texture and C_Texture.GetAtlasInfo and C_Texture.GetAtlasInfo(atlas) then
			r.icon:SetAtlas(atlas)
			r.icon:SetSize(22, 22)
		else
			r.icon:SetTexture(CIRCLE)
			if C.fac == "A" then r.icon:SetVertexColor(0.27, 0.5, 0.9, 1) else r.icon:SetVertexColor(0.8, 0.22, 0.18, 1) end
			r.icon:SetSize(10, 10)
		end
		y = y - 34
	end
	for i = (show and #picks or 0) + 1, #body.picks do body.picks[i]:Hide() end
	for i = heads + 1, #body.heads do body.heads[i]:Hide() end
	return y
end

-- the gear's page: what the addon knows and how it behaves. Gives back where it ends
local function DrawSettings(y)
	local s = body.set
	s:SetShown(settings)
	boxes.inn:SetShown(settings and body.picking and true or false)
	if not settings then return y end
	s:SetPoint("TOPLEFT", 0, y)
	Panel.Label()
	local fl, h, at = ns.flights, ns.hearth, -30
	s.known:SetText((fl.kalimdor or fl.east) and ns.GREEN .. "Learned flights:|r " .. fl.got .. " of " .. fl.all or ns.GREEN .. "Learned flights:|r not read yet")
	s.known:SetPoint("TOPLEFT", 2, at)
	at = at - s.known:GetStringHeight() - 10
	-- (class spells and engineering, found by themselves)
	local own = {}
	for label in pairs(C.tele) do
		if label ~= "Hearthstone" then own[#own + 1] = label:gsub("^Teleport: ", "") .. (C.cool[label] and " (on cooldown)" or "") end
	end
	if C.gnome then own[#own + 1] = R.TRANSPONDER end
	if C.druid then own[#own + 1] = "druid flights from Moonglade" end
	table.sort(own)
	s.tele:SetText(ns.GREEN .. "Teleports and travel items:|r " .. (#own > 0 and table.concat(own, ", ") or "none on this character"))
	s.tele:SetPoint("TOPLEFT", 2, at)
	at = at - s.tele:GetStringHeight() - 10
	s.inn:SetShown(h.inn ~= nil)
	if h.inn then
		s.inn.text:SetText("|cffffffffYour inn:|r " .. (h.id and "|cffffffff" .. ns.PlaceName(h.id) .. "|r  Change" or h.inn .. " (click to say where that is)"))
		s.inn:SetPoint("TOPLEFT", 2, at)
		at = at - 22
	end
	if body.picking then
		Label(boxes.inn, "", "Its town")
		boxes.inn.x:Hide()
		boxes.inn:SetPoint("TOPLEFT", 0, y + at)
		at = at - 38
	end
	s.places:SetPoint("TOPLEFT", 2, at)
	at = at - 26
	s.note:SetPoint("TOPLEFT", 2, at)
	at = at - s.note:GetStringHeight() - 8
	s:SetHeight(-at)
	return y + at
end

local function Foot()
	local h, fl = ns.hearth, ns.flights
	f.hearth:SetShown(h.inn ~= nil)
	f.hearth.text:SetText(h.id and ns.PlaceName(h.id) .. (h.wait > 0 and ", ready in " .. ns.Time(h.wait) or ", ready") or "Set your inn with the gear")
	f.learned:SetText((fl.kalimdor or fl.east) and fl.got .. " of " .. fl.all .. " flights" or "")
end

-- as tall as what's in it, up to the map's height
local function Fit()
	f:SetHeight(math.max(160, math.min(tallest, HEAD + body:GetHeight() + FOOT)))
	local view = body.view
	view:SetVerticalScroll(math.max(0, math.min(view:GetVerticalScroll(), HEAD + body:GetHeight() + FOOT - f:GetHeight())))
end

function Panel.Draw()
	if not f or not f:IsShown() then return end
	local a = here and ns.MyPlace()
	local at
	if a then at = N[Start()] end
	Label(boxes.from, here and "Where I am" .. (at and at.name ~= "" and " (" .. at.name .. ")" or "") or from and N[from].name or "", "Choose a start")
	Label(boxes.to, to and N[to].name or "", "Where to?")
	boxes.from.x:SetShown(not here)
	boxes.to.x:SetShown(to ~= nil)
	body.swap:SetPoint("CENTER", body, "TOPRIGHT", -11, -(#stops + 1) * ROWH / 2 - 15)
	Rail()
	local y = -36
	boxes.from:SetPoint("TOPLEFT", RAIL, 0)
	for i = 1, 3 do
		local b = boxes[i]
		b:SetShown(stops[i] ~= nil)
		if stops[i] ~= nil then
			Label(b, stops[i] and N[stops[i]].name or "", "Choose a stop")
			b:SetPoint("TOPLEFT", RAIL, y)
			y = y - 36
		end
	end
	boxes.to:SetPoint("TOPLEFT", RAIL, y)
	y = DrawSettings(y - 42)
	-- how to get the learned flights in
	local learn = not settings and Learn()
	body.learn:SetShown(learn and true or false)
	if learn then
		body.learn:SetText(learn)
		body.learn:SetPoint("TOPLEFT", 2, y)
		y = y - body.learn:GetStringHeight() - 10
	end
	-- the flight points the player said aren't learned: a click takes that back
	local marked = ns.flights.marked
	for i = 1, MARKS + 1 do
		local m = body.marks[i]
		local id = marked[i]
		m:SetShown(id ~= nil)
		if id then
			m.id = i <= MARKS and id or nil
			m.text:SetText(m.id and ns.GREY .. "Not learned:|r |cffffffff" .. ns.PlaceName(id) .. "|r  Undo" or ns.GREY .. ("and %d more|r"):format(#marked - MARKS))
			m:SetPoint("TOPLEFT", 2, y)
			y = y - 17
		end
	end
	if marked[1] then y = y - 5 end
	local start = here and at or from
	local trip = ns.Trip.Active()
	local say = settings and "" or not start and (here and "The game doesn't say where you are right now. Choose a start instead." or "Choose where you start.")
		or not to and (trip and "You're on your way to " .. ns.PlaceName(trip.to) .. ". The map shows what's left of the trip." or "")
		or to and #routes == 0 and ((from or at and at.id) == to and "You're already there." or "I can't find a route between these two.") or ""
	body.say:SetText(say)
	body.say:SetShown(say ~= "")
	if say ~= "" then
		body.say:SetPoint("TOPLEFT", 2, y - 2)
		y = y - body.say:GetStringHeight() - 14
	end
	y = DrawPicks(not settings and not to, y)
	local shown = not settings and to and say == "" and #routes or 0
	for i = 1, shown do y = DrawCard(i, routes[i], y) end
	for i = shown + 1, #cards do cards[i]:Hide() end
	local going = not settings and (to or #stops > 0) and true or false
	body.go:SetShown(going)
	body.add:SetShown(going)
	if going then
		body.go:On(shown > 0)
		body.go.text:SetText(trip and "Start this trip" or "Start trip")
		body.add:On(#stops < 3)
		body.go:SetPoint("TOPLEFT", 0, y - 3)
		body.add:SetPoint("TOPLEFT", INNER / 2 + 4, y - 3)
		y = y - 33
	end
	body:SetHeight(-y + 8)
	body.sheet:SetHeight(-y + 8 + ROOM)
	Foot()
	Fit()
end

-- plan again and draw. fit: move the map to the new route
-- the cooldowns as they're shown, to notice when that changes
local function Minutes()
	local s = {}
	for label in pairs(C.cool) do s[#s + 1] = label .. math.floor(ns.Wait(label) / 60 + 0.5) .. (ns.Wait(label) > 0 and "" or "!") end
	table.sort(s)
	return table.concat(s, " ")
end
Refresh = function(fit)
	if not f then return end
	Plan()
	f.minutes = Minutes()
	if fit then
		ns.Places.Close()
		settings = false
	end
	if not to then PlanPicks(Start()) end
	Panel.Draw()
	Panel.Places()
	if #routes > 0 then
		ns.MapLayer.Show(routes[picked])
		if fit then ns.MapLayer.Fit() end
	else
		Panel.ShowTrip()
	end
end

-- while the panel is open, a cooldown that runs down changes the times: planned again each minute, on the same card
local function Tick()
	if Minutes() == f.minutes then return end
	for _, b in pairs(boxes) do if b:HasFocus() then return end end
	if IsMouseButtonDown() then return end
	local was = routes[picked] and R.Signature(routes[picked])
	Refresh()
	for i, r in ipairs(routes) do
		if i > 1 and R.Signature(r) == was then
			picked = i
			Panel.Draw()
			ns.MapLayer.Show(r)
		end
	end
end

-- the map shows the trip under way when no other route is being looked at
function Panel.ShowTrip()
	local t = ns.Trip.Active()
	ns.MapLayer.Show(t and t.route, t and t.step)
end
-- a trip begun: the boxes are free for another one, and the map shows what's left of this one
function Panel.TripStarted()
	from, to, stops, here = nil, nil, {}, true
	Refresh()
	if f then ns.MapLayer.Fit() end
end
function Panel.TripChanged()
	if not f then return end
	if #routes == 0 or not to then Panel.ShowTrip() end
	Panel.Draw()
end

local function Side()
	local map = WorldMapFrame
	local k = map:GetEffectiveScale() / UIParent:GetEffectiveScale()
	local l, r, h = (map:GetLeft() or 0) * k, (map:GetRight() or 0) * k, map:GetHeight() * k
	local screen = UIParent:GetWidth()
	f:ClearAllPoints()
	tab:ClearAllPoints()
	if l >= WIDTH + 8 then
		f:SetPoint("TOPRIGHT", map, "TOPLEFT", -4, 0)
		tab:SetPoint("TOPRIGHT", map, "TOPLEFT", -2, -40)
	elseif screen - r >= WIDTH + 8 then
		f:SetPoint("TOPLEFT", map, "TOPRIGHT", 4, 0)
		tab:SetPoint("TOPLEFT", map, "TOPRIGHT", 2, -40)
	else
		f:SetPoint("TOPLEFT", map, "TOPLEFT", 6, -70)
		tab:SetPoint("TOPLEFT", map, "TOPLEFT", 6, -70)
		h = h - 110
	end
	tallest = math.max(320, math.min(h, UIParent:GetHeight() - 40))
	Fit()
end

-- one button on the map: not this addon's own while the player has the planner's on OpenMap's (starred in its menu)
local function OnOpenMap()
	local om = type(OpenMapDB) == "table" and OpenMapDB.worldmap
	if not (OpenMapAPI and type(om) == "table" and type(om.favorites) == "table") or om.mapButtons == false then return false end
	for _, id in ipairs(om.favorites) do if id == "ext.FlightMasterForever.planner" then return true end end
	return false
end
local function Tab()
	tab:SetShown(WorldMapFrame:IsShown() and not ns.db.open and not OnOpenMap())
end

local function Shown()
	local on = WorldMapFrame:IsShown()
	f:SetShown(on and ns.db.open)
	Tab()
	if on then Side() end
	if on and ns.db.open then Refresh() else Panel.Places() if on then Panel.ShowTrip() end end
	if not on and list then list:Hide() end
	if OpenMapAPI and OpenMapAPI.RefreshMenuToggles then OpenMapAPI.RefreshMenuToggles() end
end

function Panel.Set(open)
	ns.db.open = open and true or false
	if f then Shown() end
end
-- the planner, with the map opened by the player's own command when it's closed
function Panel.Open()
	ns.db.open = true
	if not f then return end
	if WorldMapFrame:IsShown() then Shown()
	elseif InCombatLockdown() then ns.Print("Open your map to see the planner.")
	elseif ToggleWorldMap then ToggleWorldMap() end
end

-- the gear's page. inn: with the box to say which town the inn is in
function Panel.Settings(on, inn)
	settings, body.picking = on, inn or false
	Panel.Draw()
end

local function Build()
	f = CreateFrame("Frame", "FlightMasterForeverPanel", UIParent)
	f:SetSize(WIDTH, 700)
	f:SetFrameStrata("HIGH")
	f:EnableMouse(true)
	ns.Glass(f)
	f:Hide()
	local crest = f:CreateTexture(nil, "ARTWORK")
	crest:SetTexture("Interface\\TargetingFrame\\UI-PVP-" .. (C.fac == "H" and "Horde" or "Alliance"))
	crest:SetTexCoord(0.03, 0.6, 0.03, 0.6)
	crest:SetSize(26, 26)
	crest:SetPoint("TOPLEFT", 10, -4)
	local title = ns.Text(f, "GameFontNormalLarge")
	title:SetPoint("TOPLEFT", 42, -9)
	title:SetText("Flight Master: Forever")
	ns.IconButton(f, "Close", 14, function() Panel.Set(false) end):SetPoint("TOPRIGHT", -6, -6)
	ns.Rule(f, 1, 0.25, -34)
	ns.Rule(f, 1, 0.25, FOOT - 2, true)

	-- along the bottom: the hearthstone, the learned flights and the settings
	-- (only the gear opens the settings: the rest is there to read, and gray like it)
	f.hearth = CreateFrame("Frame", nil, f)
	f.hearth:SetSize(150, 16)
	f.hearth:SetPoint("BOTTOMLEFT", 12, 6)
	f.hearth.text = ns.Text(f.hearth, "GameFontHighlightSmall")
	f.hearth.text:SetTextColor(0.61, 0.58, 0.54)
	f.hearth.text:SetPoint("LEFT", 21, 0)
	local stone = f.hearth:CreateTexture(nil, "ARTWORK")
	stone:SetTexture("Interface\\Icons\\INV_Misc_Rune_01")
	stone:SetTexCoord(0.08, 0.92, 0.08, 0.92)
	stone:SetSize(15, 15)
	stone:SetPoint("LEFT")
	f.learned = ns.Text(f, "GameFontHighlightSmall", "RIGHT")
	f.learned:SetTextColor(0.61, 0.58, 0.54)
	f.learned:SetPoint("BOTTOMRIGHT", -40, 9)
	ns.IconButton(f, "Gear", 15, function() Panel.Settings(not settings, ns.hearth.inn and not ns.hearth.id) end, "Settings"):SetPoint("BOTTOMRIGHT", -8, 3)

	tab = ns.Button(UIParent, "Flight Master", 104, 24, false, function() Panel.Set(true) end)
	tab:SetFrameStrata("HIGH")
	ns.Glass(tab)
	tab:SetScript("OnEnter", function()
		if not (OpenMapAPI and OpenMapAPI.RegisterMenuToggle) then return end
		GameTooltip:SetOwner(tab, "ANCHOR_RIGHT")
		GameTooltip:AddLine("Flight Master planner", 1, 0.82, 0)
		GameTooltip:AddLine("Star it in OpenMap's menu to have it with OpenMap's buttons instead of this one.", 1, 1, 1, true)
		GameTooltip:Show()
	end)
	tab:SetScript("OnLeave", function() GameTooltip:Hide() end)
	tab:Hide()

	-- everything under the title scrolls with the mouse wheel when it's taller than the panel
	local view = CreateFrame("ScrollFrame", nil, f)
	-- (it cuts off what's outside it, to a pixel or so: wider and higher than the boxes in it, so no outline is on its edge)
	view:SetPoint("TOPLEFT", PAD - ROOM, ROOM - HEAD)
	view:SetPoint("BOTTOMRIGHT", ROOM - PAD, FOOT)
	view:EnableMouseWheel(true)
	local sheet = CreateFrame("Frame", nil, view)
	sheet:SetSize(INNER + 2 * ROOM, 10)
	view:SetScrollChild(sheet)
	body = CreateFrame("Frame", nil, sheet)
	body:SetSize(INNER, 10)
	body:SetPoint("TOPLEFT", ROOM, -ROOM)
	body.view, body.sheet = view, sheet
	view:SetScript("OnMouseWheel", function(_, d)
		view:SetVerticalScroll(math.max(0, math.min(math.max(0, sheet:GetHeight() - view:GetHeight()), view:GetVerticalScroll() - d * 40)))
	end)

	-- (small towns without a flight master aren't offered. Darnassus has its flight master down in Rut'theran, and
	-- Valanaar is where the skyships to Zephras Isle land)
	local CITY = { [-104] = true, [-108] = true }
	local function major(o) return (o.fp or o.inst or CITY[o.id]) and not o.druid end
	Panel.Major = major
	boxes.from = Box("FROM", function(o) here = not o or o.here or false from = o and o.id or nil end, HEREITEM, major)
	boxes.to = Box("TO", function(o) to = o and o.id or nil if to then Remember(to) end end, nil, major)
	for i = 1, 3 do
		-- (a stop taken away closes the gap; an emptied one goes too)
		boxes[i] = Box("STOP", function(o) if o then stops[i] = o.id else table.remove(stops, i) end end, nil, major)
	end
	boxes.inn = Box("INN", function(o) body.picking = false if o then ns.SetInn(o.id) end end, nil,
		function(o) return (o.fp or o.town) and not o.druid end)

	Grip(boxes.from, function() return 1 end)
	Grip(boxes.to, function() return #stops + 2 end)
	for i = 1, 3 do Grip(boxes[i], function() return i + 1 end) end
	body.swap = ns.IconButton(body, "Swap", 20, function() Panel.Swap() end, "Swap start and destination")
	local rail = { stops = {}, dots = {} }
	body.rail = rail
	rail.ring = ns.Icon(body, "Ring", 13, 0.93, 0.9, 0.85)
	rail.pin = ns.Icon(body, "Pin", 19, 0.84, 0.22, 0.18)
	for i = 1, 3 do rail.stops[i] = ns.Icon(body, "Ring", 9, 0.84, 0.66, 0.38) end
	for i = 1, 12 do
		local d = body:CreateTexture(nil, "ARTWORK")
		d:SetTexture("Interface\\Buttons\\WHITE8X8")
		d:SetVertexColor(0.61, 0.58, 0.54, 1)
		d:SetSize(2, 2)
		rail.dots[i] = d
	end
	body.picks, body.heads = {}, {}
	body.marks = {}
	for i = 1, MARKS + 1 do
		body.marks[i] = ns.Link(body, INNER - 2, function(self) if self.id then ns.SetLearned(self.id, nil) end end)
	end
	body.learn = ns.Text(body, "GameFontHighlightSmall")
	body.learn:SetWidth(INNER - 4)
	body.learn:SetTextColor(0.66, 0.63, 0.59)

	local set = CreateFrame("Frame", nil, body)
	set:SetWidth(INNER)
	body.set = set
	set.head = ns.Text(set, "GameFontNormal")
	set.head:SetPoint("TOPLEFT", 2, -4)
	set.head:SetText("Settings")
	local back = ns.Link(set, 60, function() Panel.Settings(false) end)
	back:SetPoint("TOPRIGHT", -2, -5)
	back.text:SetJustifyH("RIGHT")
	back.text:SetText("Done")
	set.known = ns.Text(set, "GameFontHighlightSmall")
	set.known:SetWidth(INNER - 4)
	set.tele = ns.Text(set, "GameFontHighlightSmall")
	set.tele:SetWidth(INNER - 4)
	set.tele:SetSpacing(2)
	set.inn = ns.Link(set, INNER - 4, function() body.picking = not body.picking Panel.Draw() end)
	set.places = ns.Link(set, INNER - 4, function()
		ns.db.places = ns.db.places == false
		ns.Places.Close()
		Panel.Draw()
		Panel.Places()
	end)
	set.note = ns.Text(set, "GameFontDisableSmall")
	set.note:SetWidth(INNER - 4)
	set.note:SetSpacing(3)
	set.note:SetText("Times are estimates. Prices are before reputation discounts.\nVersion "
		.. (ns.Read(C_AddOns and C_AddOns.GetAddOnMetadata or GetAddOnMetadata, "FlightMasterForever", "Version") or "?"))
	body.say = ns.Text(body, "GameFontHighlight")
	body.say:SetWidth(INNER - 2)
	body.go = ns.Button(body, "Start trip", INNER / 2 - 4, 26, true, function()
		if not routes[picked] then return end
		local via = {}
		for _, s in ipairs(stops) do if s then via[#via + 1] = s end end
		ns.Trip.Start(routes[picked], to, via)
	end)
	body.add = ns.Button(body, "+ Add stop", INNER / 2 - 4, 26, false, function()
		if #stops < 3 then
			stops[#stops + 1] = false
			Panel.Draw()
			boxes[#stops]:SetFocus()
		end
	end)
end

function Panel.Attach()
	if f or not WorldMapFrame then return end
	Build()
	ns.MapLayer.Attach()
	local due, clock = 0, CreateFrame("Frame", nil, f)
	clock:SetScript("OnUpdate", function(_, elapsed)
		due = due - elapsed
		if due > 0 then return end
		due = 2
		Tick()
	end)
	WorldMapFrame:HookScript("OnShow", Shown)
	WorldMapFrame:HookScript("OnHide", Shown)
	for _, when in ipairs({ "OnShow", "OnHide", "OnSizeChanged" }) do WorldMapFrame:HookScript(when, ns.Trip.Cover) end
	WorldMapFrame:HookScript("OnSizeChanged", function() if WorldMapFrame:IsShown() then Side() end end)
	ns.OnChange(function() if f:IsShown() then Refresh() else Panel.Places() end end)
	local OM = OpenMapAPI
	if OM and OM.major == 1 and OM.RegisterMenuToggle then
		-- (OpenMap doesn't say when a star is put on or taken off)
		local wait, watch = 0, CreateFrame("Frame", nil, WorldMapFrame)
		watch:SetScript("OnUpdate", function(_, elapsed)
			wait = wait - elapsed
			if wait > 0 then return end
			wait = 0.3
			Tab()
		end)
		OM.RegisterMenuToggle("FlightMasterForever", {
			id = "planner", label = "Flight Master planner", icon = "Interface\\TaxiFrame\\UI-Taxi-Icon-Green",
			get = function() return ns.db.open end, set = Panel.Set,
		})
	end
	if WorldMapFrame:IsShown() then Shown() end
end

-- for the tests
function Panel.Plan(a, b, via)
	here, from, to, stops = a == nil, a, b, via or {}
	Refresh(true)
	return routes
end
