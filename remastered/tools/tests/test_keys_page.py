"""Automated headless test: the "All mod keys" page lists every key the mod adds or changes, with the REAL current
binding (owner, 2026-12-06; c47menu keys_page.rs, options.rs page 4).

1. Source check (no game): every `...Key` ini name the c47menu sources read (b"...Key\\0", and [Coin] Key) must map
   to a page row in KEY_ROWS below - a new key in the code without a row here (and on the page) fails.
2. Game (a private c47menu.ini with NON-default keys: CameraDistanceKey G, HUDToggleKey F7, CrouchKey Shift, coin on
   with U, Lean on): Options > Mouse & Keyboard > More settings > All mod keys opens; the page's rows
   (c47menu_keys_page) hold every expected row with the key the ini / the default gives, and the game's own keys the
   mod changes (Holster, Fire mode, Context menu, Lean) name the player's Hitman.cfg key. The page is drawn
   (screenshot tools/test-results/keys_page.png; text pixels in both columns). A click on "Camera distance" then J
   rebinds it there (page, plugin, ini).   exit 0 = pass
"""
import contextlib
import os, sys, re, glob, shutil, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "OptionsRows", "0")]   # tests/mutate.py: lib.rs:699 op_init (batch 6 notes; the rows export itself has no switch)
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "keys_page_plugin")
SRC = os.path.join(os.path.dirname(TOOLS), "plugins", "c47menu", "src")
KEYS_SCREEN = (207, 250)
MORE = (547, 96 + 26 + 19 * 11 + 9)          # the Item keys panel's last row: "More settings >"
# Mod & controller page, controller column: its items come from options.rs (PAGE_MOD col 1), then
# "Controller buttons >" and "All mod keys >" (hard-coded rows missed each time a row was added)
_OPT_SRC = open(os.path.join(os.path.dirname(TOOLS), "plugins", "c47menu", "src", "options.rs"), encoding="utf-8").read()
_MOD = _OPT_SRC[_OPT_SRC.index("const PAGE_MOD"):]; _MOD = _MOD[:_MOD.index("];")]
MOD_COL1_ITEMS = len([c for c in re.findall(r'col: (\d)', _MOD) if c == "1"])
ALL_KEYS = (450, 90 + 16 * (MOD_COL1_ITEMS + 1) + 8)   # under "Controller buttons >"

# ini name -> (page row label, default VK or None = not a single key)
KEY_ROWS = {
    "FirstPersonKey": ("First person", 0x70), "CameraModeKey": ("Camera mode", 0x71),
    "CameraUnlockKey": ("Camera unlock (orbit)", 0x72), "CameraDistanceKey": ("Camera distance", 0x56),
    "ShoulderSwapKey": ("Switch shoulder", 0x48), "LaptopInventoryKey": ("Laptop inventory", 0x49),
    "HUDToggleKey": ("Show / hide HUD", 0x73), "CheckpointSaveKey": ("Quicksave", 0x74),
    "CheckpointLoadKey": ("Quickload", 0x78), "SaveMenuKey": ("Save / load screen", 0x75),
    "QuickRestartKey": ("Restart (press twice)", 0x7a), "CrouchKey": ("Crouch (hold)", 0x11),
    "DragKey": ("Drag body", 0x42), "TakeClothesKey": ("Take clothes", 0x54), "BulletTimeKey": ("Focus (slow-mo)", 0x46),
    "FastForwardKey": ("Fast forward (hold)", 0x04),   # middle mouse (12-23)
    "JumpKey": ("Jump", 0xa4),                           # jump.rs, Left Alt (12-23)
    "DualKey": ("Dual weapons (with a slot)", 0x09),
    **{"Quick%dKey" % i: ("Weapon slots", None) for i in range(1, 8)},
    "Quick8Key": ("Binoculars", 0x39),                   # playtest 018: 9 = binoculars (quick slot 8)
    "OverlayKey": ("Debug overlay (Ctrl+Shift)", None),  # only with [Menu] PlaytestDebug=1
    "SnapshotKey": ("Playtest snapshot", None),          # only with [Menu] PlaytestDebug=1
    "GradeToggleKey": ("Colour grade on / off", 0x76),   # colour grade debug keys (Ctrl+F8 = CRT preset)
    "GradeStrengthKey": ("Grade strength / CRT", 0x77),
    "PerfOverlayKey": ("Performance readout", 0x50),    # perf.rs, P (2026-12-20)
    "DrawDistanceLessKey": ("Draw distance: less", 0xdb), "DrawDistanceMoreKey": ("Draw distance: more", 0xdd),   # draw_dist.rs, [ ]
    "Coin.Key": ("Throw a coin", 89),                   # only with [Coin] Enabled=1
}
# the game's own actions the mod changes: Hitman.cfg action -> row (only listed when the feature is on)
CFG_ROWS = {"EmptyHands": "Holster", "ToggleWeaponMode": "Fire mode (semi / auto)", "DoAction": "Context menu (hold)",
            "LeanOutLeft": "Lean left", "LeanOutRight": "Lean right"}
