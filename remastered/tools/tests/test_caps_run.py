"""Automated headless test: Caps Lock toggles run (owner's ideas inbox 2026-12-03; c47menu caps_run.rs).

C1_4 straight from its zip, c47menu: walking forward for 1 s of game time covers a distance d_walk; Caps Lock pressed (latched,
c47menu_caps_run bit 16) -> the same walk covers clearly more (running); Caps Lock again -> back to the walking distance.
`--stock` = without the plugin (expected FAIL).   exit 0 = pass
"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

MUTATE = [("no_plugin", "c47menu")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
RUN_ALONE = True
headless.Game.KEYS.update({"caps": (0x14, 0x3A)})

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    ok = False
    def walk():
        p0 = g.hero_pos(); g.hold("forward", 1.2); g.advance(0.3); p1 = g.hero_pos()
        return math.hypot(p1[0] - p0[0], p1[2] - p0[2])
    try:
        g.advance(1.5)
        d0 = walk()
        g.press("caps"); g.advance(0.5)
        latched = 0 if stock or ASI not in g.plugin_handles else g.plugin_call(ASI, "c47menu_caps_run") >> 16
        d1 = walk()
        g.press("caps"); g.advance(0.5)
        d2 = walk()
        print("walk %.0f, caps on (latched %d) %.0f, caps off %.0f" % (d0, latched, d1, d2))
        ok = latched == 1 and d1 > d0 * 1.5 and d2 < d1 * 0.75
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
