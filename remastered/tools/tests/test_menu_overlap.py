"""Automated headless test: nothing of ours overlaps stock menu text / controls or itself (owner 2026-12-06: "text
overlapping in our UI"). Runs at 640x480 and, with the widescreen fix, 2560x1440.

Screens: the main menu, Options > Sound / Graphics / Mouse & Keyboard, and the mod's pages (Post FX & camera, Mod &
controller, Controller buttons, All mod keys). On each:
- ours = the overlay's rows (c47menu_op_rows; menu 640x480 units), its page / panel backgrounds, and the native
  objects the plugin made (shown ZBUTTON / ZCHAROBJ named RR*: version text, FOV, Subtitles rows);
- stock = every shown ZBUTTON, ZCHAROBJ, ZSlider and picture of the page window (absolute: the parents' offsets
  summed; full-page pictures and plain groups left out), not ours and not inside ours;
- a row of ours over a stock box, two rows of ours over each other, a stock box cut by a page / panel edge (the
  Item keys panel is see-through: any stock box under it), a page / panel over the stock bottom bar (Apply, Ok,
  Cancel, Load default, Suggest settings: any stock button from y 330 down; owner, playtest 016), and a row whose
  drawn label runs into its value at the real screen size (c47menu_op_rows' collision count) all FAIL.
Screenshots: tools/test-results/menu_overlap_<res>_<screen>.png.   `--res WxH` = one size only.   exit 0 = pass
"""
import os, sys, struct, shutil, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G
import re

RUN_ALONE = True
OUT = os.path.join(TOOLS, "test-results")
PREF = 0x0fcc0000
VT_BUTTON, VT_CHAR, VT_SLIDER, VT_PIC = 0x0feb8be8, 0x0feb4b48, 0x0febbab0, 0x0feb3ce0
SOUND, KEYS = (191, 168), (207, 250)
PANEL_LAST = 96 + 26 + 19 * 11 + 9            # the Item keys panel's "More settings >" row centre
MOD_COL1 = lambda i: 90 + 16 * i + 8          # Mod & controller page, controller column, row i
# Mod & controller page, controller column: its items come from options.rs (PAGE_MOD col 1), then
# "Controller buttons >" and "All mod keys >" (hard-coded rows missed each time a row was added)
_OPT_SRC = open(os.path.join(os.path.dirname(TOOLS), "plugins", "c47menu", "src", "options.rs"), encoding="utf-8").read()
_MOD = _OPT_SRC[_OPT_SRC.index("const PAGE_MOD"):]; _MOD = _MOD[:_MOD.index("];")]
MOD_COL1_ITEMS = len([c for c in re.findall(r'col: (\d)', _MOD) if c == "1"])
PAGE_WINDOWS = {"main menu": b"StateIntro", "sound": b"StateSound", "graphics": b"StateDisplay", "keys": b"StateControls"}

def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default

def wide_copy(w, h):
    d = os.path.join(headless.RUNS, "wide_ov_" + uuid.uuid4().hex[:6]); os.makedirs(d, exist_ok=True)
    src = os.path.join(os.path.dirname(TOOLS), "mod", "setup", "scripts")
    shutil.copy2(os.path.join(src, "h1w.asi"), d)
    ini = open(os.path.join(src, "h47.ini"), encoding="latin-1").read()
    ini = ini.replace("Width = 1280", "Width = %d" % w).replace("Height = 720", "Height = %d" % h)
    open(os.path.join(d, "h47.ini"), "w", encoding="latin-1").write(ini)
    return os.path.join(d, "h1w.asi")

def inter(a, b, tol=1.0):
    return a[0] + tol < b[2] and b[0] + tol < a[2] and a[1] + tol < b[3] and b[1] + tol < a[3]
def inside(a, b):
    return a[0] >= b[0] - 1 and a[1] >= b[1] - 1 and a[2] <= b[2] + 1 and a[3] <= b[3] + 1