FIXED = {"Run on / off": "Caps Lock", "Turn left / right": "Mouse 4 / 5", "Next / previous item": "Mouse wheel"}

# the plugin's own key names (options.rs vk_name) for what the test uses
VK_NAMES = {0x04: "MMB", 0x09: "Tab", 0x10: "Shift", 0x11: "Ctrl", 0xa4: "L Alt", 0xdb: "[", 0xdd: "]", **{0x70 + i: "F%d" % (i + 1) for i in range(12)},
            **{c: chr(c) for c in range(0x30, 0x3a)}, **{c: chr(c) for c in range(0x41, 0x5b)}}
SC_NAMES = {2: "1", 3: "2", 4: "3", 5: "4", 6: "5", 7: "6", 8: "7", 9: "8", 10: "9", 11: "0", 16: "Q", 17: "W", 18: "E",
            19: "R", 20: "T", 21: "Y", 22: "U", 23: "I", 24: "O", 25: "P", 30: "A", 31: "S", 32: "D", 33: "F", 34: "G",
            35: "H", 36: "J", 37: "K", 38: "L", 44: "Z", 45: "X", 46: "C", 47: "V", 48: "B", 49: "N", 50: "M"}

def source_keys():
    names = set()
    for f in glob.glob(os.path.join(SRC, "*.rs")):
        t = open(f, encoding="utf-8", errors="replace").read()
        names |= set(re.findall(r'b"([A-Za-z0-9]+Key)\\0"', t))
        if re.search(r'b"Coin\\0"[^;]*b"Key\\0"', t): names.add("Coin.Key")
    return names

def cfg_key(action):
    t = open(os.path.join(headless.GAME, "Hitman.cfg"), encoding="latin-1").read()
    m = re.findall(r'<Mapping Action="%s">\s*<Key SCode="(\d+)"' % action, t)
    return SC_NAMES.get(int(m[-1])) if m else None          # listed more than once: the game uses the last

