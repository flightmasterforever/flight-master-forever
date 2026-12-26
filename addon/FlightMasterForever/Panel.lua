--------------------------------------------------------------------------------
-- The planner beside the world map: from, to and stops, what the addon knows about the character, and up to three
-- routes. It stands on whichever side of the map has room, or over the map's edge when neither has (a full-screen map).
--------------------------------------------------------------------------------

local _, ns = ...
local R, D = ns.Router, ns.Data
local C, N = R.C, R.N
local Panel = {}
ns.Panel = Panel

local WIDTH, PAD = 330, 12
local INNER = WIDTH - 2 * PAD
local MARKS = 5                          -- how many flight points marked as not learned are listed
local f, tab, body, list
local boxes, cards = {}, {}
local here = true                        -- start from where the player is
local from, to, stops = nil, nil, {}     -- places picked; stops[i] is false while its box is empty
local routes, picked = {}, 1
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
	list = CreateFrame("Frame", nil, f, "BackdropTemplate")
	list:SetFrameStrata("DIALOG")
	list:SetSize(INNER, ROWS * ROW + 8)
	ns.Backdrop(list, 0.06, 0.055, 0.045, 0.98)
	list:EnableMouse(true)
	list:EnableMouseWheel(true)
	list.rows, list.top = {}, 0
	for i = 1, ROWS do
		local r = CreateFrame("Button", nil, list)
		r:SetSize(INNER - 8, ROW)
		r:SetPoint("TOPLEFT", 4, -4 - (i - 1) * ROW)
		r.hi = r:CreateTexture(nil, "HIGHLIGHT")
		r.hi:SetAllPoints()
		r.hi:SetColorTexture(1, 0.82, 0, 0.18)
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
	local b = CreateFrame("EditBox", nil, body, "BackdropTemplate")
	b:SetSize(INNER - 28, 30)
	b.only = only
	ns.Backdrop(b, 0.04, 0.038, 0.03, 1, 0.42, 0.37, 0.29)
	b:SetFontObject("GameFontHighlight")
	b:SetTextInsets(60, 24, 0, 0)
	b:SetAutoFocus(false)
	b:SetMaxLetters(40)
	b.label = ns.Text(b, "GameFontNormalSmall")
	b.label:SetPoint("LEFT", 16, 0)
	b.label:SetText(label)
	b.x = CreateFrame("Button", nil, b)
	b.x:SetSize(20, 20)
	b.x:SetPoint("RIGHT", -3, 0)
	b.x.text = ns.Text(b.x, "GameFontDisable", "CENTER")
	b.x.text:SetPoint("CENTER")
	b.x.text:SetText("x")
	b.x:SetScript("OnClick", function() b:ClearFocus() set(nil) Refresh() end)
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
	b:SetScript("OnEditFocusGained", function() b:HighlightText() b:Offer("") Panel.Places() end)
	b:SetScript("OnEditFocusLost", function()
		b:HighlightText(0, 0)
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
	here = type(list[1]) == "table"
	from = not here and list[1] or nil
	to = list[#list] or nil
	stops = {}
	for i = 2, #list - 1 do stops[i - 1] = list[i] end
	Refresh(true)
end
function Panel.Swap()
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
	local function wide(typing) g:SetSize(typing and 56 or INNER - 28 - 26, 30) end
	wide(false)
	b:HookScript("OnEditFocusGained", function() wide(true) end)
	b:HookScript("OnEditFocusLost", function() wide(false) end)
	g:SetPoint("LEFT")
	for i = 0, 5 do
		local dot = g:CreateTexture(nil, "ARTWORK")
		dot:SetSize(2, 2)
		dot:SetColorTexture(0.6, 0.55, 0.45, 1)
		dot:SetPoint("LEFT", 6 + (i % 2) * 4, (math.floor(i / 2) - 1) * 5)
	end
	local function mark(at)
		local all = { boxes.from }
		for i = 1, #stops do all[i + 1] = boxes[i] end
		all[#all + 1] = boxes.to
		for i, o in ipairs(all) do
			if i == at then o:SetBackdropBorderColor(1, 0.82, 0, 1) else o:SetBackdropBorderColor(0.42, 0.37, 0.29, 1) end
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
		b:SetFrameLevel(b.level)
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
			b.level = b:GetFrameLevel()
			b:SetFrameLevel(b.level + 20)
			b:SetAlpha(0.8)
		end
		b:SetPoint("TOPLEFT", 0, math.max(-(#stops + 1) * ROWH, math.min(0, -(row() - 1) * ROWH + by)))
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
		GameTooltip:SetOwner(g, "ANCHOR_RIGHT")
		GameTooltip:AddLine("Click to change it, drag to change the order", 1, 1, 1)
		GameTooltip:Show()
	end)
	g:SetScript("OnLeave", function() GameTooltip:Hide() end)
end

-- a place clicked on the map, as the start or the destination
function Panel.Choose(which, o)
	if not ns.db.open then Panel.Set(true) end
	if which == "from" then here, from = false, o.id else to = o.id end
	Refresh(true)
end
-- the switch for the flight masters on the map: what it does depends on whose icons they are
function Panel.Label()
	if not (body and body.places) then return end
	local off = ns.db.places == false
	body.places.text:SetText(ns.MapLayer.OpenMap() and "Click OpenMap's flight masters: " .. (off and "off" or "on")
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

local function Why(i, r)
	if i == 1 then return #routes > 1 and ns.GOLD .. (r.cheapest and "Fastest and cheapest" or "Fastest") .. "|r" or "" end
	if r.cheap then return ns.GREEN .. "Cheaper, saves " .. ns.Money(r.cheap) .. "|r" end
	if r.without then return ns.GREY .. "If you don't have " .. ns.PlaceName(r.without) .. "|r" end
	return ""
end

local function Card(i)
	local c = cards[i]
	if c then return c end
	c = CreateFrame("Button", nil, body, "BackdropTemplate")
	c:SetWidth(INNER)
	c.time = ns.Text(c, "GameFontNormalLarge", "RIGHT")
	c.time:SetPoint("TOPRIGHT", -9, -8)
	c.name = ns.Text(c, "GameFontHighlight")
	c.name:SetPoint("TOPLEFT", 10, -9)
	c.name:SetWidth(INNER - 90)
	c.fare = ns.Text(c, "GameFontHighlightSmall", "RIGHT")
	c.why = ns.Text(c, "GameFontHighlightSmall")
	c.why:SetPoint("TOPLEFT", c.name, "BOTTOMLEFT", 0, -4)
	c.fare:SetPoint("TOP", c.why, "TOP")
	c.fare:SetPoint("RIGHT", -10, 0)
	c.steps = {}
	c:SetScript("OnClick", function()
		if picked == i then return end
		picked = i
		Panel.Draw()
		ns.MapLayer.Show(routes[picked])
	end)
	cards[i] = c
	return c
end

local function Step(c, i)
	local s = c.steps[i]
	if s then return s end
	s = CreateFrame("Frame", nil, c)
	s:SetWidth(INNER - 20)
	s.badge = ns.Badge(s, 20)
	s.badge:SetPoint("TOPLEFT", 0, -1)
	s.text = ns.Text(s, "GameFontNormal")
	s.text:SetPoint("TOPLEFT", 28, -1)
	s.text:SetWidth(INNER - 50)
	s.small = ns.Text(s, "GameFontHighlightSmall")
	s.small:SetPoint("TOPLEFT", s.text, "BOTTOMLEFT", 0, -2)
	s.small:SetWidth(INNER - 50)
	s.small:SetTextColor(0.72, 0.69, 0.63)
	c.steps[i] = s
	return s
end

local function DrawCard(i, r, y)
	local c, on = Card(i), i == picked
	-- (in place and shown first: text in a frame that isn't has no height to measure)
	c:SetPoint("TOPLEFT", 0, y)
	c:Show()
	if on then ns.Backdrop(c, 0.17, 0.14, 0.07, 1, 0.88, 0.67, 0.17) else ns.Backdrop(c, 0.05, 0.045, 0.035, 1, 0.27, 0.25, 0.2) end
	c.name:SetText(Title(r))
	c.time:SetText(ns.Time(r.total))
	local why = Why(i, r)
	c.why:SetText(why ~= "" and why or " ")
	c.fare:SetText(ns.Money(r.fare))
	local h = 9 + c.name:GetStringHeight() + 4 + c.why:GetStringHeight() + 8
	for k, l in ipairs(on and r.legs or {}) do
		local s = Step(c, k)
		s:SetPoint("TOPLEFT", 10, -h)
		s:Show()
		local text, small = ns.StepText(r.legs, k, true)
		s.badge:Look(k, k == #r.legs and "last" or nil)
		s.text:SetText(text)
		s.small:SetText(small)
		local sh = s.text:GetStringHeight() + s.small:GetStringHeight() + 9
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
	c.ask = c.ask or ns.Link(c, INNER - 48, function() asking = not asking Panel.Draw() end)
	c.missing = c.missing or {}
	for n = 1, math.max(#c.missing, #ask) do
		local m = c.missing[n]
		if not m then
			m = ns.Link(c, INNER - 48, function(self) ns.SetLearned(self.id, false) end)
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
			m:SetPoint("TOPLEFT", 38, -h)
			h = h + 18
		end
	end
	c.ask:SetShown(#ask > 0)
	if #ask > 0 then
		c.ask:SetPoint("TOPLEFT", 38, -h - 2)
		c.ask.text:SetText(asking and "Done" or "Haven't learned one of these?")
		h = h + 22
	end
	c:SetHeight(h)
	return y - h - 7
end

--------------------------------------------------------------------------------
-- The panel itself
--------------------------------------------------------------------------------

local function Known()
	local fl, h, out = ns.flights, ns.hearth, {}
	if fl.kalimdor or fl.east then
		out[1] = ns.GREEN .. "Learned flights:|r " .. fl.got .. " of " .. fl.all
		if not (fl.kalimdor and fl.east) then
			out[2] = ns.GREY .. ("Open a flight master in %s to add the ones there."):format(fl.kalimdor and "the Eastern Kingdoms" or "Kalimdor") .. "|r"
		end
	else
		out[1] = ns.GREY .. "Open any flight master's map once and I'll know which flights you've learned. Until then I count them all.|r"
	end
	if h.inn then
		if h.id then
			out[#out + 1] = ns.GREEN .. "Hearthstone:|r " .. ns.PlaceName(h.id) .. (h.wait > 0 and ", ready in " .. ns.Time(h.wait) or ", ready")
		else
			out[#out + 1] = ns.GREEN .. "Hearthstone:|r " .. h.inn .. ns.GREY .. " (click to say where that is)|r"
		end
	end
	return table.concat(out, "\n")
end

local function Label(b, text) if not b:HasFocus() then b:SetText(text) b:SetCursorPosition(0) end end

function Panel.Draw()
	if not f or not f:IsShown() then return end
	local a = here and ns.MyPlace()
	local at
	if a then at = N[Start()] end
	Label(boxes.from, here and "Where I am" .. (at and at.name ~= "" and " (" .. at.name .. ")" or "") or from and N[from].name or "")
	Label(boxes.to, to and N[to].name or "")
	body.swap:SetPoint("TOPRIGHT", 0, -(#stops + 1) * ROWH / 2 + 7)
	local y = -36
	boxes.from:SetPoint("TOPLEFT", 0, 0)
	for i = 1, 3 do
		local b = boxes[i]
		b:SetShown(stops[i] ~= nil)
		if stops[i] ~= nil then
			Label(b, stops[i] and N[stops[i]].name or "")
			b:SetPoint("TOPLEFT", 0, y)
			y = y - 36
		end
	end
	boxes.to:SetPoint("TOPLEFT", 0, y)
	y = y - 40
	body.known:SetText(Known())
	body.known:SetPoint("TOPLEFT", 1, y)
	body.inn:SetShown(ns.hearth.inn ~= nil)
	y = y - body.known:GetStringHeight() - 8
	boxes.inn:SetShown(body.picking and true or false)
	if body.picking then
		Label(boxes.inn, "")
		boxes.inn:SetPoint("TOPLEFT", 0, y)
		y = y - 36
	end
	-- the flight points the player said aren't learned: a click takes that back
	local marked = ns.flights.marked
	for i = 1, MARKS + 1 do
		local m = body.marks[i]
		local id = marked[i]
		m:SetShown(id ~= nil)
		if id then
			m.id = i <= MARKS and id or nil
			m.text:SetText(m.id and ns.GREY .. "Not learned:|r |cffffffff" .. ns.PlaceName(id) .. "|r  Undo" or ns.GREY .. ("and %d more, greyed on the map|r"):format(#marked - MARKS))
			m:SetPoint("TOPLEFT", 1, y)
			y = y - 17
		end
	end
	if marked[1] then y = y - 5 end
	local start = here and at or from
	local trip = ns.Trip.Active()
	local say = not to and (trip and "You're on your way to " .. ns.PlaceName(trip.to) .. ". The map shows what's left of the trip." or "Choose where you want to go.")
		or not start and (here and "The game doesn't say where you are right now. Choose a start instead." or "Choose where you start.")
		or #routes == 0 and ((from or at and at.id) == to and "You're already there." or "I can't find a route between these two.") or ""
	body.say:SetText(say)
	body.say:SetShown(say ~= "")
	if say ~= "" then
		body.say:SetPoint("TOPLEFT", 1, y - 4)
		y = y - body.say:GetStringHeight() - 14
	end
	local shown = say == "" and #routes or 0
	for i = 1, shown do y = DrawCard(i, routes[i], y) end
	for i = shown + 1, #cards do cards[i]:Hide() end
	body.go:SetEnabled(shown > 0)
	body.go:SetText(trip and "Start this trip" or "Start trip")
	body.add:SetEnabled(#stops < 3)
	body.go:SetPoint("TOPLEFT", 0, y - 4)
	body.add:SetPoint("TOPLEFT", INNER / 2 + 4, y - 4)
	y = y - 34
	body.note:SetPoint("TOPLEFT", 1, y - 4)
	y = y - 8 - body.note:GetStringHeight()
	Panel.Label()
	body.places:SetPoint("TOPLEFT", 1, y - 6)
	y = y - 24
	body:SetHeight(-y)
end

-- plan again and draw. fit: move the map to the new route
Refresh = function(fit)
	if not f then return end
	Plan()
	if fit then ns.Places.Close() end
	Panel.Draw()
	Panel.Places()
	if #routes > 0 then
		ns.MapLayer.Show(routes[picked])
		if fit then ns.MapLayer.Fit() end
	else
		Panel.ShowTrip()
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
	f:SetHeight(math.max(320, math.min(h, UIParent:GetHeight() - 40)))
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

local function Build()
	f = CreateFrame("Frame", "FlightMasterForeverPanel", UIParent, "BackdropTemplate")
	f:SetSize(WIDTH, 700)
	f:SetFrameStrata("HIGH")
	f:EnableMouse(true)
	ns.Backdrop(f, 0.1, 0.09, 0.07, 0.97)
	f:Hide()
	local bar = f:CreateTexture(nil, "BORDER")
	bar:SetColorTexture(0.2, 0.185, 0.16, 1)
	bar:SetPoint("TOPLEFT", 1, -1)
	bar:SetPoint("TOPRIGHT", -1, -1)
	bar:SetHeight(24)
	local title = ns.Text(f, "GameFontNormal", "CENTER")
	title:SetPoint("TOP", 0, -7)
	title:SetText("Flight Master: Forever")
	local x = CreateFrame("Button", nil, f, "UIPanelCloseButton")
	x:SetSize(24, 24)
	x:SetPoint("TOPRIGHT", -1, -1)
	x:SetScript("OnClick", function() Panel.Set(false) end)

	tab = CreateFrame("Button", nil, UIParent, "UIPanelButtonTemplate")
	tab:SetFrameStrata("HIGH")
	tab:SetSize(104, 24)
	tab:SetText("Flight Master")
	tab:SetScript("OnClick", function() Panel.Set(true) end)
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
	view:SetPoint("TOPLEFT", PAD, -36)
	view:SetPoint("BOTTOMRIGHT", -PAD, 8)
	view:EnableMouseWheel(true)
	body = CreateFrame("Frame", nil, view)
	body:SetSize(INNER, 10)
	view:SetScrollChild(body)
	view:SetScript("OnMouseWheel", function(_, d)
		view:SetVerticalScroll(math.max(0, math.min(math.max(0, body:GetHeight() - view:GetHeight()), view:GetVerticalScroll() - d * 40)))
	end)

	-- (small towns without a flight master aren't offered. Darnassus has its flight master down in Rut'theran, and
	-- Valanaar is where the skyships to Zephras Isle land)
	local CITY = { [-104] = true, [-108] = true }
	local function major(o) return (o.fp or o.inst or CITY[o.id]) and not o.druid end
	Panel.Major = major
	boxes.from = Box("FROM", function(o) here = o and o.here or false from = o and o.id or nil end, HEREITEM, major)
	boxes.to = Box("TO", function(o) to = o and o.id or nil end, nil, major)
	for i = 1, 3 do
		-- (a stop taken away closes the gap; an emptied one goes too)
		boxes[i] = Box("STOP", function(o) if o then stops[i] = o.id else table.remove(stops, i) end end, nil, major)
	end
	boxes.inn = Box("INN", function(o) body.picking = false if o then ns.SetInn(o.id) end end, nil,
		function(o) return (o.fp or o.town) and not o.druid end)

	Grip(boxes.from, function() return 1 end)
	Grip(boxes.to, function() return #stops + 2 end)
	for i = 1, 3 do Grip(boxes[i], function() return i + 1 end) end
	body.swap = CreateFrame("Button", nil, body)
	body.swap:SetSize(24, 44)
	for i, way in ipairs({ "Up", "Down" }) do
		local t = body.swap:CreateTexture(nil, "ARTWORK")
		t:SetTexture("Interface\\Buttons\\UI-ScrollBar-Scroll" .. way .. "Button-Up")
		t:SetTexCoord(0.2, 0.8, 0.2, 0.8)
		t:SetSize(18, 18)
		t:SetPoint("CENTER", 0, i == 1 and 10 or -10)
	end
	body.swap:SetScript("OnClick", Panel.Swap)
	body.swap:SetScript("OnEnter", function()
		GameTooltip:SetOwner(body.swap, "ANCHOR_RIGHT")
		GameTooltip:AddLine("Swap start and destination", 1, 1, 1)
		GameTooltip:Show()
	end)
	body.swap:SetScript("OnLeave", function() GameTooltip:Hide() end)
	body.marks = {}
	for i = 1, MARKS + 1 do
		body.marks[i] = ns.Link(body, INNER - 2, function(self) if self.id then ns.SetLearned(self.id, nil) end end)
	end
	body.places = ns.Link(body, INNER - 2, function()
		ns.db.places = ns.db.places == false
		ns.Places.Close()
		Panel.Draw()
		Panel.Places()
	end)

	local version = ns.Text(body.places, "GameFontDisableSmall", "RIGHT")
	version:SetPoint("TOPRIGHT")
	version:SetText(ns.Read(C_AddOns and C_AddOns.GetAddOnMetadata or GetAddOnMetadata, "FlightMasterForever", "Version") or "")

	body.known = ns.Text(body, "GameFontHighlightSmall")
	body.known:SetWidth(INNER - 2)
	body.known:SetSpacing(3)
	body.inn = CreateFrame("Button", nil, body)
	body.inn:SetPoint("BOTTOMLEFT", body.known, "BOTTOMLEFT")
	body.inn:SetPoint("BOTTOMRIGHT", body.known, "BOTTOMRIGHT")
	body.inn:SetHeight(16)
	body.inn:SetScript("OnClick", function() body.picking = not body.picking Panel.Draw() end)
	body.inn:SetScript("OnEnter", function()
		GameTooltip:SetOwner(body.inn, "ANCHOR_RIGHT")
		GameTooltip:AddLine("Your inn: " .. (ns.hearth.inn or ""), 1, 0.82, 0)
		GameTooltip:AddLine("Click to choose the town it's in, if this isn't right.", 1, 1, 1, true)
		GameTooltip:Show()
	end)
	body.inn:SetScript("OnLeave", function() GameTooltip:Hide() end)
	body.say = ns.Text(body, "GameFontHighlight")
	body.say:SetWidth(INNER - 2)
	body.go = CreateFrame("Button", nil, body, "UIPanelButtonTemplate")
	body.go:SetSize(INNER / 2 - 4, 26)
	body.go:SetScript("OnClick", function()
		if not routes[picked] then return end
		local via = {}
		for _, s in ipairs(stops) do if s then via[#via + 1] = s end end
		ns.Trip.Start(routes[picked], to, via)
	end)
	body.add = CreateFrame("Button", nil, body, "UIPanelButtonTemplate")
	body.add:SetSize(INNER / 2 - 4, 26)
	body.add:SetText("Add stop")
	body.add:SetScript("OnClick", function()
		if #stops < 3 then
			stops[#stops + 1] = false
			Panel.Draw()
			boxes[#stops]:SetFocus()
		end
	end)
	body.note = ns.Text(body, "GameFontDisableSmall")
	body.note:SetWidth(INNER - 2)
	body.note:SetText("Times are estimates. Prices are before reputation discounts.")
end

function Panel.Attach()
	if f or not WorldMapFrame then return end
	Build()
	ns.MapLayer.Attach()
	WorldMapFrame:HookScript("OnShow", Shown)
	WorldMapFrame:HookScript("OnHide", Shown)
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
