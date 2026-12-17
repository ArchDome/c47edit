"""Automated headless test: Options > Graphics resolution = every size, the real one, and it sticks (scripts\\c47gfx.asi).

Three games:
  A. no widescreen fix, 640x480: drag the Resolution slider to 1280x720, Ok -> the game switches to 1280x720 and
     Hitman.ini says "Resolution 1280x720" (stock: no 1280x720 in the list; and a picked size was never saved)
  B. the widescreen fix (h1w.asi + h47.ini 1280x720) with Hitman.ini at 640x480, like the owner's install: the slider
     shows 1280x720 (what you see); pick 1920x1080, Ok -> h47.ini Width/Height 1920/1080 (h1w applies it at the
     next start) while Hitman.ini keeps "Resolution 640x480" (a 4:3 mode the game's fullscreen switch can use),
     the running game stays at 1280x720
  C. the owner's full setup through the real ASI loader (h1w + c47hud + c47menu + c47turn), Graphics opened with arrows: the slider still shows
     1280x720 (c47hud scales the engine's size fields to 853x480 for the HUD; the stock screen showed 640x480)
  D. in a mission (C1_2, c47gfx + c47menu's InGameGraphics): Esc -> Graphics -> 1280x720 Ok -> again -> 640x480 Ok. The game
     switches live both ways and stays in the mission (c47gfx's rasteriser wrappers are live in a 3D level: until 2026-12-12
     rast.rs re-read the renderer's lookup array from the watcher thread while a device restart freed it - access violation)
`--stock`: without c47gfx (expected to FAIL).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G
import test_menu_keys

RUN_ALONE = True      # menu clicks / keys (see HEADLESS.md)

def h47(path):
    vals = {}
    for l in open(path, encoding="latin-1").read().splitlines():
        if "=" in l:
            k, v = l.split("=", 1); vals[k.strip().lower()] = v.split("//")[0].strip()
    return vals

def resolution(ini):
    return [l for l in G.ini_lines(ini) if l.lower().startswith("resolution")]

def run_a(stock, out, checks):
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, plugins=[] if stock else [G.GFX])
    try:
        G.boot(g); obj = G.open_graphics(g)
        if not obj: checks["A screen opened"] = False; return
        modes = G.mode_table(g)
        picked = G.drag_resolution(g, obj, (1280, 720))
        g.shot(os.path.join(out, ("stock_" if stock else "") + "A_picked.png"))
        print("A: %d sizes, 1280x720 listed %s, slider on it %s" % (len(modes), (1280, 720) in modes, picked))
        checks["A 1280x720 pickable"] = picked
        if not picked: return
        G.click_until(g, G.OK, lambda: not G.on_graphics(g), wait=3)
        g.advance(2)
        si = g.sysinterface(); run = (g.p.u32(si + 0x21), g.p.u32(si + 0x25))
        print("A: after Ok the game renders %s, Hitman.ini %s" % (run, resolution(g.ini)))
        checks["A switched"] = run == (1280, 720)
        checks["A saved"] = resolution(g.ini) == ["Resolution 1280x720"]
    finally:
        g.close()

def run_b(stock, out, checks):
    plugins = test_menu_keys.wide_plugins(); hini = os.path.join(os.path.dirname(plugins[0]), "h47.ini")
    # h1w starts a thread at load: inject it last (HEADLESS.md: a plugin thread inside the loader lock deadlocks
    # the harness's next remote LoadLibrary)
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, res="640x480",
                      plugins=([] if stock else [G.GFX]) + plugins)
    g.pixel_coords = True            # coordinates below are real screenshot pixels, also under C47_WIDE
    try:
        G.boot(g); obj = G.open_graphics(g, wide=True)
        if not obj: checks["B screen opened"] = False; return
        modes = G.mode_table(g); st = G.screen_state(g, obj)
        shown = modes[st["index"]] if 0 <= st["index"] < len(modes) else None
        si = g.sysinterface(); run = (g.p.u32(si + 0x21), g.p.u32(si + 0x25))
        print("B: Hitman.ini %s, h47.ini %sx%s, game renders %s, slider shows %s" % (
            resolution(g.ini), h47(hini).get("width"), h47(hini).get("height"), run, shown))
        checks["B shows the real size"] = shown == run == (1280, 720)
        picked = G.drag_resolution(g, obj, (1920, 1080), wide=True)
        g.shot(os.path.join(out, ("stock_" if stock else "") + "B_picked.png"))
        checks["B 1920x1080 pickable"] = picked
        if not picked: return
        # a size h1w applies at the next start now asks "Restart now?" (c47gfx, a modal box that halts the game until
        # answered): answer No - the pick must still be saved (test_graphics_restart covers the Yes path)
        import threading, test_graphics_restart as R
        stop, seen = threading.Event(), []
        t = threading.Thread(target=R.watcher, args=(g, 7, seen, stop), daemon=True); t.start()
        try: G.click_until(g, G.OK, lambda: not G.on_graphics(g, wide=True), wide=True, wait=3)
        finally: stop.set(); t.join(2)
        print("B: restart prompt %s" % (seen or "not shown"))
        g.advance(2)
        run = (g.p.u32(si + 0x21), g.p.u32(si + 0x25)); v = h47(hini)
        print("B: after Ok h47.ini %sx%s, Hitman.ini %s, game renders %s" % (v.get("width"), v.get("height"),
              resolution(g.ini), run))
        checks["B h47.ini"] = (v.get("width"), v.get("height")) == ("1920", "1080")
        # the Resolution line keeps the stock mode it started with (640x480): the game's own fullscreen switch uses
        # it and RenderOpenGL only knows 4:3 modes - "Resolution 1920x1080" made the next fullscreen start fail with
        # "OpenGL: Unable to switch to fullscreen" (owner, 2026-11-30); the real size lives in h47.ini
        checks["B Hitman.ini"] = resolution(g.ini) == ["Resolution 640x480"]
        checks["B no live switch"] = run == (1280, 720)
    finally:
        g.close()

def run_c(stock, out, checks):
    # the real ASI loader (the widescreen fix's dsound.dll, pulled in by Sound.dll) loads every scripts\*.asi of the
    # test install: h1w, c47hud, c47menu, c47turn, c47gfx - the owner's setup. --stock hides c47gfx.asi meanwhile.
    asi = os.path.join(headless.GAME, "scripts", "c47gfx.asi"); hidden = asi + ".off"
    if stock and os.path.exists(asi): os.replace(asi, hidden)
    try:
        g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, res="640x480", sound=True)
    finally:
        if os.path.exists(hidden): os.replace(hidden, asi)
    try:
        G.boot(g)
        obj = None
        for _ in range(4):
            test_menu_keys.keys(g, "arrowright,arrowright,arrowright,enter,w1.5,arrowdown,arrowdown,enter,w1.5")
            obj = G.find_screen(g)
            if obj: break
            test_menu_keys.keys(g, "esc,w2")           # a missed arrow lands on the profile screen: back to the menu
        g.shot(os.path.join(out, ("stock_" if stock else "") + "C_graphics.png"))
        if not obj: checks["C screen opened"] = False; return
        modes = G.mode_table(g); st = G.screen_state(g, obj)
        shown = modes[st["index"]] if 0 <= st["index"] < len(modes) else None
        si = g.sysinterface()
        print("C: engine size fields %dx%d (c47hud), renderer %dx%d, slider shows %s" % (g.p.u32(si + 0x19),
              g.p.u32(si + 0x1d), g.p.u32(si + 0x21), g.p.u32(si + 0x25), shown))
        checks["C shows the real size"] = shown == (1280, 720)
    finally:
        g.close()

def run_d(stock, out, checks):
    plugins = ([] if stock else [G.GFX]) + [os.path.join(G.PLUGINS, "c47menu.asi")]
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, res="640x480", plugins=plugins)
    size = lambda: (g.p.u32(g.sysinterface() + 0x21), g.p.u32(g.sysinterface() + 0x25))
    try:
        G.boot(g)
        g.menu_start_level("C1_2"); g.menu_click(503, 413); g.advance(10)
        for target in ((1280, 720), (640, 480)):
            tag = "D %dx%d" % target
            g.press("esc"); g.advance(2.5)
            obj = None; first = target == (1280, 720)
            for _ in range(3 if first else 1):
                g.menu_click(*G.GRAPHICS); g.advance(1.5)
                if not first or G.on_graphics(g): obj = G.find_screen(g); break   # (the pixel check knows 640x480 only)
            if not obj: checks[tag + " screen opened"] = False; return
            checks[tag + " pickable"] = G.drag_resolution(g, obj, target)
            g.menu_click(*G.OK); g.advance(3)
            g.press("esc"); g.advance(5)                                   # back into the mission
            g.shot(os.path.join(out, ("stock_" if stock else "") + "D_mission_%dx%d.png" % target))
            print("D: after Ok at %s the game renders %s, alive %s" % (target, size(), g.alive()))
            checks[tag + " switched, alive"] = g.alive() and size() == target
    finally:
        g.close()

def main():
    stock = "--stock" in sys.argv
    out = os.path.join(TOOLS, "test-results", "graphics_resolution"); os.makedirs(out, exist_ok=True)
    checks = {}
    for run in (run_a, run_b, run_d): run(stock, out, checks)
    # part C runs the real ASI loader WITH sound: the game itself sometimes dies there under the harness (access
    # violation in HitmanDlc 0fdb7e40's call chain with zeroed registers) - also with NONE of our plugins loaded
    # (scratch/gfx_c_crash.py --bare), so it is not this mod. A dead process = one more try, up to 3; a failed
    # CHECK is never retried.
    for attempt in range(3):
        try:
            run_c(stock, out, checks); break
        except (OSError, RuntimeError) as e:
            print("C: game process died (%s) - environment crash, retrying (%d/3)" % (str(e)[:60], attempt + 1))
    else:
        checks["C ran (3 process deaths)"] = False
    for k, v in checks.items(): print("%-26s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
