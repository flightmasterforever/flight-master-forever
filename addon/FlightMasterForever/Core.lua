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

ns.GOLD, ns.GREEN, ns.GREY, ns.RED = "|cffffd100", "|cff40e040", "|cffb8b0a0", "|cffff6050"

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

-- a dark panel with a thin metal edge
function ns.Backdrop(f, r, g, b, a, er, eg, eb)
	f:SetBackdrop({ bgFile = "Interface\\Buttons\\WHITE8X8", edgeFile = "Interface\\Buttons\\WHITE8X8", edgeSize = 1 })
	f:SetBackdropColor(r, g, b, a or 1)
	f:SetBackdropBorderColor(er or 0.43, eg or 0.4, eb or 0.36, 1)
end

function ns.Text(parent, font, justify)
	local fs = parent:CreateFontString(nil, "OVERLAY", font or "GameFontHighlight")
	fs:SetJustifyH(justify or "LEFT")
	fs:SetJustifyV("TOP")
	return fs
end

-- a filled circle with a number in it: the steps in the panel, in the trip list and on the map
local CIRCLE = "Interface\\CharacterFrame\\TempPortraitAlphaMask"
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
		if kind == "last" then self.edge:SetVertexColor(1, 0.56, 0.49) self.fill:SetVertexColor(0.7, 0.14, 0.1)
		elseif kind == "done" then self.edge:SetVertexColor(0.25, 0.88, 0.25) self.fill:SetVertexColor(0.11, 0.42, 0.11)
		elseif kind == "start" then self.edge:SetVertexColor(1, 1, 1) self.fill:SetVertexColor(0.1, 0.07, 0.03)
		else self.edge:SetVertexColor(1, 0.82, 0) self.fill:SetVertexColor(0.42, 0.29, 0.02) end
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
	b:SetScript("OnLeave", function() b.text:SetTextColor(1, 0.82, 0) end)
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
		if l.label == "Hearthstone" then return "Hearthstone to " .. name, "10 sec cast" end
		return l.label, l.label == ns.Router.TRANSPONDER and "to " .. ns.PlaceName(l.b) or "10 sec cast"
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
	elseif msg == "help" then
		ns.Print("/fmf opens the planner. /fmf stop ends the trip, /fmf reset moves the trip list back, /fmf forget clears the flights this character has learned.")
	else ns.Panel.Open() end
end
function FlightMasterForever_OnAddonCompartmentClick() ns.Panel.Open() end
