"""The addon in a stand-in for the WoW client (client.lua): a planning session and a trip from start to finish.

    python game.py [folder for pictures]        (needs lupa and pillow; pictures need playwright too)

Set OPENMAP to a copy of OpenMap's repository to run against its real API file. Exit code 1 on any error. It can't
stand in for a check in the game itself: templates, fonts, taint and secret values are the client's own.
"""
import html, os, pathlib, re, sys
import lupa.lua51 as lupa
from PIL import ImageFont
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
  mod = { IsStitched = function() return true end, ViewNow = function() return .5, .5, 1 end, Glide = function(...) GLIDE = { ... } end, HostMap = function() return 947 end,
    FromWorld = function(_, u, v) return u, v end, ToWorld = function(_, x, y) return x, y end }
  TOGGLES = {}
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
      WorldFromMap = mod.ToWorld, ShowWorld = mod.Glide, RegisterCallback = function() end, RegisterMenuToggle = function(_, t) TOGGLES = { {}, t } end, RefreshMenuToggles = function() end }""")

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

SHOTS = []
def shot(name):
    if len(sys.argv) < 2: return
    rgb = lambda c, a=1: "rgba(%d,%d,%d,%.3f)" % (c[1] * 255, c[2] * 255, c[3] * 255, (c[4] if c[4] is not None else 1) * a)
    out = []
    def emit(kind, alpha, cl, cb, cw, ch, l, b, w, h, o, s):
        clip = f"clip-path:polygon({cl}px {1080-cb-ch}px,{cl+cw}px {1080-cb-ch}px,{cl+cw}px {1080-cb}px,{cl}px {1080-cb}px);" if cl is not None else ""
        wrap = lambda x: out.append(f'<div style="position:absolute;inset:0;opacity:{alpha};{clip}">{x}</div>')
        if kind == "line":
            wrap(f'<svg width=1920 height=1080 style="position:absolute"><line x1={l} y1={1080-b} x2={w} y2={1080-h} stroke="{rgb(o)}" stroke-width={s} stroke-linecap=butt /></svg>'); return
        box = f"position:absolute;left:{l}px;top:{1080-b-h}px;width:{w}px;height:{h}px;box-sizing:border-box;"
        if o.n == ev("WorldMapFrame.n"): wrap(f'<div style="{box}border:2px solid #6d675c;background:#2a2722;color:#ffd100;text-align:center;font:14px/24px F">OpenMap</div>'); return
        if o.n == ev("WorldMapFrame.ScrollContainer.n"): wrap(f'<div style="{box}background:url(map.png) 0 0/100% 100%"></div>'); return
        if kind == "Texture":
            if o.color: wrap(f'<div style="{box}background:{rgb(o.color)};{"border-radius:50%" if o.tex else ""}"></div>')
            return
        size = o.font[1] * s if o.font else 12 * s
        def text(t, width, just, color):
            ls, _ = lines(t, size / s, 0 if o.nowrap else width / s)
            return "".join(f'<div style="white-space:pre;text-align:{(just or "LEFT").lower()};color:{color};height:{size*1.2+(o.spacing or 0)*s}px">' + "".join(
                f'<span style="display:inline-block;width:{i*s*.8}px;height:{i*s*.8}px;border-radius:50%;margin-left:2px;background:{dict(Gold="#e8b923",Silver="#c0c4c8",Copper="#b8692e")[re.search("UI-([A-Z][a-z]+)Icon", x)[1]]}"></span>' if i else f'<span style="{"color:"+c if c else ""}">{html.escape(x)}</span>' for c, x, i in ln) + "</div>" for ln in ls)
        if kind == "FontString":
            c = o.tc or L.table(o.font[2], o.font[3], o.font[4])
            wrap(f'<div style="{box}overflow:visible;font:{size}px/{size*1.2}px F;text-shadow:1px 1px 0 #000">{text(o.str or "", w, o.just, rgb(c))}</div>'); return
        if o.bd and o.bg: wrap(f'<div style="{box}background:{rgb(o.bg)};border:1px solid {rgb(o.bc)}"></div>')
        if o.template == "UIPanelButtonTemplate": wrap(f'<div style="{box}background:{"#4a4642" if o.off else "linear-gradient(#8e1a12,#560a06)"};border:1px solid #c29a4a;border-radius:4px;color:{"#999" if o.off else "#ffd100"};text-align:center;font:{12*s}px/{h-3}px F">{o.str or ""}</div>')
        if o.template == "UIPanelCloseButton": wrap(f'<div style="{box}background:#8e1a12;border:1px solid #d9a63a;border-radius:3px;color:#ffd977;text-align:center;font:bold 13px/20px F">x</div>')
        if kind == "EditBox": wrap(f'<div style="{box}padding-left:{o.inset}px;font:{size}px/{h}px F;color:#fff;white-space:pre">{html.escape(o.str or "")}</div>')
    ev("Pictures")(emit)
    folder = pathlib.Path(sys.argv[1]); folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.html").write_text(f'<!doctype html><meta charset=utf-8><style>@font-face{{font-family:F;src:url(file://{FONTFILE})}}body{{margin:0;width:1920px;height:1080px;position:relative;overflow:hidden;background:#2b3226 url(ground.jpg) center/2400px}}</style><body>{"".join(out)}', encoding="utf-8")
    SHOTS.append(folder / f"{name}.html")

# ---- a new character's first look ----
do('WorldMapFrame:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 500, -130)')
do('Event("ADDON_LOADED", "FlightMasterForever")'); at(5); do('Event("PLAYER_LOGIN")')
check("OpenMap's menu has the planner's switch", ev("#TOGGLES") == 2)
do("ToggleWorldMap() Wait(1)")
t = panel()
check("starts from where the player is", "Where I am (Lakeshire)" in t)
check("asks for a destination", "Choose where you want to go." in t)
check("says how flights are learned", "Open any flight master's map once" in t)
check("knows the hearthstone", "Hearthstone: Stormwind, ready" in t)
shot("1-first-look")

# ---- picking a destination by typing (the hearthstone used 10 minutes ago) ----
do("COOLDOWN[6948] = { NOW - 600, 3600 } ns.Panel.Plan(nil, nil)"); check("sees the hearthstone's cooldown", "ready in 50 min" in panel() and ev("ns.Router.C.cool.Hearthstone"))
do('for _, f in ipairs(FRAMES) do if f.kind == "EditBox" and f.label.str == "TO" then TO = f end if f.kind == "EditBox" and f.label.str == "FROM" then FROM = f end end')
do('TO:SetFocus() TO:SetText("gadg") TO:Fire("OnTextChanged", true) Wait(0.05)')
check("typing finds Gadgetzan", "Gadgetzan" in panel()); shot("2-typing")
do('Click("Gadgetzan, Tanaris") Wait(1)')
t = panel(); print("   ", t.replace("\n", " | "))
check("plans the website's route, 13 min by Booty Bay and Ratchet", "via Booty Bay, Ratchet" in t and "13 min" in t and "Boat to Ratchet" in t)
check("offers the cheaper one", "Cheaper, saves 16" in t and "15 min" in t)
check("moves OpenMap to the route", ev("GLIDE ~= nil"))
check("draws the route", ev("(function() local n = 0 for _, f in ipairs(FRAMES) do if f.kind == 'Line' and f:IsVisible() then n = n + 1 end end return n end)()") > 100)
shot("3-route")
for q, name in (("vc", "The Deadmines"), ("stv", "Booty Bay"), ("brd", "Blackrock Depths"), ("if", "Ironforge"), ("light's hope", "Light's Hope Chapel")):
    check(f"'{q}' finds {name}", any(o.name == name for o in list(ev("ns.Panel.Find")(q).values())[:2]))

# ---- learned flights and the hearthstone ----
do('TAXI = { { "Lakeshire, Redridge", "CURRENT" }, { "Stormwind, Elwynn", "REACHABLE" }, { "Ironforge, Dun Morogh", "REACHABLE" }, { "Darkshire, Duskwood", "DISTANT" } } Event("TAXIMAP_OPENED") Wait(1)')
t = panel()
check("counts the learned flights", "Learned flights: 3 of" in t and "Open a flight master in Kalimdor" in t)
check("no longer flies to a point that isn't learned", "Fly to Booty Bay" not in t and "Fly to Darkshire" not in t); print("   ", t.replace("\n", " | "))
shot("4-few-flights")
do('PLACE = nil ns.Panel.Draw()'); check("says so when the game hides the position", "doesn't say where you are" in panel()); at(5)
at(12); do('Event("UI_INFO_MESSAGE", 1, ERR_NEWTAXIPATH) Wait(1)'); check("a newly learned flight counts at once", ev("ns.char.learned[12]") is True); at(5)
do('INN = "Some Far Inn" Event("HEARTHSTONE_BOUND")'); check("asks about an inn it can't place", "Some Far Inn (click to say where that is)" in panel())
do('ns.SetInn(2)'); check("and remembers the answer", "Hearthstone: Stormwind" in panel())
do("""ns.char.learned, ns.char.scanned = {}, { [1] = true }
  OpenMapCharDB = { worldmap = { flightsKnownV = 2, flightsKnown = { ["Lakeshire, Redridge"] = true, ["Booty Bay, Stranglethorn"] = true, ["Gadgetzan, Tanaris"] = true } } } ns.ReadOpenMap()""")
check("takes over the flights OpenMap saw, only where it saw none itself", ev("ns.char.learned[5] and ns.char.learned[19] and ns.char.scanned[0] and not ns.char.learned[39] and not ns.char.learned[18]") is True)
do("OpenMapCharDB = { worldmap = 'something else' } ns.ReadOpenMap()")
do('INN = "Stormwind City" SlashCmdList.FLIGHTMASTERFOREVER("forget") Wait(1)')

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
do("ToggleWorldMap() Wait(1) ToggleWorldMap()")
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
do("Click('Flight Master')"); check("and its tab opens it again", ev("FlightMasterForeverPanel:IsVisible()"))
do('for _, c in ipairs({ "help", "reset", "stop", "" }) do SlashCmdList.FLIGHTMASTERFOREVER(c) end Wait(1)')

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
