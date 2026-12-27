"""Automated headless test: the in-mission map key (M, Hitman.cfg ShowMap SCode 50) no longer pushes the engine's ShowMapOnly
laptop (playtest 007: it crashed - StateLocation "Unable to find room for Ground", stack overflow). c47menu lappage.rs
map_redirect turns the key into ShowLaptop with sStateOverride = StateLocation written first (the laptop opens on its map page
like LaptopRemember). The harness cannot open the in-mission laptop with posted keys, so this checks the redirect counter
(c47menu_map_redirects) and that the game survives.

C1_4 with c47menu loaded; M is pressed (tap, then again) and the game must still be alive afterwards and keep stepping.
`--stock` = without the plugin.   exit 0 = pass (game alive, no crash report)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
RUN_ALONE = True
MUTATE = [("no_plugin", "c47menu")]   # map_redirect (lappage.rs) has no ini switch (batch 7: tasks/notes/test-audit-antigravity.md)
headless.Game.KEYS.update({"m": (0x4D, 0x32)})

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    ok = False
    asi = ASI
    try:
        g.advance(1.5)
        for i in range(2):
            g.press("m")
            try: g.advance(2.0)
            except RuntimeError as e: print("game died after M press %d: %s" % (i + 1, e)); break
            print("M press %d: alive=%s" % (i + 1, g.alive()))
        n = g.plugin_call(ASI, "c47menu_map_redirects") if ASI in g.plugin_handles else 0
        print("map key presses redirected: %d" % n)
        # (judged in every mode: the hidden desktop does not reproduce the playtest 007 crash, so "alive" alone passed --stock)
        ok = g.alive() and n >= 1
        os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True)
        if ok: g.shot(os.path.join(TOOLS, "test-results", "map_key.png"))
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
