"""Automated headless test: the "Controller buttons" options page (re-controller.md stage 2; options.rs page 3 +
pad_game.rs capture).

Main menu; c47menu + c47hud copied to a test folder with their own inis (no [ControllerMap]: defaults).
Options > Mouse & Keyboard > More settings:
0. "Button pictures" Xbox -> PlayStation (c47menu.ini [Controller] GlyphStyle=1), then "Controller buttons":
1. the page opens (c47menu_page low nibble 3); screenshot tools/test-results/controller_rebind_page.png
   (PlayStation pictures for single buttons) for the owner.
2. click "Reload", fake pad Y: Reload = Y (Y is unbound by default: no swap, Holster keeps LB); c47menu.ini
   [ControllerMap] Reload=Y.
3. click "Reload", Y again: the same lone button clears it (Reload = none, ini Reload=None).
4. click "Drop item", pad A: Drop = A (A is bindable: no menu Accept while capturing), Action (had A) takes B.
5. click "Fire", keyboard Esc: capture ends, Fire unchanged (RT). Click "Fire", Backspace: Fire = none.
6. pad B (no capture) closes the page: back on Mod & controller (page 2), the Options screen stays.
`--stock`: the main checkout's c47menu.asi (no such page) - expected to FAIL.
"""
import os, sys, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Controller", "Enabled", "0")]
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "controller_rebind_plugins")
STOCK_DIR = r"J:\GameDev\C47\mod\assets\plugins"
KEYS = (207, 250)
A, B, X, Y = 0x1000, 0x2000, 0x4000, 0x8000
RT, LB = 0x20000, 0x100
LEFT_X, RIGHT_X = 150, 450
FIRE, ACTION, RELOAD, HOLSTER, DROP = 0, 2, 3, 4, 5  # pad_game.rs CTRLS order (left column rows 0..7)

# The layout is read from options.rs (the page rows and the Item keys panel changed several times; the hard-coded
# rows here missed for days): PG_TOP / PG_ROW, PANEL_SHOWN, the PAGE_MOD options with their columns.
import re
_SRC = open(os.path.join(os.path.dirname(TOOLS), "plugins", "c47menu", "src", "options.rs"), encoding="utf-8").read()
def _const(name): return float(re.search(r"const %s: \w+ = ([\d.]+);" % name, _SRC).group(1))
PG_TOP, PG_ROW = _const("PG_TOP"), _const("PG_ROW")
ROW = lambda i: int(PG_TOP + PG_ROW * i + PG_ROW / 2)    # More settings page: row i's centre (in its column)
PROW = lambda i: int(PG_TOP + 16 * i + 8)                # the Controller buttons page: 16-unit rows (25 controls)

def more_settings_y():
    """The Item keys panel's "More settings" row comes after PANEL_SHOWN rows (KP top 96 + 26, KROW 19)."""
    return int(96 + 26 + 19 * _const("PANEL_SHOWN") + 9)

def mod_right_rows():
    """Labels of the right (controller) column of PAGE_MOD in order, then the buttons page row."""
    block = _SRC[_SRC.index("PAGE_MOD"):]; block = block[:block.index("];")]
    opts = re.findall(r'label: b"([^"\\]*)\\0".*?col: (\d)', block, re.S)
    return [l for l, c in opts if c == "1"] + ["Controller buttons"]

def ini_map():
    p = os.path.join(PLUG, "c47menu.ini"); out = {}; sec = None
    for l in open(p, encoding="latin-1"):
        l = l.strip()
        if l.startswith("["): sec = l
        elif sec == "[ControllerMap]" and "=" in l: k, v = l.split("=", 1); out[k] = v
    return out

