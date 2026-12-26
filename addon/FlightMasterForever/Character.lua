--------------------------------------------------------------------------------
-- What the game already knows about this character, so nobody has to fill it in: faction, learned flights, where the
-- hearthstone goes and whether it's ready, class teleports and travel items. All of it lands in ns.Router.C.
--------------------------------------------------------------------------------

local _, ns = ...
local R = ns.Router
local C, N = R.C, R.N

local HEARTHSTONE = 6948
local SPELLS = { [3561] = "Teleport: Stormwind", [3562] = "Teleport: Ironforge", [3565] = "Teleport: Darnassus",
	[3567] = "Teleport: Orgrimmar", [3563] = "Teleport: Undercity", [3566] = "Teleport: Thunder Bluff",
	[1297659] = "Teleport: Dalaran", [18960] = "Teleport: Moonglade" }
local ITEMS = { [18986] = "Ultrasafe Transporter: Gadgetzan", [18984] = "Dimensional Ripper - Everlook" }
local TRANSPONDER = 9173

-- inns in the capitals: the hearthstone names the part of the city, not the city
local INNS = { ["Stormwind City"] = "Stormwind", ["Trade District"] = "Stormwind", ["Old Town"] = "Stormwind", ["The Commons"] = "Ironforge",
	["City of Ironforge"] = "Ironforge", ["Craftsmen's Terrace"] = "Darnassus", ["Valley of Strength"] = "Orgrimmar",
	["The Trade Quarter"] = "Undercity", ["Trade Quarter"] = "Undercity", ["Lower Rise"] = "Thunder Bluff", ["The Crossroads"] = "Crossroads",
	["Theramore Isle"] = "Theramore", ["Feathermoon Stronghold"] = "Feathermoon", ["Grom'gol Base Camp"] = "Grom'gol" }

local function known(spell)
	if C_SpellBook and C_SpellBook.IsSpellKnown then return ns.Read(C_SpellBook.IsSpellKnown, spell) end
	return ns.Read(IsPlayerSpell or IsSpellKnown, spell)
end
local function have(item)
	return (ns.Read(C_Item and C_Item.GetItemCount or GetItemCount, item) or 0) > 0
end
-- seconds until an item can be used again; 0 when it's ready. When the game won't say (in combat), what it last said counts
local ends = {}
local function wait(item)
	local start, duration = ns.Read(C_Container and C_Container.GetItemCooldown or GetItemCooldown, item)
	if type(start) == "number" and type(duration) == "number" then
		-- (the clock starts with the computer: a cooldown from before that comes as a time far ahead)
		if start > GetTime() + 1 then start = start - 2 ^ 32 / 1000 end
		ends[item] = start ~= 0 and duration >= 2 and start + duration or 0
	end
	return math.max(0, (ends[item] or 0) - GetTime())
end
function ns.Wait(label)
	if label == "Hearthstone" then return wait(HEARTHSTONE) end
	for item, name in pairs(ITEMS) do if name == label then return wait(item) end end
	return 0
end

-- the place the hearthstone goes to: the player's own choice for this inn, else the place of that name
local function hearth()
	local inn = ns.Read(GetBindLocation)
	if not inn or inn == "" then return end
	local own = ns.char.inns and ns.char.inns[inn]
	if own and N[own] then return own, inn end
	local name = INNS[inn] or inn
	for _, o in ipairs(R.order) do
		if (o.fp or o.town) and o.name == name and o.f[C.fac] and not o.druid then return o.id, inn end
	end
	return nil, inn
end
-- the player says where an inn is, for the ones that aren't found by name (Goldshire, or another language's names)
function ns.SetInn(id)
	local inn = ns.Read(GetBindLocation)
	if not inn then return end
	ns.char.inns = ns.char.inns or {}
	ns.char.inns[inn] = id
	ns.ReadCharacter()
	ns.Changed()
end

-- the player says a flight point is learned or isn't. It stays that way until a flight master's map says otherwise
function ns.SetLearned(id, on)
	ns.char.mine[id] = on
	ns.ReadCharacter()
	ns.Changed()
end

function ns.ContinentOf(id) return (R.World(N[id].x, N[id].y)) end

