"""Automated headless test: Y on the controller toggles bullet time (owner's ideas inbox 2026-12-03; c47menu pad_game.rs PG_SLOWMO
posts the engine's own SlowMotion key, Scroll Lock, which toggles the time scale sysinterface+0x398d between 1.0 and 0.1).

C1_4 straight from its zip, c47menu with the shipped defaults, fake pad: Y tapped -> the time scale is 0.1; tapped again -> 1.0.
`--stock` = without the plugin (expected FAIL).   exit 0 = pass
"""
import os, sys, struct, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Controller", "Gameplay", "0")]    # pad_game.rs:372 PADG_ON 0: no PG_SLOWMO (no_plugin would crash in plugin_call)
Y = 0x8000

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    ok = False
    scale = lambda: struct.unpack("<f", g.p.read(g.sysinterface() + 0x398d, 4))[0]
    def tap():
        if stock: return
        g.plugin_call(ASI, "c47menu_fake_pad", (Y, 0, 0))
        for _ in range(4): g.step(1); time.sleep(0.03)
        g.plugin_call(ASI, "c47menu_fake_pad", (0, 0, 0))
        for _ in range(6): g.step(1); time.sleep(0.03)
    try:
        g.advance(1.5)
        s0 = scale(); tap(); s1 = scale(); tap(); s2 = scale()
        print("time scale: before %.2f, after Y %.2f, after Y again %.2f" % (s0, s1, s2))
        ok = abs(s0 - 1.0) < 0.01 and abs(s1 - 0.1) < 0.02 and abs(s2 - 1.0) < 0.01
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
