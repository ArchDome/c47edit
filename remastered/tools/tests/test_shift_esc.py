"""Automated headless test: Shift+Esc no longer restarts the level (playtest 006; c47menu window.rs).

The stock key table binds VK_ESCAPE+VK_SHIFT to "QuitLevel" (HitmanDlc 0xfee5068). C1_2, c47menu: hold Shift, press
Esc, let go; 3 s later the game log has no scene switch and 47 is the same object. `--stock`: without the plugin
(expected to FAIL: the level goes).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
MUTATE = [("no_plugin", "c47menu")]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)   # window.rs swallows Shift+Esc unconditionally: no ini key

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    ok = False
    try:
        g.capture_log(); g.advance(2.0); g.take_log()
        hero = g.hero()
        g.key_down("run"); g.step(3); g.press("esc"); g.step(3); g.key_up("run"); g.advance(3.0)
        scenes = [l.rstrip() for l in g.take_log() if "Scene" in l]
        try: same = g.hero() == hero
        except Exception: same = False
        print("after Shift+Esc: scene lines %s; same 47: %s" % (scenes, same))
        ok = not scenes and same and g.alive()
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