function ns.ReadCharacter()
	C.fac = ns.Read(UnitFactionGroup, "player") == "Horde" and "H" or "A"
	local _, class = ns.Read(UnitClass, "player")
	C.druid = class == "DRUID"
	C.tele, C.cool = {}, {}
	for spell, label in pairs(SPELLS) do if known(spell) then C.tele[label] = true end end
	for item, label in pairs(ITEMS) do
		if have(item) then
			C.tele[label] = true
			local left = wait(item)
			if left > 0 then C.cool[label] = left end
		end
	end
	C.gnome = C.fac == "H" and have(TRANSPONDER)
	local home, inn = hearth()
	local left = wait(HEARTHSTONE)
	if have(HEARTHSTONE) then C.tele.Hearthstone = home end
	if left > 0 then C.cool.Hearthstone = left end
	ns.hearth = { id = home, inn = inn, wait = left }
	-- flights: on a continent where a flight master has been opened, the ones it didn't list aren't learned.
	-- Elsewhere nothing is known yet, and every flight counts as learned, as on the website
	C.avoid, C.learned = {}, {}
	local got, all, marked = 0, 0, {}
	for _, o in ipairs(R.order) do
		if o.fp and o.f[C.fac] and (not o.druid or C.druid) then
			all = all + 1
			local mine = ns.char.mine[o.id]
			if mine == false then
				C.avoid[o.id] = true
				marked[#marked + 1] = o.id
			elseif mine or ns.char.learned[o.id] then C.learned[o.id] = true got = got + 1
			elseif ns.char.scanned[ns.ContinentOf(o.id)] then C.avoid[o.id] = true end
		end
	end
	ns.flights = { got = got, all = all, marked = marked, kalimdor = ns.char.scanned[1], east = ns.char.scanned[0] }
end

--------------------------------------------------------------------------------
-- Learned flights: read off the flight master's own map, and as a new one is learned
--------------------------------------------------------------------------------

-- the game's name for each flight point, in the player's language -> this faction's flight point
local function byName()
	local names = {}
	for _, o in ipairs(R.order) do
		if o.fp and o.f[C.fac] and not o.druid then names[o.name .. ", " .. o.zone] = o.id names[o.name] = o.id end
	end
	if C_TaxiMap and C_TaxiMap.GetTaxiNodesForMap then
		for _, map in ipairs({ 1414, 1415 }) do
			for _, t in ipairs(ns.Read(C_TaxiMap.GetTaxiNodesForMap, map) or {}) do
				local o = N[t.nodeID]
				if o and o.fp and o.f[C.fac] and t.name then names[t.name] = o.id end
			end
		end
	end
	return names
end

-- (DISTANT is a point a flight only passes through that this character hasn't learned)
local LEARNED = { CURRENT = true, REACHABLE = true, UNREACHABLE = true }
ns.On("TAXIMAP_OPENED", function()
	local names, here = byName(), nil
	for i = 1, ns.Read(NumTaxiNodes) or 0 do
		local name, kind = ns.Read(TaxiNodeName, i), ns.Read(TaxiNodeGetType, i)
		local id = name and names[name]
		if id then
			if LEARNED[kind] or kind == "DISTANT" then ns.char.mine[id] = nil end
			if LEARNED[kind] then ns.char.learned[id] = true elseif kind == "DISTANT" then ns.char.learned[id] = nil end
			if kind == "CURRENT" then here = id end
		end
	end
	if here then ns.char.scanned[ns.ContinentOf(here)] = true end
	ns.ReadCharacter()
	ns.Changed()
end)

-- OpenMap writes down the same list for each character. Where it has seen a flight master this addon hasn't (it was
-- installed first), its list is taken over, so there's no need to talk to one again. Its saved settings aren't part
-- of its API: if they ever change shape, nothing is taken
function ns.ReadOpenMap()
	local om = type(OpenMapCharDB) == "table" and OpenMapCharDB.worldmap
	if type(om) ~= "table" or om.flightsKnownV ~= 2 or type(om.flightsKnown) ~= "table" then return end
	local names, new = byName(), {}
	for name, on in pairs(om.flightsKnown) do
		local id = on == true and names[name]
		local c = id and ns.ContinentOf(id)
		if c and not ns.char.scanned[c] then ns.char.learned[id] = true new[c] = true end
	end
	for c in pairs(new) do ns.char.scanned[c] = true end
	if next(new) then ns.ReadCharacter() end
end

ns.On("UI_INFO_MESSAGE", function(_, message)
	if not ERR_NEWTAXIPATH or ns.Read(function() return message == ERR_NEWTAXIPATH end) ~= true then return end
	local x, y = ns.MyPlace()
	local id = x and R.SetHere(x, y, 8)
	if id and N[id].fp then
		ns.char.learned[id], ns.char.mine[id] = true, nil
		ns.ReadCharacter()
		ns.Changed()
	end
end)

ns.On("HEARTHSTONE_BOUND", function() ns.ReadCharacter() ns.Changed() end)