def main():
    res = {}
    # 1. sources
    names = source_keys()
    missing = sorted(n for n in names if n not in KEY_ROWS)
    print("ini key names in the sources: %d; without a page row: %s" % (len(names), missing))
    res["every source key has a row"] = not missing and len(names) >= 20
    # 2. game
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(os.path.join(G.PLUGINS, "c47menu.asi"), os.path.join(PLUG, "c47menu.asi"))
    custom = {"CameraDistanceKey": 0x47, "HUDToggleKey": 0x76, "CrouchKey": 0x10}
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nLean=1\n" + "".join("%s=%d\n" % (k, v) for k, v in custom.items() if k != "HUDToggleKey")
                + "[HUD]\nHUDToggleKey=%d\n[Coin]\nEnabled=1\nKey=85\n" % custom["HUDToggleKey"])
    cfg = os.path.join(headless.GAME, "Hitman.cfg"); cfg_keep = open(cfg, "rb").read()   # the plugin writes key changes here: put it back
    keys = contextlib.ExitStack()    # the plugin takes its keys from Hitman.cfg (native keys): bind there, restored at the end
    keys.enter_context(headless.cfg_keys({"RRCameraDistance": 0x47, "RRHideHUD": 0x76, "RRCrouch": 0x10}))
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True, plugins=[asi])
    try:
        def opt(): return g.plugin_call(asi, "c47menu_options")
        def page(): return g.plugin_call(asi, "c47menu_page") & 0xf
        G.boot(g)
        for _ in range(3):
            g.menu_click(*G.OPTIONS); g.advance(1.5); g.menu_click(*KEYS_SCREEN); g.advance(1.5)
            print("  options attempt: screen %d" % (opt() & 0xf))
            if G.wait_opt(opt, 3): break
            g.press("esc"); g.advance(1.0); g.press("esc"); g.advance(1.0)
        g.menu_click(*MORE); g.advance(1.0)
        p2 = page()
        g.menu_click(*ALL_KEYS); g.advance(1.0)
        p4 = page()
        img = g.shot(os.path.join(OUT, "keys_page.png"))
        buf = g.remote.alloc(b"\0" * 4096)
        n = g.plugin_call(asi, "c47menu_keys_page", (buf, 4096))
        text = g.p.read(buf, 4096).split(b"\0")[0].decode("latin-1")
        rows = dict(l.split("=", 1) for l in text.split("\n") if "=" in l)
        print("pages: More settings -> %d, All mod keys -> %d; %d rows:" % (p2, p4, n))
        for k, v in rows.items(): print("   %-28s %s" % (k, v))
        res["page opens"] = p2 == 2 and p4 == 4
        bad = []
        for name, (label, dflt) in KEY_ROWS.items():
            if name in ("SnapshotKey", "OverlayKey"): continue
            if name.startswith("Quick"):
                if not rows.get("Weapon slots"): bad.append("Weapon slots")
                continue
            vk = custom.get(name, 85 if name == "Coin.Key" else dflt)
            want = VK_NAMES.get(vk)
            if rows.get(label) != want: bad.append("%s: %r, want %r" % (label, rows.get(label), want))
        for action, label in CFG_ROWS.items():
            want = cfg_key(action)
            if want is None or rows.get(label) != want: bad.append("%s: %r, want %r (Hitman.cfg %s)" % (label, rows.get(label), want, action))
        for label, want in FIXED.items():
            if rows.get(label) != want: bad.append("%s: %r, want %r" % (label, rows.get(label), want))
        print("wrong or missing:", bad)
        res["every key, current binding"] = not bad
        # rebind on the page: click "Camera distance", press J -> the page, the plugin and the ini.
        # The row is clicked where the plugin drew it (c47menu_op_rows: page row i = id 200 + i, menu 640x480 units),
        # as test_native_keys_clear does. A fixed 16 px row pitch hit the row below once the page reached 31 rows
        # (13.6 px each since the Performance readout row, d80ed59) and rebound Switch shoulder instead (Q13).
        names = [l.split("=", 1)[0] for l in text.split("\n") if "=" in l]
        i = names.index("Camera distance")
        m = g.plugin_call(asi, "c47menu_op_rows", (buf, 100, 0))
        v = struct.unpack("<%df" % (5 * min(m, 100)), g.p.read(buf, 20 * min(m, 100)))
        rects = {int(v[5 * k]): v[5 * k + 1:5 * k + 5] for k in range(min(m, 100))}
        if 200 + i in rects:
            x0, y0, x1, y1 = rects[200 + i]
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            print("Camera distance = page row %d of %d, drawn at (%.1f, %.1f)-(%.1f, %.1f); click (%.1f, %.1f)" % (
                i, len(names), x0, y0, x1, y1, cx, cy))
            g.menu_click(cx, cy); g.advance(0.5)
        else:                         # nothing drawn there to click: the capture stays unarmed -> FAIL below
            print("no drawn rect for page row %d (Camera distance): row ids %s - nothing clicked" % (i, sorted(rects)))
        waiting = (opt() >> 12) & 0xf
        headless.Game.KEYS.setdefault("j", (0x4a, 0x24))
        g.press("j"); g.advance(0.5)
        n2 = g.plugin_call(asi, "c47menu_keys_page", (buf, 4096))
        rows2 = dict(l.split("=", 1) for l in g.p.read(buf, 4096).split(b"\0")[0].decode("latin-1").split("\n") if "=" in l)
        inis = open(os.path.join(PLUG, "c47menu.ini"), encoding="latin-1").read()
        print("rebind: capture armed %d, Camera distance now %r, ini %s" % (waiting, rows2.get("Camera distance"),
              [l for l in inis.split("\n") if l.startswith("CameraDistanceKey")]))
        res["rebind on the page"] = waiting != 0 and rows2.get("Camera distance") == "J" and "CameraDistanceKey=74" in inis
        a = np.asarray(img.convert("L"), dtype=int)
        def lit(x0, y0, x1, y1):
            (X0, Y0), (X1, Y1) = g.menu_px(x0, y0, img.size), g.menu_px(x1, y1, img.size)
            return int((a[Y0:Y1, X0:X1] < 215).sum())          # the grey row text on the white page
        l, r = lit(36, 90, 312, 306), lit(332, 90, 604, 306)
        foot = lit(20, 401, 620, 404)                                 # just under the page: nothing of ours there
        print("text pixels: left column %d, right column %d" % (l, r))
        res["page drawn"] = l > 800 and r > 800
        res["alive"] = g.alive()
    finally:
        g.close()
        open(cfg, "wb").write(cfg_keep)
        keys.close()
    for k, v in res.items(): print("%-30s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
