"""Automated headless test: key hints follow the last device (c47menu pad_game.rs LAST_PAD + hints.rs; re-controller.md
stage 3/4).

C1_2 started the real way (main menu -> level list -> laptop start), c47menu + c47hud copied with their own inis:
[Controller] GlyphStyle=1 (PlayStation names), no [ControllerMap] (Drag = the left stick click, Take clothes unbound).
1. Keyboard last: the level's texts read "Take clothes (T)" and "Drag (B)" (hints.rs, as before).
2. Right stick nudged (fake pad, no other effect): last device = pad (c47menu_lastpad 1), the texts are rewritten in
   place: "Drag (L3)" (PlayStation name of LS); "Take clothes (T)" stays (no pad button bound: the key still works).
3. A keyboard key (K, unbound) after the grace time: last device = keyboard again, "Drag (B)".
`--stock`: the main checkout's c47menu.asi (no last-device switch) - expected to FAIL.
"""
import os, sys, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G

RUN_ALONE = True
# (no [Controller] Enabled=0 sabotage since a3-camkeys: with Gameplay=1 the pad plays missions without "Controller in
# menus", so the mission hints rightly follow it; the pad off needs Enabled=0 AND Gameplay=0, one ini key per sabotage)
MUTATE = [("ini", "c47menu", "Menu", "KeyHints", "0")]
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "controller_hints_plugins")
STOCK_DIR = r"J:\GameDev\C47\mod\assets\plugins"
headless.Game.KEYS.setdefault("k_key", (0x4b, 0x25))

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True)
    src = STOCK_DIR if stock else G.PLUGINS
    for n in ("c47menu.asi", "c47hud.asi"): shutil.copy2(os.path.join(src, n), os.path.join(PLUG, n))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nKeyHints=1\n[Controller]\nEnabled=1\nGameplay=1\nRumble=0\nGlyphStyle=1\n")
    with open(os.path.join(PLUG, "c47hud.ini"), "w") as f: f.write("[HUD]\nScale=auto\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True,
                      plugins=[asi, os.path.join(PLUG, "c47hud.asi")])
    res = {}
    def hint(i):
        buf = g.remote.alloc(b"\0" * 40)
        n = g.plugin_call(asi, "c47menu_hint_text", (i, buf))
        return g.p.read(buf, n).decode("latin-1") if n else ""
    def lastpad():
        try: return g.plugin_call(asi, "c47menu_lastpad")
        except KeyError: return None
    def run(secs, frames=0):
        end = time.time() + secs; n = 0
        while time.time() < end or n < frames: g.step(1); n += 1; time.sleep(0.02)
    try:
        g.menu_start_level("C1_2"); g.menu_click(503, 413); g.advance(8); g.advance(1.0)
        t0, d0 = hint(0), hint(1)
        print("keyboard: %r %r last pad %s" % (t0, d0, lastpad()))
        res["keyboard: T / B"] = t0 == "Take clothes (T)" and d0 == "Drag (B)" and lastpad() == 0
        # 2. the pad: a right-stick nudge (turns 47 a little, nothing else)
        g.plugin_call(asi, "c47menu_fake_pad2", (20000, 0, 0, 0)); g.plugin_call(asi, "c47menu_fake_pad", (0, 0, 0))
        run(0.25, 6)
        g.plugin_call(asi, "c47menu_fake_pad2", (0, 0, 0, 0)); g.plugin_call(asi, "c47menu_fake_pad", (0, 0, 0))
        run(0.6, 20)
        t1, d1 = hint(0), hint(1)
        print("pad: %r %r last pad %s" % (t1, d1, lastpad()))
        res["pad: Drag (L3), Take clothes keeps T"] = lastpad() == 1 and d1 == "Drag (L3)" and t1 == "Take clothes (T)"
        # 3. a keyboard key after the grace time
        run(0.8, 20)
        g.press("k_key"); run(0.6, 20)
        t2, d2 = hint(0), hint(1)
        print("keyboard again: %r %r last pad %s" % (t2, d2, lastpad()))
        res["keyboard again: Drag (B)"] = lastpad() == 0 and d2 == "Drag (B)"
        g.plugin_call(asi, "c47menu_fake_pad", (0xffffffff, 0, 0))
        res["alive"] = g.alive()
    finally:
        g.close()
    print(res)
    ok = all(res.values()) and len(res) == 4
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