def ini_value(section, key):
    p = os.path.join(PLUG, "c47menu.ini"); sec = None
    for l in open(p, encoding="latin-1"):
        l = l.strip()
        if l.startswith("["): sec = l[1:-1]
        elif sec == section and l.startswith(key + "="): return l.split("=", 1)[1]
    return None

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True)
    src = STOCK_DIR if stock else G.PLUGINS
    for n in ("c47menu.asi", "c47hud.asi"): shutil.copy2(os.path.join(src, n), os.path.join(PLUG, n))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Controller]\nEnabled=1\nRumble=0\n")
    with open(os.path.join(PLUG, "c47hud.ini"), "w") as f: f.write("[HUD]\nScale=auto\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True,
                      plugins=[asi, os.path.join(PLUG, "c47hud.asi")])
    res = {}
    def opt(): return g.plugin_call(asi, "c47menu_options")
    def page(): return g.plugin_call(asi, "c47menu_page") & 0xf
    def pm(i):
        try: return g.plugin_call(asi, "c47menu_padmap", (i,))
        except KeyError: return None
    def cap():
        try: return g.plugin_call(asi, "c47menu_padcap")
        except KeyError: return None
    def pad(buttons, after=0.6):
        g.plugin_call(asi, "c47menu_fake_pad", (buttons, 0, 0))
        for _ in range(4): g.step(1); time.sleep(0.03)
        g.plugin_call(asi, "c47menu_fake_pad", (0, 0, 0))
        for _ in range(4): g.step(1); time.sleep(0.03)
        g.advance(after)
    def settle():                                   # the capture first waits until every button is up
        for _ in range(6): g.step(1); time.sleep(0.03)
    try:
        G.boot(g)
        for _ in range(3):
            g.menu_click(*G.OPTIONS); g.advance(1.5); g.menu_click(*KEYS); g.advance(1.5)
            if G.wait_opt(opt, 3): break
            g.press("esc"); g.advance(1.0); g.press("esc"); g.advance(1.0)
        g.menu_click(540, more_settings_y()); g.advance(0.8)             # More settings
        right = mod_right_rows()
        g.menu_click(RIGHT_X, ROW(right.index("Button pictures"))); g.advance(0.6)    # Xbox -> PlayStation
        res["GlyphStyle = PlayStation"] = ini_value("Controller", "GlyphStyle") == "1"
        g.menu_click(RIGHT_X, ROW(right.index("Controller buttons"))); g.advance(0.8)   # under the right column
        res["page opens"] = page() == 3
        g.shot(os.path.join(OUT, "controller_rebind_page.png"))
        print("page %d, map %s" % (page(), [pm(i) for i in range(6)]))
        # 2. Reload <- Y (swap with Holster)
        g.menu_click(LEFT_X, PROW(RELOAD)); g.advance(0.4); settle()
        c = cap(); print("capture after click: %s" % (None if c is None else "%#x" % c))
        res["click arms the capture"] = c is not None and c & 0xff == RELOAD + 1
        pad(Y, 0.8)
        print("Reload %s Holster %s ini %s" % (pm(RELOAD), pm(HOLSTER), ini_map()))
        im = ini_map()
        res["Reload = Y, Holster keeps LB"] = pm(RELOAD) == Y and pm(HOLSTER) == LB and im.get("Reload") == "Y"
        # 3. the same lone button again clears
        g.menu_click(LEFT_X, PROW(RELOAD)); g.advance(0.4); settle(); pad(Y, 0.8)
        res["same button clears"] = pm(RELOAD) == 0 and ini_map().get("Reload") == "None"
        # 4. A is bindable; Action takes Drop's old B
        g.menu_click(LEFT_X, PROW(DROP)); g.advance(0.4); settle(); pad(A, 0.8)
        print("Drop %s Action %s page %d" % (pm(DROP), pm(ACTION), page()))
        res["Drop = A, Action swapped to B, page stays"] = pm(DROP) == A and pm(ACTION) == B and page() == 3
        # 5. keyboard: Esc keeps, Backspace clears
        g.menu_click(LEFT_X, PROW(FIRE)); g.advance(0.4); g.press("esc"); g.advance(0.6)
        res["Esc keeps"] = pm(FIRE) == RT and (cap() or 0) & 0xff == 0 and page() == 3
        g.menu_click(LEFT_X, PROW(FIRE)); g.advance(0.4); g.press("backspace"); g.advance(0.6)
        res["Backspace clears"] = pm(FIRE) == 0 and ini_map().get("Fire") == "None"
        # 6. B closes the page (back to Mod & controller)
        pad(B, 1.0)
        res["B back to Mod & controller"] = page() == 2 and opt() & 0xf == 3
        g.plugin_call(asi, "c47menu_fake_pad", (0xffffffff, 0, 0))
        res["alive"] = g.alive()
    finally:
        g.close()
    print(res)
    ok = all(res.values()) and len(res) == 10
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
