--------------------------------------------------------------------------------
-- The trip list: the steps on screen while the map is closed. It moves on by itself as you reach each place, and a
-- click on a step makes that one the current step.
--------------------------------------------------------------------------------

local _, ns = ...
local R = ns.Router
local T = {}
ns.Trip = T

local WIDTH = 270
local REACH = { fly = 6, ride = 25, walk = 6, tele = 30 }  -- how near a step's end counts as there, in map units (15 yards each)
local f, rows, ticker = nil, {}, nil
local trip                      -- { route, step, to, from, stops }: saved with the character
local flying                    -- when the flight in progress took off

function T.Active() return trip end

-- seconds until the teleport of this step can be used. (A long one has just been used: it isn't waited for)
local function cooldown(l)
	local s = l.kind == "tele" and ns.Wait(l.label) or 0
	return s <= R.WAIT_MAX and s or 0
end

local Cover
local function hint(l)
	if l.kind == "fly" then
		return flying and "Flying, " .. ns.Time(math.max(0, l.t - (GetTime() - flying))) .. " left" or ("At the flight master, choose %s"):format(ns.PlaceName(l.b))
	elseif l.kind == "ride" then
		return l.label == "Tram" and "Take the Deeprun Tram" or ("Board the %s at %s"):format(l.label:lower(), ns.PlaceName(l.a))
	elseif l.kind == "tele" then
		local s = cooldown(l)
		if s > 0 then return "Ready in " .. (s < 60 and ("%d sec"):format(math.ceil(s)) or ns.Time(s)) end
		return l.label == "Hearthstone" and "Use your hearthstone" or l.label == R.TRANSPONDER and "Use the teleporter" or "Cast or use it now"
	end
	return l.label == "portal" and "Take the portal" or ns.Time(l.t) .. " along the road"
end

local function left()
	local s = 0
	for i = trip.step, #trip.route.legs do s = s + trip.route.legs[i].t end
	local l = trip.route.legs[trip.step]
	if l.wait then s = s - l.t + cooldown(l) + 10 end
	if flying then s = s - math.min(GetTime() - flying, trip.route.legs[trip.step].t) end
	return s
end

function T.Place()
	if not f then return end
	f:ClearAllPoints()
	local p = ns.db.tripAt
	if p then f:SetPoint(p[1], UIParent, p[2], p[3], p[4]) else f:SetPoint("TOPRIGHT", UIParent, "TOPRIGHT", -30, -260) end
end

local function button(parent, text, w, click)
	local b = CreateFrame("Button", nil, parent)
	b:SetSize(w, 16)
	b.text = ns.Text(b, "GameFontNormalSmall", "RIGHT")
	b.text:SetAllPoints()
	b.text:SetText(text)
	b:SetScript("OnClick", click)
	b:SetScript("OnEnter", function() b.text:SetTextColor(1, 1, 1) end)
	b:SetScript("OnLeave", function() b.text:SetTextColor(0.84, 0.66, 0.38) end)
	return b
end

-- the map's window over the list would cut it in half: the list makes way for it while the map is open
Cover = function()
	if not f or not trip then return end
	local map, over = WorldMapFrame, false
	if map and map:IsVisible() and f:GetLeft() and map:GetLeft() then
		local k = map:GetEffectiveScale() / f:GetEffectiveScale()
		over = f:GetLeft() < map:GetRight() * k and f:GetRight() > map:GetLeft() * k and f:GetBottom() < map:GetTop() * k and f:GetTop() > map:GetBottom() * k
	end
	f:SetAlpha(over and 0 or 1)
	f:EnableMouse(not over)
	for _, b in ipairs(rows) do b:EnableMouse(not over) end
	for _, b in ipairs({ f.stop, f.again }) do b:EnableMouse(not over) end
end
T.Cover = function() Cover() end

local function Build()
	f = CreateFrame("Frame", "FlightMasterForeverTrip", UIParent)
	f:SetSize(WIDTH, 100)
	f:SetClampedToScreen(true)
	f:SetMovable(true)
	f:EnableMouse(true)
	f:RegisterForDrag("LeftButton")
	f:SetScript("OnDragStart", f.StartMoving)
	f:SetScript("OnDragStop", function()
		f:StopMovingOrSizing()
		local p, _, rp, x, y = f:GetPoint(1)
		ns.db.tripAt = { p, rp, x, y }
		Cover()
	end)
	ns.Backdrop(f, 0.043, 0.043, 0.043, 0.75, 0, 0, 0, 0)
	f.title = ns.Text(f, "GameFontNormal")
	f.title:SetPoint("TOPLEFT", 10, -9)
	f.title:SetPoint("TOPRIGHT", -80, -9)
	f.title:SetWordWrap(false)
	f.left = ns.Text(f, "GameFontHighlight", "RIGHT")
	f.left:SetPoint("TOPRIGHT", -10, -9)
	ns.Rule(f, 10, 0.35, -27)
	f.stop = button(f, "End trip", 60, function() T.Stop() end)
	f.stop:SetPoint("BOTTOMRIGHT", -10, 6)
	f.again = button(f, "New route from here", 130, function() T.Again() end)
	f.again:SetPoint("BOTTOMLEFT", 10, 6)
	f.again.text:SetJustifyH("LEFT")
	T.Place()
end

local function Row(i)
	local r = rows[i]
	if r then return r end
	r = CreateFrame("Button", nil, f)
	r:SetPoint("LEFT", 4, 0)
	r:SetPoint("RIGHT", -4, 0)
	r.glow = r:CreateTexture(nil, "BACKGROUND")
	r.glow:SetAllPoints()
	r.glow:SetColorTexture(0.84, 0.66, 0.38, 0.16)
	r.badge = ns.Badge(r, 20)
	r.badge:SetPoint("TOPLEFT", 6, -5)
	r.chip = ns.Chip(r, 20)
	r.chip:SetPoint("TOPLEFT", 32, -5)
	r.text = ns.Text(r, "GameFontHighlight")
	r.text:SetTextColor(0.72, 0.69, 0.63)
	r.text:SetPoint("TOPLEFT", 59, -4)
	r.text:SetWidth(WIDTH - 76)
	r.small = ns.Text(r, "GameFontHighlightSmall")
	r.small:SetPoint("TOPLEFT", r.text, "BOTTOMLEFT", 0, -2)
	r.small:SetWidth(WIDTH - 76)
	r:SetScript("OnClick", function() T.Go(i) end)
	rows[i] = r
	return r
end

local function Draw()
	if not trip then
		if f then f:Hide() end
		return
	end
	if not f then Build() end
	local legs = trip.route.legs
	f:Show()
	f.title:SetText("To " .. ns.PlaceName(trip.to))
	f.left:SetText(ns.Time(left()) .. " left")
	local y = -32
	for i, l in ipairs(legs) do
		local r = Row(i)
		r:SetPoint("TOP", f, "TOP", 0, y)
		r:Show()
		local text, small = ns.StepText(legs, i)
		local done, now = i < trip.step, i == trip.step
		r.badge:Look(i, done and "done" or i == #legs and "last" or nil)
		r.chip:Look(l)
		r.text:SetText(text)
		r.small:SetText(done and "Done" or now and hint(l) or small)
		if now then r.small:SetTextColor(1, 1, 1) else r.small:SetTextColor(0.72, 0.69, 0.63) end
		r:SetAlpha(done and 0.6 or 1)
		r.glow:SetShown(now)
		local h = r.text:GetStringHeight() + r.small:GetStringHeight() + 11
		r:SetHeight(h)
		y = y - h
	end
	for i = #legs + 1, #rows do rows[i]:Hide() end
	f:SetHeight(-y + 28)
	Cover()
end

function T.Go(step)
	if not trip then return end
	trip.step, flying = step, nil
	if step > #trip.route.legs then
		ns.Print("You've reached " .. ns.PlaceName(trip.to) .. ".")
		return T.Stop()
	end
	Draw()
	ns.Panel.TripChanged()
end

-- once a second: taking off and landing, and whether the step's end has been reached
local function Watch()
	if not trip then return end
	local l = trip.route.legs[trip.step]
	if ns.Read(UnitOnTaxi, "player") then
		if l.kind == "fly" and not flying then flying = GetTime() end
		return Draw()
	end
	flying = nil
	local x, y = ns.MyPlace()
	if x then
		-- (the next step's end too: a step can be passed without stopping at its end. Not when that's where this
		-- step starts, on a trip there and back)
		local start = R.N[l.a]
		for i = math.min(trip.step + 1, #trip.route.legs), trip.step, -1 do
			local leg = trip.route.legs[i]
			local o = R.N[leg.b]
			local reach = REACH[leg.kind]
			local back = i > trip.step and o and start and R.Near(o, start.x, start.y, reach)
			if o and not back and R.Near(o, x, y, reach) then return T.Go(i + 1) end
		end
	end
	Draw()
end

local function Run()
	flying = nil
	if ticker then ticker:Cancel() end
	ticker = C_Timer.NewTicker(1, Watch)
	Draw()
end

function T.Start(route, to, stops)
	trip = { route = route, step = 1, to = to, stops = stops }
	ns.char.trip = trip
	Run()
	ns.Panel.TripStarted()
end

function T.Stop()
	if ticker then ticker:Cancel() ticker = nil end
	trip, flying = nil, nil
	ns.char.trip = nil
	Draw()
	ns.Panel.TripChanged()
end

-- plan again from where the player is, through the stops still ahead
function T.Again()
	if not trip then return end
	local x, y = ns.MyPlace()
	if not x then return ns.Print("The game doesn't say where you are right now, so I can't plan from here.") end
	ns.ReadCharacter()
	local ahead, legs = {}, trip.route.legs
	for i = trip.step, #legs do if legs[i].stopEnd then ahead[#ahead + 1] = legs[i].b end end
	local best = R.Solve(R.SetHere(x, y), trip.to, ahead)[1]
	if best then T.Start(best, trip.to, ahead) else ns.Print("I can't find a route from here.") end
end

-- a trip under way when the game was closed or reloaded goes on
function T.Restore()
	local t = ns.char.trip
	if type(t) ~= "table" or type(t.route) ~= "table" or type(t.route.legs) ~= "table" or not t.route.legs[t.step or 0] or not R.N[t.to] then
		ns.char.trip = nil
		return
	end
	-- (a place the planner no longer has, after an update of its data)
	for _, l in ipairs(t.route.legs) do
		if l.b ~= R.HERE and not R.N[l.b] then ns.char.trip = nil return end
	end
	trip = t
	Run()
end
