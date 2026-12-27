"""Automated headless test: binoculars show the distance to what they point at, in metres (c47menu bino_dist.rs,
[Menu] BinoDistance=1; owner playtest 038). Off by default since 041 (Q31), so this test turns it on in its own ini.

C1_2, giveall, binoculars up the player's way (9 = quick slot 8, click to take, click to use; Q54 unbound the game's
Binoculars action, scan code 6, in the mod's Hitman.cfg). The plugin casts a scene ray along the
camera's view each frame and publishes the distance (c47menu_bino_dist[0], f32 cm; -1 = nothing hit) and draws it.
  1. a reading > 0 and < 300 m exists while the binoculars are up (readouts drawn count rises);
  2. known distance: 47 walks forward 400 cm (ScopeMove: the view follows him); the reading must drop by the way he
     walked along the view (his move projected on the viewing direction = the straight-ahead component, within 10 %);
  3. screenshot test-results/bino_distance.png (the readout under the centre of the haze view);
  4. (informational) lowers the binoculars with a click (use again) and reports whether readouts stopped.
`--stock`: without the plugin (expected to FAIL: no export).
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from pe_util import Bin
import numpy as np
import test_scope_zoom as Z

MUTATE = [("ini", "c47menu", "Menu", "BinoDistance", "0")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True
LOG_OK = ["binoculars could not be lowered"]   # informational: lowering is reported, not judged (see below)

def main():
    stock = "--stock" in sys.argv
    os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True)
    Z.INI += "BinoDistance=1\n"                                # default off since playtest 041 (Q31)
    asi = Z.plugin()
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[] if stock else [asi])
    checks = {}
    try:
        g.advance(2)
        b = Bin(Z.ASI)
        va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_bino_dist"] - b.base if "c47menu_bino_dist" in b.exports and not stock else None
        rd = lambda: struct.unpack("<fI", g.p.read(va, 8)) if va else (0.0, 0)
        held = Z.raise_binoculars(g); g.advance(0.5)     # 9, click, click (Q54: the stock Binoculars action is unbound)
        d0, n0 = rd(); p0 = np.array(g.hero_pos())
        print("binoculars up (held %s): reading %.0f cm, %d readouts" % (held, d0, n0))
        checks["reading present"] = va is not None and 50 < d0 < 30000 and n0 > 0
        g.shot(os.path.join(TOOLS, "test-results", "bino_distance.png"))
        g.hold("forward", 1.0); g.advance(1.0)
        d1, n1 = rd(); p1 = np.array(g.hero_pos())
        walked = float(np.linalg.norm((p1 - p0)[[0, 2]]))
        drop = d0 - d1
        print("walked %.0f cm -> reading %.0f cm (dropped %.0f)" % (walked, d1, drop))
        checks["drops by the way walked (10%)"] = walked > 100 and abs(drop - walked) <= 0.1 * walked + 15
        g.shot(os.path.join(TOOLS, "test-results", "bino_distance_walked.png"))
        # lower them the player's way: a click uses the binoculars again (Esc is not tried: it opens the pause menu,
        # which also stops the readouts and would read as "lowered")
        import test_quick_items as Q
        Q.click(g); g.advance(1.5)
        n2 = rd()[1]; g.advance(1.0); n3 = rd()[1]
        print("binoculars down with a click: readouts stopped" if n3 == n2 else
              "binoculars could not be lowered by a click (readouts %d -> %d)" % (n2, n3))
        # informational only (not judged)
        checks["alive"] = g.alive()
    finally:
        g.close()
    for k, v in checks.items(): print("%-36s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()) and bool(checks); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
