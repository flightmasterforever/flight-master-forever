"""The addon in a stand-in for the WoW client (client.lua): a planning session and a trip from start to finish.

    python game.py [folder for pictures]        (needs lupa and pillow; pictures need playwright too)

Set OPENMAP to a copy of OpenMap's repository to run against its real API file. Exit code 1 on any error. It can't
stand in for a check in the game itself: templates, fonts, taint and secret values are the client's own.
"""
import base64, html, io, os, pathlib, re, sys
import lupa.lua51 as lupa
from PIL import Image, ImageFont
here = pathlib.Path(__file__).resolve().parent
addon = here.parent.parent / "addon" / "FlightMasterForever"
FONTFILE = os.environ.get("FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
fonts = {}

def runs(text):
    """Colored pieces of a game text: (color or None, text or icon name)."""
    out, color = [], None
    for m in re.finditer(r"\|c([0-9a-fA-F]{8})|\|r|\|T([^:|]+):(\d+)[^|]*\|t|([^|]+)", text):
        if m[1]: color = "#" + m[1][2:]
        elif m[2]: out.append((color, m[2], int(m[3])))
        elif m[4]: out.append((color, m[4], 0))
        else: color = None
    return out

def lines(text, size, width):
    f = fonts.setdefault(size, ImageFont.truetype(FONTFILE, round(size * 10)))
    out = [[]]; x = 0; widest = 0
    for color, t, icon in runs(text):
        for w in [t] if icon else re.findall(r"\n|[^\s]+\s*|\s+", t):
            if w == "\n": out.append([]); x = 0; continue
            need = (icon + 1) if icon else f.getlength(w.rstrip("\n ")) / 10; full = need if icon else f.getlength(w.rstrip("\n")) / 10
            if width and x and x + need > width + .5: out.append([]); x = 0
            out[-1].append((color, w.rstrip("\n"), icon)); widest = max(widest, x + need); x += full
            if not icon and w.endswith("\n"): out.append([]); x = 0
    return out, widest

def measure(text, size, width):
    ls, w = lines(text, size, width)
    return w + .5, len(ls) * size * 1.2, len(ls)

L = lupa.LuaRuntime(unpack_returned_tuples=True)
G = L.globals(); G.MEASURE = measure
L.execute((here / "client.lua").read_text(encoding="utf-8"))
load = L.eval("function(src, name, addon, ns) return assert(loadstring(src, '@' .. name))(addon, ns) end")

# the view on the map: the website's x, y at the window's left, top, and how many units it is across
VIEW = (480.0, 526.0, 2080.0)
G.VIEW = L.table(*VIEW)
OM = os.environ.get("OPENMAP")
L.execute("""
  -- a stitched world 0..1 over the view, the game's yards turned into it by the fit in Data.lua
  local function uv(c, n, w) local k = ns.Data.yards[c] if not k then return end
    return ((k[3] - w) / k[4] - VIEW[1]) / VIEW[3], ((k[1] - n) / k[2] - VIEW[2]) / (VIEW[3] * 740 / 1040) end
  ns = {}
  S = { artTop = 50, Rect = function() return 0, 1, 0, 1 end, IsBuilt = function() return true end, FromYards = uv, ChainAt = function() return { 947 } end }
  mod = { IsStitched = function() return true end, ViewNow = function() return .5, .5, ZOOM end, Glide = function(...) GLIDE = { ... } end, HostMap = function() return 947 end,
    FromWorld = function(_, u, v) return u, v end, ToWorld = function(_, x, y) return x, y end }
  TOGGLES, ZOOM = {}, 1
""")
if OM:
    L.execute("""geterrorhandler = function() return function(e) ERRORS[#ERRORS + 1] = tostring(e) end end
      securecallfunction = function(f, ...) return f(...) end tremove, tinsert = table.remove, table.insert
      omns = { MapStitch = S, L = { ["Other addons"] = "Other addons" }, Safe = { IsSecret = function() return false end }, GetModule = function() return mod end }""")
    root = pathlib.Path(OM) / "OpenMap"
    for f in ("Libs/LibStub/LibStub.lua", "Libs/CallbackHandler-1.0/CallbackHandler-1.0.lua", "API.lua"):
        load((root / f).read_text(encoding="utf-8"), f, "OpenMap", G.omns)
    L.execute("mod.RefreshPanel = function() TOGGLES = mod.ExtraMenuRows(function(label, id, icon, get, set) return { label = label, get = get, set = set } end) end")
else:
    L.execute("""OpenMapAPI = { major = 1, version = 7, IsStitched = mod.IsStitched, CanvasFromWorldPos = function(c, n, w) return S.FromYards(c, n, w) end, ArtTopLevel = function() return 50 end,
      WorldFromMap = mod.ToWorld, ShowWorld = mod.Glide, GetView = mod.ViewNow, RegisterCallback = function() end, RegisterMenuToggle = function(_, t) TOGGLES = { {}, t } end, RefreshMenuToggles = function() end }""")

for line in (addon / "FlightMasterForever.toc").read_text(encoding="utf-8").splitlines():
    if line.strip() and not line.startswith("#"): load((addon / line.strip()).read_text(encoding="utf-8"), line.strip(), "FlightMasterForever", G.ns)

def check(what, ok):
    print("ok " if ok else "BAD", what)
    if not ok: check.bad = True
check.bad = False
do, ev = L.execute, L.eval
def tell(kind, e, trace):
    for x in list(ev("ERRORS").values())[:4]: print("ERROR", x)
    sys.__excepthook__(kind, e, trace)
sys.excepthook = tell
plain = lambda t: re.sub(r"\|c[0-9a-fA-F]{8}|\|r", "", t)
panel = lambda: plain(ev("Texts(FlightMasterForeverPanel)"))
trip = lambda: plain(ev("FlightMasterForeverTrip and FlightMasterForeverTrip:IsVisible() and Texts(FlightMasterForeverTrip) or ''"))
at = lambda n: do(f"local o = ns.Router.N[{n}] PLACE = {{ select(2, ns.Router.World(o.x, o.y)) }} PLACE[3] = ns.ContinentOf({n})")

SHOTS, pngs = [], {}
def shot(name):
    if len(sys.argv) < 2: return
    rgb = lambda c, a=1: "rgba(%d,%d,%d,%.3f)" % (c[1] * 255, c[2] * 255, c[3] * 255, (c[4] if c[4] is not None else 1) * a)
    out = []
    folder = pathlib.Path(sys.argv[1]); folder.mkdir(parents=True, exist_ok=True)
    def emit(kind, alpha, cl, cb, cw, ch, l, b, w, h, o, s):
        clip = f"clip-path:polygon({cl}px {1080-cb-ch}px,{cl+cw}px {1080-cb-ch}px,{cl+cw}px {1080-cb}px,{cl}px {1080-cb}px);" if cl is not None else ""
        wrap = lambda x: out.append(f'<div style="position:absolute;inset:0;opacity:{alpha};{clip}">{x}</div>')
        if kind == "line":
            wrap(f'<svg width=1920 height=1080 style="position:absolute"><line x1={l} y1={1080-b} x2={w} y2={1080-h} stroke="{rgb(o)}" stroke-width={s} stroke-linecap=butt /></svg>'); return
        box = f"position:absolute;left:{l}px;top:{1080-b-h}px;width:{w}px;height:{h}px;box-sizing:border-box;"
        if o.n == ev("WorldMapFrame.n"): wrap(f'<div style="{box}border:2px solid #6d675c;background:#2a2722;color:#ffd100;text-align:center;font:14px/24px F">OpenMap</div>'); return
        if o.n == ev("WorldMapFrame.ScrollContainer.n"): wrap(f'<div style="{box}background:url(map.png) 0 0/100% 100%"></div>'); return
        if kind == "Texture":
            if o.tex and "Taxi-Icon" in o.tex: wrap(f'<div style="{box}transform:scale(.62);background:{"#888" if o.grey else "#3fbf3f"};border:2px solid #111;border-radius:50%"></div>'); return
            art = o.tex and re.search(r"Art.(\w+)$", o.tex)
            if art:
                if art[1] not in pngs:
                    png = io.BytesIO(); Image.open(addon / "Art" / f"{art[1]}.tga").save(png, "PNG")
                    pngs[art[1]] = "data:image/png;base64," + base64.b64encode(png.getvalue()).decode()
                wrap(f'<div style="{box}background:{rgb(o.color)};-webkit-mask:url({pngs[art[1]]}) {"100%" if o.coord and o.coord[1] else "0"} {"100%" if o.coord and o.coord[3] else "0"}/{"200% 200%" if art[1] == "Disc" else "100% 100%"}"></div>'); return
            stock = o.tex and next((v for k, v in {"INV_Misc_Rune": "hearthstone", "PVP-Alliance": "crest-alliance", "PVP-Horde": "crest-horde"}.items() if k in o.tex), None)
            if stock: wrap(f'<img style="{box}object-fit:contain" src="file://{here.parent.parent}/docs/icons/{stock}.png">'); return
            half = o.coord and o.tex and "Portrait" in o.tex and (o.coord[1] or 0, o.coord[2] or 1)
            if half and half != (0, 1): wrap(f'<div style="{box}background:{rgb(o.color)};border-radius:{f"{w}px 0 0 {w}px" if half[0] == 0 else f"0 {w}px {w}px 0"}"></div>'); return
            if o.color: wrap(f'<div style="{box}background:{rgb(o.color)};{"border-radius:50%" if o.tex and "Portrait" in o.tex else ""}"></div>')
            return
        size = o.font[1] * s if o.font else 12 * s
        def text(t, width, just, color):
            ls, _ = lines(t, size / s, 0 if o.nowrap else width / s)
            return "".join(f'<div style="white-space:pre;text-align:{(just or "LEFT").lower()};color:{color};height:{size*1.2+(o.spacing or 0)*s}px">' + "".join(
                f'<span style="display:inline-block;width:{i*s*.8}px;height:{i*s*.8}px;border-radius:50%;margin-left:2px;background:{dict(Gold="#e8b923",Silver="#c0c4c8",Copper="#b8692e")[re.search("UI-([A-Z][a-z]+)Icon", x)[1]]}"></span>' if i else f'<span style="{"color:"+c if c else ""}">{html.escape(x)}</span>' for c, x, i in ln) + "</div>" for ln in ls)
        if kind == "FontString":
            c = o.tc or L.table(o.font[2], o.font[3], o.font[4])
            wrap(f'<div style="{box}overflow:visible;font:{size}px/{size*1.2}px F;{"" if o.flat else "text-shadow:1px 1px 0 #000"}">{text(o.str or "", w, o.just, rgb(c))}</div>'); return
        if o.bd and o.bg: wrap(f'<div style="{box}background:{rgb(o.bg)};border:1px solid {rgb(o.bc)};border-radius:5px"></div>')
        if o.template == "UIPanelButtonTemplate": wrap(f'<div style="{box}background:{"#4a4642" if o.off else "linear-gradient(#8e1a12,#560a06)"};border:1px solid #c29a4a;border-radius:4px;color:{"#999" if o.off else "#ffd100"};text-align:center;font:{12*s}px/{h-3}px F">{o.str or ""}</div>')
        if o.template == "UIPanelCloseButton": wrap(f'<div style="{box}background:#8e1a12;border:1px solid #d9a63a;border-radius:3px;color:#ffd977;text-align:center;font:bold 13px/20px F">x</div>')
        if kind == "EditBox": wrap(f'<div style="{box}padding-left:{o.inset}px;font:{size}px/{h}px F;color:#fff;white-space:pre">{html.escape(o.str or "")}</div>')
    ev("Pictures")(emit)
    (folder / f"{name}.html").write_text(f'<!doctype html><meta charset=utf-8><style>@font-face{{font-family:F;src:url(file://{FONTFILE})}}body{{margin:0;width:1920px;height:1080px;position:relative;overflow:hidden;background:#2b3226 url(ground.jpg) center/2400px}}</style><body>{"".join(out)}', encoding="utf-8")
    SHOTS.append(folder / f"{name}.html")

# ---- a new character's first look ----
do('WorldMapFrame:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 500, -130)')
do('Event("ADDON_LOADED", "FlightMasterForever")'); at(5); do('Event("PLAYER_LOGIN")')
check("OpenMap's menu has the planner's switch", ev("#TOGGLES") == 2)
do("ToggleWorldMap() Wait(1)")
t = panel()
check("starts from where the player is", "Where I am (Lakeshire)" in t)
check("asks for a destination", "Where to?" in t and "Start trip" not in t)
check("offers places to go, with the time to each", "QUICK PICKS" in t and "Ready\nStormwind\nYour inn, by hearthstone" in t and re.search(r"Ironforge\nDun Morogh", t) and len(re.findall(r"^\d+ min$|^<1 min$", t, re.M)) >= 2)
check("says how flights are learned", "Open any flight master's map once" in t)
check("knows the hearthstone", "Stormwind, ready" in t)
shot("1-first-look")

# ---- picking a destination by typing (the hearthstone used 10 minutes ago) ----
do("COOLDOWN[6948] = { NOW - 600, 3600 } ns.Panel.Plan(nil, nil)"); check("sees the hearthstone's cooldown", "ready in 50 min" in panel() and ev("ns.Router.C.cool.Hearthstone"))
do('for _, f in ipairs(FRAMES) do if f.kind == "EditBox" and f.label.str == "TO" then TO = f end if f.kind == "EditBox" and f.label.str == "FROM" then FROM = f end end')
do('TO:SetFocus() TO:SetText("gadg") TO:Fire("OnTextChanged", true) Wait(0.05)')
check("typing finds Gadgetzan", "Gadgetzan" in panel()); shot("2-typing")
do('Click("Gadgetzan, Tanaris") Wait(1)')
t = panel(); print("   ", t.replace("\n", " | "))
check("plans the website's route, 13 min by Booty Bay and Ratchet", "via Booty Bay, Ratchet" in t and "13 min" in t and "Boat to Ratchet" in t)
check("offers the cheaper one", "Cheaper" in t and "saves 16" in t and "15 min" in t)
check("moves OpenMap to the route", ev("GLIDE ~= nil"))
check("remembers it for the empty planner", ev("ns.char.recent[1]") == 39)
check("draws the route", ev("(function() local n = 0 for _, f in ipairs(FRAMES) do if f.kind == 'Line' and f:IsVisible() then n = n + 1 end end return n end)()") > 100)
shot("3-route")
for q, name in (("vc", "The Deadmines"), ("stv", "Booty Bay"), ("brd", "Blackrock Depths"), ("if", "Ironforge"), ("light's hope", "Light's Hope Chapel")):
    check(f"'{q}' finds {name}", any(o.name == name for o in list(ev("ns.Panel.Find")(q).values())[:2]))

# ---- learned flights and the hearthstone ----
do('TAXI = { { "Lakeshire, Redridge", "CURRENT" }, { "Stormwind, Elwynn", "REACHABLE" }, { "Ironforge, Dun Morogh", "REACHABLE" }, { "Darkshire, Duskwood", "DISTANT" } } Event("TAXIMAP_OPENED") Wait(1)')
t = panel()
check("counts the learned flights", "3 of 35 flights" in t and "Open a flight master in Kalimdor" in t)
check("no longer flies to a point that isn't learned", "Fly to Booty Bay" not in t and "Fly to Darkshire" not in t); print("   ", t.replace("\n", " | "))
shot("4-few-flights")
do('PLACE = nil ns.Panel.Draw()'); check("says so when the game hides the position", "doesn't say where you are" in panel()); at(5)
at(12); do('Event("UI_INFO_MESSAGE", 1, ERR_NEWTAXIPATH) Wait(1)'); check("a newly learned flight counts at once", ev("ns.char.learned[12]") is True); at(5)
do('INN = "Some Far Inn" Event("HEARTHSTONE_BOUND")'); check("asks about an inn it can't place", "Set your inn with the gear" in panel())
check("only the gear opens the settings", not ev("pcall(Click, 'Set your inn with the gear')") or "Its town" not in panel()); do("for _, f in ipairs(FRAMES) do if f.icon and f.icon.tex and f.icon.tex:find('Gear') then f:Fire('OnClick', 'LeftButton') end end Wait(1)"); check("on the gear's page", "Some Far Inn (click to say where that is)" in panel() and "Its town" in panel()); shot("11-settings")
do('ns.SetInn(2)'); check("and remembers the answer", "Stormwind, ready" in panel()); do("Click('Done') Wait(1)")
do("""ns.char.learned, ns.char.scanned = {}, { [1] = true }
  OpenMapCharDB = { worldmap = { flightsKnownV = 2, flightsKnown = { ["Lakeshire, Redridge"] = true, ["Booty Bay, Stranglethorn"] = true, ["Gadgetzan, Tanaris"] = true } } } ns.ReadOpenMap()""")
check("takes over the flights OpenMap saw, only where it saw none itself", ev("ns.char.learned[5] and ns.char.learned[19] and ns.char.scanned[0] and not ns.char.learned[39] and not ns.char.learned[18]") is True)
do("OpenMapCharDB = { worldmap = 'something else' } ns.ReadOpenMap()")
do('INN = "Stormwind City" SlashCmdList.FLIGHTMASTERFOREVER("forget") Wait(1)')

# ---- places on the map ----
do('ns.Panel.Plan(nil, nil) Wait(1)')
pin = """(function(name, fac) for _, f in ipairs(FRAMES) do if f.kind == "Button" and f.back and f:IsVisible() then
  for id, o in pairs(ns.Router.N) do if o.name == name and o.f[fac or "A"] then local x, y = f:Rect() if PINOF(f) == id then return f end end end end end end)"""
do("""function PINOF(f) local l, b, w, h = f:Rect() local best, bd
  for id, o in pairs(ns.Router.N) do if id ~= ns.Router.HERE and o.f[ns.Router.C.fac] then local c, n, w2 = ns.Router.World(o.x, o.y) if c then local u, v = S.FromYards(c, n, w2) local cl, cb, cw, ch = WorldMapFrame.ScrollContainer:Rect()
    local d = math.abs(cl + u * cw - l - w / 2) + math.abs(cb + ch - v * ch - b - h / 2) if not bd or d < bd then best, bd = id, d end end end end return best, bd end""")
pinned = lambda: {G.ns.Router.N[ev("PINOF")(f)[0]].name for f in ev("(function() local t = {} for _, f in ipairs(FRAMES) do if f.back and f.kind == 'Button' and f:IsVisible() then t[#t + 1] = f end end return t end)()").values()}
# (OpenMap's own icon on a place, which gets the click)
do("function THEIRS(p) local b = CreateFrame('Button', nil, WorldMapFrame.ScrollContainer) b:SetSize(22, 22) b:SetPoint('CENTER', p, 'CENTER', 0, 0) return b end")
click = lambda name: do("ICON = THEIRS((%s)([[%s]])) ClickAt(ICON, ICON)" % (pin, name))
unseen = lambda: ev("(function() for _, f in ipairs(FRAMES) do if f.back and f.kind == 'Button' and f:IsVisible() and (f.alpha > 0 or f.mouse) then return false end end return true end)()")
card = lambda: plain(ev("FlightMasterForeverPlace and FlightMasterForeverPlace:IsVisible() and Texts(FlightMasterForeverPlace) or ''"))
names = pinned(); check("only flight points are on the map", {"Lakeshire", "Booty Bay"} <= names and all(any(o.name == n and o.fp for o in G.ns.Router.order.values()) for n in names))
check("OpenMap's icons stay as they are: nothing of ours is drawn on them or takes the mouse", unseen())
check("each icon is on its place", max(ev("PINOF")(f)[1] for f in ev("(function() local t = {} for _, f in ipairs(FRAMES) do if f.back and f.kind == 'Button' and f:IsVisible() then t[#t + 1] = f end end return t end)()").values()) < 1)
click("Booty Bay"); t = card(); print("   ", t.replace("\n", " | "))
check("a click shows the place and its direct flights", "Stranglethorn, flight point" in t and "Darkshire" in t and "direct flights" in t and "Also 1 boat from here" in t); shot("7-place")
do('Click("Go here") Wait(1)'); check("Go here plans the trip", "Boat" not in panel().split("Fastest")[0] and "Fly to Booty Bay" in panel() and card() == "")
click("Gadgetzan"); do('Click("Start here") Wait(1)'); check("Start here sets the start", "Gadgetzan | FROM" in panel().replace("\n", " | "))
do('TO:SetFocus() Wait(1)'); names = pinned(); check("filling in a box shows the dungeons too, but no towns", "The Deadmines" in names and all(any(o.name == n and (o.fp or o.inst) for o in G.ns.Router.order.values()) for n in names) and "Goldshire" not in names)
click("The Deadmines"); do("Wait(1)"); check("and a click fills it in", "The Deadmines | TO" in panel().replace("\n", " | ") and "The Deadmines" not in pinned())
do("ns.Panel.Settings(true)"); check("the gear's page has the switch for that", "Click OpenMap's flight masters: on" in panel()); do('Click("Click OpenMap") Wait(1)'); check("its clicks can be left to OpenMap", not pinned() and "flight masters: off" in panel()); do('Click("Click OpenMap") Wait(1) ns.Panel.Settings(false)')

# ---- class teleports and engineering ----
do("""SPELLS[3561], ITEMS[18986], COOLDOWN[18986] = true, 1, { NOW - 600, 14400 } ns.Panel.Settings(true) ns.Panel.Plan(39, 2) ns.Panel.Settings(true)""")
t = panel(); check("the gear's page lists the teleports it found", "Stormwind, Ultrasafe Transporter: Gadgetzan (on cooldown)" in t); shot("13-teleports")
do("ns.Panel.Settings(false)"); t = panel(); check("a mage's teleport is part of the route", "Teleport: Stormwind" in t and "10 sec cast" in t)
do("SPELLS[3561], ITEMS[18986], COOLDOWN[18986] = nil, nil, nil ns.Panel.Plan(5, 39)")

# ---- small towns, and the planner closed ----
do("ns.Panel.Plan(5, nil) Wait(1)"); t = panel(); check("the empty planner lists the last places", "RECENT" in t and "The Deadmines" in t); shot("12-recent")
do("Click('Gadgetzan') Wait(1)"); check("a click on one plans the trip", "Gadgetzan | TO" in panel().replace("\n", " | ") and "Start trip" in panel())
do("ns.Panel.Plan(nil, nil) ns.Panel.Swap() Wait(1)"); check("swapping an empty planner does nothing", "Where I am" in panel() and "Where to?" in panel())
check("small towns aren't offered, cities are", not any(o.name == "Goldshire" for o in ev("function(q) return ns.Panel.Find(q, ns.Panel.Major) end")("goldshire").values())
      and all(any(o.name == n for o in ev("function(q) return ns.Panel.Find(q, ns.Panel.Major) end")(n).values()) for n in ("Darnassus", "Stormwind", "Ironforge", "The Deadmines")))
do("ns.Panel.Set(false) Wait(1)"); click("Booty Bay"); check("planner closed: a click still opens the card", "Go here" in card())
take = lambda got="ICON": (do("FlightMasterForeverPlace:Hide() ICON = THEIRS((%s)('Booty Bay')) ClickAt(ICON, %s)" % (pin, got)), card())[1]
do("KEY = 'CTRL'"); check("a Ctrl-click is left to OpenMap", take() == ""); do("KEY = nil")
check("a click on a window over the map is left alone", take("UIParent") == "")
check("and so is one on the map itself, or on an icon that isn't on the place", take("WorldMapFrame:GetCanvas()") == "" and take("(function() ICON:SetPoint('CENTER', WorldMapFrame.ScrollContainer, 'CENTER', 0, 0) return ICON end)()") == "")
do("GameTooltip:SetOwner(ICON) ICON = THEIRS((%s)('Booty Bay')) FOCI = ICON GameTooltip:SetOwner(ICON) GameTooltip:Show() Wait(1) Wait(1)" % pin); check("OpenMap's tooltip gets one line of ours", ev("#GameTooltip.tip") == 1 and "start or end a trip" in ev("GameTooltip.tip[1]"))
take(); do("SlashCmdList.FLIGHTMASTERFOREVER('debug')"); t = ev("Texts(FlightMasterForeverReport)"); print("   ", t.replace("\n", " | "))
check("/fmf debug reports the click", "Booty Bay, taken" in t); do("FlightMasterForeverReport:Hide()")
do("mod.IsStitched = function() return false end OpenMapAPI.IsStitched = mod.IsStitched ns.MapLayer.Place(true) ns.Panel.Label()")
check("on the game's own map the icons are ours", not unseen() and "Booty Bay" in pinned()); do("FlightMasterForeverPlace:Hide() local p = (%s)('Booty Bay') ClickAt(p, p)" % pin); check("and take their own clicks", "Go here" in card())
do("mod.IsStitched = function() return true end OpenMapAPI.IsStitched = mod.IsStitched ns.MapLayer.Place(true)")
do('Click("Go here") Wait(1)'); check("Go here opens the planner with it", "Booty Bay | TO" in panel().replace("\n", " | "));

# ---- not learned ----
do('ns.Panel.Plan(5, 40 - 1) Wait(1) Click("Haven\'t learned one of these?") Wait(1)'); t = panel(); check("lists the flight points the route needs", "Darkshire" in t and "Not learned?" in t and "Done" in t); shot("8-not-learned")
do("""for _, f in ipairs(FRAMES) do if f.id == 12 and f.name and f:IsVisible() then f:Fire("OnClick") break end end Wait(1)""")
t = panel(); check("Not learned? leaves it out and plans again", "Not learned: Darkshire" in t and "Darkshire" not in t.split("Fastest")[1] and "Fly to Darkshire" not in t and ev("ns.char.mine[12]") is False); shot("9-left-out")
do("Click('Done') Click('Darkshire') Wait(1)"); check("and Undo puts it back", "Not learned: Darkshire" not in panel() and ev("ns.char.mine[12]") is None)
click("Darkshire"); do('Click("I haven\'t learned this one") Wait(1)'); check("the place's card does the same", "Not learned. I have this one" in card())
do('TAXI = { { "Lakeshire, Redridge", "CURRENT" }, { "Darkshire, Duskwood", "REACHABLE" } } Event("TAXIMAP_OPENED") Wait(1)'); check("the flight master's list has the last word", ev("ns.char.mine[12]") is None and ev("ns.char.learned[12]") is True and "I haven't learned this one" in card())
do('SlashCmdList.FLIGHTMASTERFOREVER("forget") Wait(1)')

# ---- swap and order ----
rows = lambda: [x.str for x in ev("(function() local t = {} for _, f in ipairs(FRAMES) do if f.kind == 'EditBox' and f:IsVisible() then t[#t + 1] = f end end table.sort(t, function(a, b) return a:GetTop() > b:GetTop() end) return t end)()").values()]
do('ns.Panel.Plan(5, 39, { 2, 6 }) Wait(1)'); check("the trip's order", rows() == ["Lakeshire", "Stormwind", "Ironforge", "Gadgetzan"])
do("ns.Panel.Swap() Wait(1)"); check("swapping turns the whole trip around", rows() == ["Gadgetzan", "Ironforge", "Stormwind", "Lakeshire"])
do("""function Drag(name, by) for _, f in ipairs(FRAMES) do if f.scripts.OnMouseDown and f.parent and f.parent.kind == "EditBox" and f:IsVisible() and f.parent.str == name then
  local _, b, _, h = f:Rect() CURSOR[2], HELD = b + h / 2, true f:Fire("OnMouseDown", "LeftButton") Wait(0.1) CURSOR[2] = CURSOR[2] + by Wait(0.1) MOVED = f.parent:GetTop() HELD = false f:Fire("OnMouseUp", "LeftButton") Wait(1) return end end error("no box " .. name) end
  Drag("Lakeshire", 1)""")
check("a click on a box types in it", ev("TO:HasFocus()")); do("TO:ClearFocus() Wait(1) local t = TO:GetTop() Drag('Lakeshire', 72) UP = MOVED - t")
check("a dragged box follows the mouse", abs(ev("UP") - 72) < 1)
check("dragging a box moves it", rows() == ["Gadgetzan", "Lakeshire", "Ironforge", "Stormwind"]); shot("10-order")
do("ns.Panel.Plan(nil, 39) Wait(1) ns.Panel.Swap() Wait(1)"); check("swapping where I am makes it the nearest place", rows() == ["Gadgetzan", "Lakeshire"])

# ---- notes on the steps ----
def notes(fac, a, b):
    for r in ev("function(a, b) return ns.Router.Solve(a, b) end")(a, b).values():
        for i in r.legs: yield plain(ev("function(l, i) local a, b = ns.StepText(l, i, true) return a .. ' / ' .. b end")(r.legs, i))
ids = [i for i in ev("ns.Router.N") if ev("function(i) local o = ns.Router.N[i] return o.fp and o.f.A and not o.druid end")(i)]
all_notes = [n for a in ids[::3] for b in ids[::4] if a != b for n in notes("A", a, b)]
for what, ok in (("a new flight", any(", new flight" in n for n in all_notes)), ("the one-way loop", any("one-way loop" in n for n in notes("A", 14, 26))), ("every stop", any(n.count(",") > 2 for n in all_notes) and not any(re.search(r"\+\d+ more", n) for n in all_notes))): check("notes " + what, ok)
do("ns.Panel.Plan(nil, 39) Wait(1)")

# ---- a trip, start to finish ----
do('Click("Start trip") Wait(1)'); check("the panel says a trip is under way", "on your way to Gadgetzan" in panel()); do('ToggleWorldMap() Wait(1)')
check("the trip can be saved with the character", ev("""(function(t) local on = {} local function ok(v) local k = type(v) if k == "table" then if on[v] then return false end on[v] = true
  for a, b in pairs(v) do if not ok(a) or not ok(b) then return false end end on[v] = nil return true end return k == "string" or k == "number" or k == "boolean" end return ok(ns.char.trip) end)()"""))
t = trip(); print("   ", t.replace("\n", " | "))
check("the trip list shows with the map closed", "To Gadgetzan" in t and "13 min left" in t and "choose Booty Bay" in t)
do("ON_TAXI = true Wait(61)"); t = trip(); check("counts the flight down", "Flying, 3 min left" in t and "12 min left" in t)
at(19); do("Wait(2)"); check("a flight over the place isn't an arrival", "Flying" in trip())
do("ON_TAXI = false Wait(2)"); t = trip(); check("landing moves on to the boat", "Board the boat at Booty Bay" in t and "Done" in t and "9 min left" in t); shot("5-trip")
save = ev("ns.char.trip.step"); do("ns.Trip.Restore()"); check("a reload keeps the trip", save == 2 and "Board the boat" in trip())
at(80); do("Wait(2)"); check("the boat's arrival moves on to the flight", "choose Gadgetzan" in trip())
do("ns.db.tripAt = { 'TOPRIGHT', 'TOPLEFT', 900, -300 } ns.Trip.Place() ToggleWorldMap() Wait(1)"); check("the trip list makes way for a map over it", ev("FlightMasterForeverTrip.alpha") == 0)
do("ns.db.tripAt = nil ns.Trip.Place() ns.Trip.Cover()"); check("not for one beside it", ev("FlightMasterForeverTrip.alpha") == 1); do("ToggleWorldMap()")
at(39); do("Wait(2)"); check("arriving ends the trip", trip() == "" and "reached Gadgetzan" in ev("CHAT[#CHAT]"))

at(5); do("FACTION = 'Alliance' ns.Trip.Start(ns.Router.Solve(5, 5, { 19 })[1] or error('no way back'), 5, { 19 }) Wait(3)")
check("a trip there and back doesn't end where it starts", "To Lakeshire" in trip() and "choose Booty Bay" in trip()); do("ns.Trip.Stop()")

# ---- from the middle of nowhere, with a stop, a full-screen map, and the panel closed ----
do("ToggleWorldMap() local o = ns.Router.N[4] local c, n, w = ns.Router.World(o.x + 12, o.y - 9) PLACE = { n, w, c } FROM:Pick({ here = true }) TO:Pick(ns.Router.N[-203]) Wait(1)")
t = panel(); check("starts with a run from open country", "Run to" in t and "Where I am" in t); print("   ", t.replace("\n", " | "))
do("ns.Panel.Plan(2, 23, {}) FACTION = 'Horde'"); do("ns.Panel.Plan(11, 40, { 20 }) Wait(1)"); t = panel(); check("a trip with a stop, for the Horde", "Stops at Grom'gol" in t and "Zeppelin" in t); shot("6-stop-horde")
do('WorldMapFrame:ClearAllPoints() WorldMapFrame:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 0, 0) WorldMapFrame:SetSize(1920, 1080) Wait(1)')
check("stays on screen beside a full-screen map", ev("FlightMasterForeverPanel:GetLeft() >= 0 and FlightMasterForeverPanel:GetRight() <= SCREEN_W"))
do("TOGGLES[2].set(false)"); check("OpenMap's switch closes it", not ev("FlightMasterForeverPanel:IsVisible()"))
tabbed = lambda: ev("(function() for _, f in ipairs(FRAMES) do if f.str == 'Flight Master' and f:IsVisible() then return true end end return false end)()")
do("OpenMapDB = { worldmap = { favorites = { 'find', 'ext.FlightMasterForever.planner' } } } Wait(1) Wait(1) Wait(1) Wait(1)"); check("one button: ours goes while OpenMap has the planner's", not tabbed())
do("OpenMapDB.worldmap.mapButtons = false Wait(1) Wait(1) Wait(1) Wait(1)"); check("and is back when OpenMap's buttons are off", tabbed())
do("OpenMapDB = nil Click('Flight Master')"); check("and its tab opens it again", ev("FlightMasterForeverPanel:IsVisible()"))
do('for _, c in ipairs({ "help", "reset", "stop", "" }) do SlashCmdList.FLIGHTMASTERFOREVER(c) end Wait(1)')

# ---- the hearthstone nearly off cooldown: the wait is counted, and there's a way without it ----
def cool(left, a="5", b="39", via="nil"):
    do(f"INN = 'Gadgetzan' COOLDOWN[6948] = {{ NOW - 3600 + {left}, 3600 }} ns.Panel.Plan({a}, {b}, {via}) Wait(1)"); return panel()
was = ev("FACTION"); do("FACTION = 'Alliance' ns.char.scanned, ns.char.mine = {}, {} ns.ReadCharacter() function Tot(i) local r = ns.Panel.Plan(5, 39)[i] return r and r.total end WorldMapFrame:Show() ns.Panel.Set(true)")
t = cool(0.0); check("a ready hearthstone is used", "Hearthstone to Gadgetzan\n10 sec cast" in t)
t = cool(240); check("one ready in 4 minutes too, with the wait", "Hearthstone to Gadgetzan\nready in 4 min, then a 10 sec cast" in t and "If you'd rather not wait" in t and abs(ev("Tot(1)") - 250) < 1.5); do("Wait(1)"); shot("14-cooldown")
do("Wait(65) for _ = 1, 25 do Wait(0) end"); check("the time goes down while the panel is open", "ready in 3 min" in panel())
check("one ready in 11 minutes isn't", "Hearthstone to" not in cool(660)); check("nor one ready in 50", "Hearthstone to" not in cool(3000))
r = cool(500, "5", "2"); check("nor one that isn't quicker with the wait", "Hearthstone to" not in r)
t = cool(560, "39", "39", "{ 5 }"); check("on a trip with stops it's ready by the time it's needed, or nearly", re.search("Hearthstone to Gadgetzan\n(ready by then|wait \\d+ min for it|wait <1 min for it)", t)); print("   ", re.findall("Hearthstone to.*\n.*", t))
for left in (0, 240, 1380):
    cool(left, "5", "nil"); do("for _ = 1, 25 do Wait(0.1) end"); t = panel(); row = re.search(r"(.*)\nGadgetzan\n(Your inn.*)", t)
    print("   ", row and row.groups()); check(f"the inn's row with {left} seconds to go", row and row.groups() == (("Ready", "Your inn, by hearthstone") if not left else ("13 min", f"Your inn, hearthstone in {left // 60} min")))
    if left != 240: shot("15-inn-" + str(left))
cool(240); do("ns.Trip.Start(ns.Panel.Plan(5, 39)[1], 39, {})"); check("the trip list counts it down", "Ready in 4 min" in trip())
do("Wait(198)"); check("to the second at the end", re.search(r"Ready in \d+ sec", trip()))
do("Wait(45)"); check("and then says to use it", "Use your hearthstone" in trip())
do("ns.Trip.Stop() INN = 'Stormwind City' COOLDOWN[6948] = nil"); G.FACTION = was; do("ns.ReadCharacter()")

# ---- edges on whole pixels, whatever the UI scale and the map's place ----
do("""function Edges() local n, bad = 0, 0
  local function whole(v) return math.abs(v - math.floor(v + 0.5)) < 0.01 end
  for _, f in ipairs(FRAMES) do if f.box and f:IsVisible() then n = n + 1
    local function sides(s) local l, _, _, _ = s.corner.TOPLEFT:Rect() local _, t, _, th = s.corner.TOPLEFT:Rect() local r, b, rw = s.corner.BOTTOMRIGHT:Rect() return { l, t + th, r + rw, b } end
    for _, s in pairs({ f.box.edge, f.box.fill }) do for _, t in ipairs(s.all) do if not (t.exact and t.bias == 0) then bad = bad + 1 end end end
    local e, i = sides(f.box.edge), sides(f.box.fill)
    for k = 1, 4 do if not whole(e[k]) or not whole(i[k]) or f.box.lined and math.abs(math.abs(e[k] - i[k]) - 1) > 0.01 then bad = bad + 1 end end end end
  return n, bad end
function Clipped() local bad = 0
  for _, f in ipairs(FRAMES) do if f.box and f:IsVisible() then
    local v = f.parent while v and not v.child do v = v.parent end
    if v and v.child then local l, b, w, h = f:Rect() local vl, vb, vw, vh = v:Rect()
      if l - vl < 2 or vl + vw - l - w < 2 or vb + vh - b - h < 2 then bad = bad + 1 end end end end
  return bad end WorldMapFrame:Hide() WorldMapFrame:Show() ns.Panel.Set(true) ns.Panel.Plan(11, 40) Wait(1)""")
for scale, x in ((1, 500), (1.25, 500.3), (1.25, 430.4), (.8, 611.7), (1.111, 520.5)):
    do(f"UIParent.scale = {scale} WorldMapFrame:SetPoint('TOPLEFT', UIParent, 'TOPLEFT', {x}, -101.3) WorldMapFrame:SetSize(700, 500) ns.Panel.Plan(11, 40) Wait(1)")
    n, bad = ev("Edges()"); check(f"every box's edge is one whole pixel at scale {scale}, {x}", n >= 6 and bad == 0); print("   ", n, "boxes,", bad, "sides off")
    check(f"no box is on the edge of what scrolls at scale {scale}, {x}", ev("Clipped()") == 0)
do("UIParent.scale = 1")

# ---- positions and cooldowns the client keeps secret ----
do("SECRET = {} issecretvalue = function(v) return v == SECRET end UnitPosition = function() return SECRET, SECRET, 0, SECRET end C_Container.GetItemCooldown = function() return SECRET, SECRET, 1 end ns.Panel.Plan(nil, 40) Wait(1)")
check("secret values are treated as not known", "Choose a start instead" in panel())

errs = list(ev("ERRORS").values())
for e in errs[:5]: print("ERROR", e)
print("errors", len(errs))
if SHOTS:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None); pg = b.new_page(viewport={"width": 1920, "height": 1080})
        for s in SHOTS: pg.goto(s.as_uri()); pg.screenshot(path=str(s.with_suffix(".png"))); s.unlink()
        b.close()
sys.exit(1 if errs or check.bad else 0)
