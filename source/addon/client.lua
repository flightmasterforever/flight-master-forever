-- A stand-in for the parts of the WoW client the addon uses, for source/addon/game.py. Frames keep their size,
-- anchors and text and work out where they are, so a test can click them and Pictures() can list what's on screen.
-- Methods it doesn't have raise an error, so a misspelled one is caught. It can't tell what the real client does
-- with taint, templates or secret values: that needs the game.

SCREEN_W, SCREEN_H = 1920, 1080
NOW, ERRORS, CHAT, TIMERS, FRAMES = 1000, {}, {}, {}, {}
local function try(fn, ...) local ok, e = xpcall(fn, function(m) return tostring(m) .. "\n" .. debug.traceback("", 2) end, ...) if not ok then ERRORS[#ERRORS + 1] = e end end
local unpack = unpack
do local old = xpcall xpcall = function(f, h, ...) local a = { ... } return old(function() return f(unpack(a)) end, h) end end

strtrim = function(s) return (s:gsub("^%s+", ""):gsub("%s+$", "")) end
CURSOR = { 0, 0 }
GetCursorPosition = function() return CURSOR[1], CURSOR[2] end
C_AddOns = { GetAddOnMetadata = function() return "test" end }
GetTime = function() return NOW end
InCombatLockdown = function() return false end
CreateVector2D = function(x, y) return { x = x, y = y, GetXY = function(v) return v.x, v.y end } end
hooksecurefunc = function(t, k, fn) local old = t[k] t[k] = function(...) local r = { old(...) } fn(...) return unpack(r) end end
C_Timer = { After = function(d, fn) TIMERS[#TIMERS + 1] = { at = NOW + d, fn = fn } end,
	NewTicker = function(d, fn) local t = { at = NOW + d, fn = fn, every = d } t.Cancel = function() t.dead = true end TIMERS[#TIMERS + 1] = t return t end }

local FONT = { GameFontNormal = { 12, 1, .82, 0 }, GameFontHighlight = { 12, 1, 1, 1 }, GameFontNormalSmall = { 10, 1, .82, 0 }, GameFontHighlightSmall = { 10, 1, 1, 1 },
	GameFontNormalLarge = { 16, 1, .82, 0 }, GameFontDisable = { 12, .5, .5, .5 }, GameFontDisableSmall = { 10, .5, .5, .5 } }
local M = {}
M.__index = M
local serial = 0
local function New(kind, parent, name)
	serial = serial + 1
	local o = setmetatable({ kind = kind, parent = parent, shown = true, w = 0, h = 0, pts = {}, scripts = {}, events = {}, scale = 1, alpha = 1, n = serial,
		level = parent and (parent.level or 0) + 1 or 0 }, M)
	FRAMES[#FRAMES + 1] = o
	if name then _G[name] = o end
	return o
end
local TEMPLATES = { BackdropTemplate = 1, UIPanelButtonTemplate = 1 }
CreateFrame = function(kind, name, parent, template)
	assert(not template or template ~= "BackdropTemplate" and TEMPLATES[template], "template " .. tostring(template))
	local f = New(kind, parent, name)
	f.template = template
	if template ~= "BackdropTemplate" then f.SetBackdrop = false end
	return f
end

local PT = { TOPLEFT = { 0, 1 }, TOP = { .5, 1 }, TOPRIGHT = { 1, 1 }, LEFT = { 0, .5 }, CENTER = { .5, .5 }, RIGHT = { 1, .5 }, BOTTOMLEFT = { 0, 0 }, BOTTOM = { .5, 0 }, BOTTOMRIGHT = { 1, 0 } }
function M:GetEffectiveScale() return self.scale * (self.parent and self.parent:GetEffectiveScale() or 1) end
-- left, bottom, width, height on the screen
function M:Rect(depth)
	depth = (depth or 0) + 1
	assert(depth < 60, "anchors go in a circle")
	if self == UIParent then return 0, 0, SCREEN_W, SCREEN_H end
	if self.fixed then return unpack(self.fixed) end
	local s = self:GetEffectiveScale()
	local xs, ys = {}, {}
	for _, p in pairs(self.pts) do
		local l, b, w, h = p.rel:Rect(depth)
		local a, r = PT[p.p], PT[p.rp]
		xs[a[1]], ys[a[2]] = l + w * r[1] + p.x * s, b + h * r[2] + p.y * s
	end
	local function axis(t, size)
		if t[0] and t[1] then return t[0], t[1] - t[0] end
		if t[0] then return t[0], size elseif t[1] then return t[1] - size, size elseif t[.5] then return t[.5] - size / 2, size end
	end
	local l, w = axis(xs, self:Size("w") * s)
	local b, h = axis(ys, self:Size("h", w and w / s) * s)
	if not l or not b then return nil end
	return l, b, w, h
end
function M:Size(k, w)
	if self.kind == "FontString" then
		if k == "w" then return self.w > 0 and self.w or (MEASURE(self.str or "", self.font[1], 0)) end
		local _, h, n = MEASURE(self.str or "", self.font[1], self.nowrap and 0 or (self.w > 0 and self.w or w or 0))
		return h + (n - 1) * (self.spacing or 0)
	end
	return self[k]
end
function M:SetPoint(p, rel, rp, x, y)
	if type(rel) == "number" then rel, rp, x, y = nil, nil, rel, rp
	elseif type(rp) == "number" then rp, x, y = nil, rp, x end
	assert(PT[p] and (not rp or PT[rp]), "SetPoint " .. tostring(p))
	self.pts[p] = { p = p, rel = rel or self.parent, rp = rp or p, x = x or 0, y = y or 0 }
end
function M:GetPoint() for _, p in pairs(self.pts) do return p.p, p.rel, p.rp, p.x, p.y end end
function M:ClearAllPoints() self.pts = {} end
function M:SetAllPoints(o) o = o or self.parent self.pts = {} self:SetPoint("TOPLEFT", o) self:SetPoint("BOTTOMRIGHT", o) end
function M:SetSize(w, h) self.w, self.h = w, h self:Fire("OnSizeChanged") end
function M:SetWidth(w) assert(type(w) == "number") self.w = w end
function M:SetHeight(h) assert(type(h) == "number") self.h = h end
function M:GetWidth() local _, _, w = self:Rect() return (w or self.w) / self:GetEffectiveScale() end
function M:GetHeight() local _, _, _, h = self:Rect() return (h or self.h) / self:GetEffectiveScale() end
function M:GetLeft() return (self:Rect()) / self:GetEffectiveScale() end
function M:GetRight() local l, _, w = self:Rect() return (l + w) / self:GetEffectiveScale() end
function M:GetTop() local _, b, _, h = self:Rect() return (b + h) / self:GetEffectiveScale() end
function M:GetStringHeight() local w = self.w if w == 0 then local _, _, rw = self:Rect() w = (rw or 0) / self:GetEffectiveScale() end return self:Size("h", w) end
function M:Fire(s, ...) local fn = self.scripts[s] if fn then try(fn, self, ...) end end
function M:SetScript(s, fn) self.scripts[s] = fn end
function M:HookScript(s, fn) local old = self.scripts[s] self.scripts[s] = function(...) if old then old(...) end fn(...) end end
function M:RegisterEvent(e) self.events[e] = true end
function M:IsShown() return self.shown end
function M:IsVisible() return self.shown and (not self.parent or self.parent:IsVisible()) end
function M:Show() if not self.shown then self.shown = true self:Fire("OnShow") end end
function M:Hide() if self.shown then self.shown = false self:Fire("OnHide") end end
function M:SetShown(v) if v then self:Show() else self:Hide() end end
function M:SetFrameLevel(l) self.level = l end
function M:GetFrameLevel() return self.level end
function M:SetFrameStrata(s) self.strata = s end
function M:SetScale(s) assert(s > 0) self.scale = s end
function M:SetClipsChildren() end
function M:EnableMouse(v) self.mouse = v end
function M:SetOwner(o) self.owner, self.tip = o, {} end
function M:IsOwned(o) return self.owner == o end
function M:AddLine(t) self.tip = self.tip or {} self.tip[#self.tip + 1] = t end
function M:GetCenter() local l, b, w, h = self:Rect() if not l then return end local s = self:GetEffectiveScale() return (l + w / 2) / s, (b + h / 2) / s end
function M:SetMultiLine() end
function M:GetFrameStrata() return self.strata or (self.parent and self.parent:GetFrameStrata()) or "MEDIUM" end
function M:GetParent() return self.parent end
function M:GetObjectType() return self.kind end
function M:GetName() return self.name and type(self.name) == "string" and self.name or nil end
function M:UnregisterEvent(e) self.events[e] = nil end
-- (CURSOR in screen pixels, as Rect)
function M:IsMouseOver(t, b, l, r)
	local x, y, w, h = self:Rect()
	local s = self:GetEffectiveScale()
	return x and CURSOR[1] >= x + (l or 0) * s and CURSOR[1] <= x + w + (r or 0) * s and CURSOR[2] >= y + (b or 0) * s and CURSOR[2] <= y + h + (t or 0) * s
end
IsControlKeyDown = function() return KEY == "CTRL" end
IsShiftKeyDown = function() return KEY == "SHIFT" end
IsMouseButtonDown = function() return HELD end
IsAltKeyDown = function() return KEY == "ALT" end
GetMouseFoci = function() return { FOCI } end
function M:SetAlpha(a) self.alpha = a end
for _, k in ipairs({ "EnableMouseWheel", "RegisterForDrag", "SetClampedToScreen", "SetMovable", "StartMoving", "StopMovingOrSizing", "SetAutoFocus", "SetMaxLetters",
	"SetCursorPosition", "HighlightText", "SetJustifyV" }) do M[k] = function() end end
function M:SetEnabled(v) self.off = not v end
function M:SetScrollChild(c) self.child = c c.parent = self c:SetPoint("TOPLEFT", self, "TOPLEFT", 0, 0) end
function M:GetVerticalScroll() return self.vs or 0 end
function M:SetVerticalScroll(v) self.vs = v self.child:SetPoint("TOPLEFT", self, "TOPLEFT", 0, v) end
function M:SetBackdrop(b) self.bd = b end
function M:SetBackdropColor(...) assert(self.bd) self.bg = { ... } end
function M:SetBackdropBorderColor(...) self.bc = { ... } end
function M:CreateTexture(_, layer, _, sub) local t = New("Texture", self) t.layer, t.sub = layer or "ARTWORK", sub return t end
function M:CreateLine(_, layer, _, sub) local t = New("Line", self) t.layer, t.sub = layer, sub return t end
function M:CreateFontString(_, layer, font) local t = New("FontString", self) t.layer, t.font = layer, assert(FONT[font], font) return t end
-- (as in the game, a new picture or color turns the rounding to pixels on again)
function M:SetSnapToPixelGrid(v) self.exact = not v end
function M:SetTexelSnappingBias(v) self.bias = v end
function M:SetColorTexture(...) self.color = { ... } self.exact = false end
function M:SetTexCoord(l, r, t, b) self.coord = { l, r, t, b } self.exact = false end
function M:SetShadowOffset(x) self.flat = x == 0 end
function M:GetBottom() local _, b = self:Rect() return b / self:GetEffectiveScale() end
-- (a unit at scale 1 is a pixel here)
GetPhysicalScreenSize = function() return SCREEN_W, 768 end
function M:GetRect() local l, b, w, h = self:Rect() if not l then return end local s = self:GetEffectiveScale() return l / s, b / s, w / s, h / s end
function M:GetStringWidth() return (self:Size("w")) end
function M:SetHitRectInsets(...) self.hit = { ... } end
function M:SetDesaturated(v) self.grey = v end
function M:SetTexture(p) self.tex = p self.exact = false end
function M:SetVertexColor(...) self.color = { ... } self.exact = false end
function M:SetStartPoint(_, r, x, y) self.a = { r, x, y } end
function M:SetEndPoint(_, r, x, y) self.b = { r, x, y } end
function M:SetThickness(t) self.thick = t end
function M:SetFontObject(f) self.font = assert(FONT[f], f) end
function M:SetTextInsets(l) self.inset = l end
function M:SetText(t) self.str = t and tostring(t) or "" end
function M:GetText() return self.str or "" end
function M:SetTextColor(r, g, b) self.tc = { r, g, b } end
function M:SetJustifyH(j) self.just = j end
function M:SetSpacing(s) self.spacing = s end
function M:SetWordWrap(v) self.nowrap = not v end
function M:HasFocus() return FOCUS == self end
function M:SetFocus() if FOCUS then FOCUS:ClearFocus() end FOCUS = self self:Fire("OnEditFocusGained") end
function M:ClearFocus() if FOCUS == self then FOCUS = nil self:Fire("OnEditFocusLost") end end
function M:AddMessage(t) CHAT[#CHAT + 1] = t end

UIParent = New("Frame")
DEFAULT_CHAT_FRAME, GameTooltip = New("Frame", UIParent), New("Frame", UIParent)
GameTooltip.shown = false
SlashCmdList = {}

-- the world map: a window with a canvas in it
WorldMapFrame = New("Frame", UIParent)
WorldMapFrame:SetSize(1040, 766)
WorldMapFrame.shown = false
WorldMapFrame.ScrollContainer = New("Frame", WorldMapFrame)
WorldMapFrame.ScrollContainer:SetPoint("TOPLEFT", 0, -26)
WorldMapFrame.ScrollContainer:SetPoint("BOTTOMRIGHT", 0, 0)
CANVAS_SCALE = 0.5
WorldMapFrame.ScrollContainer.GetCanvasScale = function() return CANVAS_SCALE end
local canvas = New("Frame", WorldMapFrame.ScrollContainer)
canvas:SetScale(CANVAS_SCALE)
canvas:SetSize(1040 / CANVAS_SCALE, 740 / CANVAS_SCALE)
canvas:SetPoint("TOPLEFT")
WorldMapFrame.GetCanvas = function() return canvas end
WorldMapFrame.GetMapID = function() return 947 end
WorldMapFrame.OnMapChanged = function() end
ToggleWorldMap = function() WorldMapFrame:SetShown(not WorldMapFrame:IsShown()) end

-- the character
FACTION, PLACE, ON_TAXI, INN, SPELLS, ITEMS, COOLDOWN, TAXI = "Alliance", { 0, 0, 0 }, false, "Stormwind City", {}, { [6948] = 1 }, {}, {}
UnitPosition = function() if PLACE then return PLACE[1], PLACE[2], 0, PLACE[3] end end
UnitOnTaxi = function() return ON_TAXI end
UnitFactionGroup = function() return FACTION, FACTION end
UnitClass = function() return "Priest", "PRIEST", 5 end
GetBindLocation = function() return INN end
C_SpellBook = { IsSpellKnown = function(s) return SPELLS[s] or false end }
C_Item = { GetItemCount = function(i) return ITEMS[i] or 0 end }
C_Container = { GetItemCooldown = function(i) local c = COOLDOWN[i] if c then return c[1], c[2], 1 end return 0, 0, 1 end }
NumTaxiNodes = function() return #TAXI end
TaxiNodeName = function(i) return TAXI[i][1] end
TaxiNodeGetType = function(i) return TAXI[i][2] end
ERR_NEWTAXIPATH = "New flight path discovered!"
C_Map = {}
CreateVector2D = function(x, y) return { x, y } end
C_Map.GetMapPosFromWorldPos = function(c, v) local x, y = S.FromYards(c, v[1], v[2]) return 947, { GetXY = function() return x, y end } end

function Event(e, ...) for _, f in ipairs(FRAMES) do if f.events[e] then f:Fire("OnEvent", e, ...) end end end
function Wait(s)
	local stop = NOW + s
	while true do
		local t
		for _, x in ipairs(TIMERS) do if not x.dead and x.at <= stop and (not t or x.at < t.at) then t = x end end
		if not t then break end
		NOW = math.max(NOW, t.at)
		try(t.fn)
		if t.every then t.at = NOW + t.every else t.dead = true end
	end
	NOW = stop
	for _, f in ipairs(FRAMES) do if f.scripts.OnUpdate and f:IsVisible() then f:Fire("OnUpdate", 0.1) end end
end

-- the visible frame whose text (or a text on it) is this; clicking and typing
function Texts(o)
	local out = {}
	for _, t in ipairs(FRAMES) do
		if t.str and t.str ~= "" and t:IsVisible() then
			local p = t
			while p and p ~= o do p = p.parent end
			if p then out[#out + 1] = t.str end
		end
	end
	return table.concat(out, "\n")
end
-- a click at a frame's middle that the game gives to another frame (got)
function ClickAt(f, got)
	local l, b, w, h = f:Rect()
	CURSOR[1], CURSOR[2], FOCI = l + w / 2, b + h / 2, got
	Event("GLOBAL_MOUSE_DOWN", "LeftButton")
	Event("GLOBAL_MOUSE_UP", "LeftButton")
	if got == f then got:Fire("OnClick", "LeftButton") end
	Wait(0.05)
end
function Click(text)
	for i = #FRAMES, 1, -1 do
		local t = FRAMES[i]
		if t:IsVisible() and t.str and t.str:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):find(text, 1, true) then
			local o = t
			while o and not o.scripts.OnClick do o = o.parent end
			if o and not o.off then o:Fire("OnClick", "LeftButton") return end
		end
	end
	error("nothing to click: " .. text)
end

local STRATA = { MEDIUM = 1, HIGH = 2, DIALOG = 3 }
local LAYER = { BACKGROUND = 1, BORDER = 2, ARTWORK = 3, OVERLAY = 4, HIGHLIGHT = 5 }
-- everything on screen, back to front
function Pictures(emit)
	local all = {}
	for _, o in ipairs(FRAMES) do
		if o:IsVisible() and o.layer ~= "HIGHLIGHT" and o ~= UIParent then
			local f, p, strata, clip, alpha = o.layer and o.parent or o, o, nil, nil, 1
			while p do strata = strata or p.strata if p.kind == "ScrollFrame" or p == WorldMapFrame.ScrollContainer then clip = clip or p end alpha = alpha * p.alpha p = p.parent end
			all[#all + 1] = { o = o, clip = clip, alpha = alpha, key = (STRATA[strata or "MEDIUM"] * 1e10) + f.level * 1e6 + (o.layer and LAYER[o.layer] or 0) * 1e5 + (o.sub or 0) * 5e4 + o.n * 1e-3 + (o.kind == "Line" and 0 or 0) }
		end
	end
	table.sort(all, function(a, b) return a.key < b.key end)
	for _, e in ipairs(all) do
		local o = e.o
		local s = o:GetEffectiveScale()
		local cl, cb, cw, ch
		if e.clip then cl, cb, cw, ch = e.clip:Rect() end
		if o.kind == "Line" then
			local l, b, w, h = o.a[1]:Rect()
			emit("line", e.alpha, cl, cb, cw, ch, l + o.a[2] * s, b + h + o.a[3] * s, l + o.b[2] * s, b + h + o.b[3] * s, o.color, o.thick * s)
		else
			local l, b, w, h = o:Rect()
			if l then emit(o.kind, e.alpha, cl, cb, cw, ch, l, b, w, h, o, s) end
		end
	end
end
