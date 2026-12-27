"""Automated headless test: Drag and Take clothes rebound in the Item keys panel, the key hints follow (c47menu
options.rs + hints.rs v2, 007).

C1_2 started the real way (main menu -> level list -> laptop start), c47menu + c47hud copied with their own inis.
1. In the mission: the level's locale texts read "Take clothes (T)" and "Drag (B)" (hints.rs).
2. Esc -> Options -> Mouse & Keyboard: "Drag body" -> G, "Take clothes" -> K (c47menu.ini DragKey=71, TakeClothesKey=75).
3. Back in the mission: the same texts now read "Drag (G)" and "Take clothes (K)" (rewritten in place, no new scan).
Screenshot: tools/test-results/rebind_hints_keys.png.
"""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G

RUN_ALONE = True
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "rebind_hints_plugins")
KEYS = (207, 250)
MUTATE = [("ini", "c47menu", "Menu", "KeyHints", "0")]   # tests/mutate.py (lib.rs:657; audit batch 9): coarse, the follow-the-rebind part has no switch
headless.Game.KEYS.setdefault("g_key", (0x47, 0x22))
headless.Game.KEYS.setdefault("k_key", (0x4b, 0x25))
ROW_DRAG, ROW_TAKE = 96 + 26 + 19 * 7 + 9, 96 + 26 + 19 * 8 + 9      # options.rs KP / KROW: the panel's rows 8, 9

def ini(name):
    p = os.path.join(PLUG, name)
    return [l.strip() for l in open(p, encoding="latin-1")] if os.path.exists(p) else []

def main():
    os.makedirs(PLUG, exist_ok=True)
    for n in ("c47menu.asi", "c47hud.asi"): shutil.copy2(os.path.join(G.PLUGINS, n), os.path.join(PLUG, n))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nKeyHints=1\n")
    with open(os.path.join(PLUG, "c47hud.ini"), "w") as f: f.write("[HUD]\nScale=auto\n")
    cfg = os.path.join(headless.GAME, "Hitman.cfg"); cfg_keep = open(cfg, "rb").read()   # the plugin writes key changes here: put it back
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True,
                      plugins=[asi, os.path.join(PLUG, "c47hud.asi")])
    res = {}
    def opt(): return g.plugin_call(asi, "c47menu_options")
    def hint(i):
        buf = g.remote.alloc(b"\0" * 40)
        n = g.plugin_call(asi, "c47menu_hint_text", (i, buf))
        return g.p.read(buf, n).decode("latin-1") if n else ""
    try:
        g.menu_start_level("C1_2"); g.menu_click(503, 413); g.advance(8); g.advance(1.0)
        t0, d0 = hint(0), hint(1); h0 = g.plugin_call(asi, "c47menu_key_hints")
        print("before: %r %r (rewritten %d, scans %d)" % (t0, d0, h0 & 0xffff, h0 >> 16))
        res["hints T / B"] = t0 == "Take clothes (T)" and d0 == "Drag (B)"
        g.press("esc"); g.advance(1.5)
        for _ in range(3):
            g.menu_click(*KEYS); g.advance(1.5)
            if opt() & 0xf == 3: break
        res["keys screen up"] = opt() & 0xf == 3
        g.menu_click(540, ROW_DRAG); g.advance(0.4); g.press("g_key"); g.advance(0.5)
        g.menu_click(540, ROW_TAKE); g.advance(0.4); g.press("k_key"); g.advance(0.5)
        g.shot(os.path.join(OUT, "rebind_hints_keys.png"))
        res["ini written"] = "DragKey=71" in ini("c47menu.ini") and "TakeClothesKey=75" in ini("c47menu.ini")
        g.press("esc"); g.advance(1.5); g.press("esc"); g.advance(1.5)
        t1, d1 = hint(0), hint(1); h1 = g.plugin_call(asi, "c47menu_key_hints")
        print("after: %r %r (rewritten %d, scans %d); ini %s" % (t1, d1, h1 & 0xffff, h1 >> 16,
              [l for l in ini("c47menu.ini") if "Key" in l]))
        res["hints follow: K / G"] = t1 == "Take clothes (K)" and d1 == "Drag (G)"
        res["no new scan"] = (h1 >> 16) == (h0 >> 16)
        res["alive"] = g.alive()
    finally:
        g.close()
        open(cfg, "wb").write(cfg_keep)
    print(res)
    ok = all(res.values()) and len(res) >= 6
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