def run(res, problems):
    w, h = map(int, res.split("x"))
    wide = abs(w / h - 4 / 3) > 0.05
    plug = os.path.join(OUT, "menu_overlap_plugin"); os.makedirs(plug, exist_ok=True)
    for n in ("c47menu.asi", "c47hud.asi"): shutil.copy2(os.path.join(G.PLUGINS, n), os.path.join(plug, n))
    open(os.path.join(plug, "c47menu.ini"), "w").write("[Menu]\nSubtitles=1\n")
    open(os.path.join(plug, "c47hud.ini"), "w").write("[HUD]\nScale=auto\n")
    asi = os.path.join(plug, "c47menu.asi")
    plugins = [asi, os.path.join(plug, "c47hud.asi")]
    if wide:
        os.environ["C47_WIDE"] = "1"; plugins = [wide_copy(w, h)] + plugins
    else:
        os.environ.pop("C47_WIDE", None)
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True, plugins=plugins, res=res)
    p = g.p
    try:
        dlc = p.modules()["hitmandlc.dlc"]; R = lambda v: v - dlc + PREF
        def opt(): return g.plugin_call(asi, "c47menu_options")
        def page(): return g.plugin_call(asi, "c47menu_page") & 0xf
        def name(o):
            try: return p.read(p.u32(o + 0x34), 32).split(b"\0")[0]
            except OSError: return b""
        def objs():
            return [v for v in struct.unpack("<%dI" % 0x40000, p.read(p.u32(g._sysmem() + 0xd), 0x40000 * 4))
                    if v and v != 0xffffffff]
        def check(screen, winname):
            g.advance(0.5)
            g.shot(os.path.join(OUT, "menu_overlap_%s_%s.png" % (res, screen.replace(" ", "_").replace("&", "and"))))
            buf = g.remote.alloc(b"\0" * (40 * 5 * 4)); ovf = g.remote.alloc(b"\0" * 8)
            n = g.plugin_call(asi, "c47menu_op_rows", (buf, 40, ovf))
            fl = struct.unpack("<%df" % (n * 5), p.read(buf, n * 20)) if n else ()
            rows = [(int(fl[i * 5]), fl[i * 5 + 1:i * 5 + 5]) for i in range(n)]
            ovc, ovrow = struct.unpack("<2I", p.read(ovf, 8))
            backs = [(i, b) for i, b in rows if i >= 1000]
            rows = [(i, b) for i, b in rows if i < 1000]
            all_ = objs()
            cands = [o for o in all_ if name(o) == winname]
            def holds_ours(c):                                     # the candidate a shown RR object of ours is in
                for o in all_:
                    try:
                        if not name(o).startswith(b"RR") or not p.u32(o + 0x3c) & 0x100000: continue
                        q = p.u32(o + 0x44)
                        for _ in range(4):
                            if q == c: return True
                            q = p.u32(q + 0x44) if q else 0
                    except OSError: pass
                return False
            win = (next((o for o in cands if p.u32(o + 0x3c) & 0x100000 and p.u32(o + 0x44)), 0)
                   or next((o for o in cands if holds_ours(o)), 0)
                   or next((o for o in cands if name(p.u32(o + 0x44)) == b"StateController"), 0))   # (flag off under a page)
            def absbox(o):
                ox, oy = struct.unpack("<2f", p.read(o + 8, 8)); ohx, ohy = struct.unpack("<2f", p.read(o + 0x20, 8))
                q = p.u32(o + 0x44); hops = 0
                while q and q != win and hops < 8:
                    qx, qy = struct.unpack("<2f", p.read(q + 8, 8)); ox += qx; oy += qy; q = p.u32(q + 0x44); hops += 1
                return (ox, oy, ox + 2 * ohx, oy + 2 * ohy) if q == win else None
            def shown_chain(o):
                # the object itself shown; its parents not explicitly hidden (0x214(1) sets 0x400): a container with
                # no shown flag of its own (the key list's "ControlsScroller", 0x80000) still draws its rows
                if not p.u32(o + 0x3c) & 0x100000: return False
                q = p.u32(o + 0x44)
                for _ in range(8):
                    if not q or q == win: return True
                    if p.u32(q + 0x3c) & 0x400: return False
                    q = p.u32(q + 0x44)
                return False
            ours, stock, bottom_bar = [], [], []
            ours_ids = set()
            for o in all_:
                try:
                    if name(o).startswith(b"RR") and R(p.u32(o)) in (VT_BUTTON, VT_CHAR) and shown_chain(o):
                        bb = absbox(o)
                        if bb: ours.append((name(o).decode(), bb)); ours_ids.add(o)
                except OSError: pass
            for o in all_:
                try:
                    vt = R(p.u32(o))
                    if vt not in (VT_BUTTON, VT_CHAR, VT_SLIDER, VT_PIC) or o in ours_ids or p.u32(o + 0x44) in ours_ids: continue
                    if not shown_chain(o): continue
                    bb = absbox(o)
                    if not bb or bb[2] - bb[0] > 500 or bb[3] - bb[1] > 300 or bb[2] - bb[0] < 1: continue
                    t = p.read(p.u32(o + 0x10b), 24).split(b"\0")[0] if vt == VT_CHAR else b""
                    stock.append(((name(o) + (b" '" + t + b"'" if t else b"")).decode("latin-1"), bb))
                    if vt == VT_BUTTON and bb[1] >= 330: bottom_bar.append((stock[-1][0], bb))
                except OSError: pass
            found = []
            page_bg = next((bb for i, bb in backs if i == 1000), None)
            if page_bg: stock = [(nm, sb) for nm, sb in stock if not inside(sb, page_bg)]   # hidden behind the opaque page
            for i, rb in rows:
                for nm, sb in stock:
                    if inter(rb, sb): found.append("row %d %s over stock %s %s" % (i, [round(v) for v in rb], nm, [round(v) for v in sb]))
                for j, rb2 in rows:
                    if j > i and inter(rb, rb2): found.append("rows %d and %d overlap" % (i, j))
            for i, bb in backs:                                      # the stock bottom bar stays visible (owner, 016)
                for nm, sb in bottom_bar:
                    if inter(bb, sb): found.append("%s covers the stock menu below: %s %s" % ("page" if i == 1000 else "Item keys panel", nm, [round(v) for v in sb]))
                for nm, sb in stock:
                    if inter(bb, sb) and (i == 1001 or not inside(sb, bb)):
                        found.append("%s edge cuts stock %s %s" % ("page" if i == 1000 else "Item keys panel", nm, [round(v) for v in sb]))
            for nm, ob in ours:
                if nm == "RRValue" or nm == "ZTEXT": continue
                for snm, sb in stock:
                    if inter(ob, sb): found.append("native %s %s over stock %s %s" % (nm, [round(v) for v in ob], snm, [round(v) for v in sb]))
            if ovc: found.append("%d row(s) with label running into value (last: row %d)" % (ovc, ovrow))
            print("[%s] %-18s window %s: %d rows, %d backgrounds, %d native, %d stock -> %s" % (
                res, screen, "found" if win else "MISSING", len(rows), len(backs), len(ours), len(stock), found or "ok"))
            if not win: found.append("page window %r not found" % winname)
            problems.extend("[%s] %s: %s" % (res, screen, f) for f in found)
        G.boot(g)
        check("main menu", b"StateIntro")
        for screen, xy, want in (("sound", SOUND, 1), ("graphics", G.GRAPHICS, 2), ("keys", KEYS, 3)):
            for k in range(4):                                       # (longer waits each try: scene loads under load)
                g.menu_click(*G.OPTIONS); g.advance(1.5 + k); g.menu_click(*xy); g.advance(1.5 + k)
                if G.wait_opt(opt, want): break                  # (real time for the plugin's scan: gfx_common)
                g.press("esc"); g.advance(1.0 + k); g.press("esc"); g.advance(1.0 + k)
            else:
                problems.append("[%s] %s screen did not open" % (res, screen)); continue
            check(screen, PAGE_WINDOWS[screen])
            if screen == "graphics":
                g.menu_click(100, 373); g.advance(1.0)
                if page() == 1: check("page post fx", b"StateDisplay")
                else: problems.append("[%s] Post FX page did not open" % res)
                g.press("esc"); g.advance(0.8)
            if screen == "keys":
                g.menu_click(547, PANEL_LAST); g.advance(1.0)
                if page() == 2: check("page mod", b"StateControls")
                else: problems.append("[%s] Mod & controller page did not open" % res)
                g.menu_click(450, MOD_COL1(MOD_COL1_ITEMS)); g.advance(1.0)
                if page() == 3: check("page controller", b"StateControls")
                else: problems.append("[%s] Controller buttons page did not open" % res)
                g.press("esc"); g.advance(0.8)
                g.menu_click(450, MOD_COL1(MOD_COL1_ITEMS + 1)); g.advance(1.0)
                if page() == 4: check("page keys", b"StateControls")
                else: problems.append("[%s] All mod keys page did not open" % res)
                g.press("esc"); g.advance(0.8); g.press("esc"); g.advance(0.8)
            g.press("esc"); g.advance(1.2); g.press("esc"); g.advance(1.2)
        if not g.alive(): problems.append("[%s] the game died" % res)
    finally:
        g.close()

def main():
    problems = []
    for res in ([arg("--res")] if arg("--res") else ["640x480", "2560x1440"]):
        run(res, problems)
    print("\n".join(problems) if problems else "no overlaps")
    print("PASS" if not problems else "FAIL")
    sys.exit(0 if not problems else 1)

if __name__ == "__main__":
    main()
