"""Live smoke test for feature derringer_sounds: C1_4 (a Derringer level) and C3_1, built with the new sound objects and
cloned Derringer states, start headless; 47 gets every weapon (giveall) and fires 3 times; the game keeps running
(the engine parsed the new Pack.WAV / SPK). Sound itself can't be heard headless (see test_extra_sounds.py).
python tests/test_derringer_live.py   exit 0 = pass
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless

RUN_ALONE = False
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def main():
    ok = True
    for lvl in ("C1_HongKong/C1_4.zip", "C3_BudapestHotel/C3_1.zip"):
        g = headless.Game(lvl, lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
        try:
            g.advance(2.0)
            for _ in range(3):
                headless.u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2)
                headless.u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320); g.advance(0.7)
            g.advance(1.0); alive = g.hero() != 0
        finally:
            g.close()
        print("  %s: running after 3 shots: %s" % (lvl, alive)); ok = ok and alive
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
