"""Probe (saves): what marks 47 as stuck after a placement? Fresh C1_4 (walk_c1_4's start), 47 placed at the bar trap
spot (-1609, 114, 3938) and at a free spot 20 cm +x of it; his object (0x3200 bytes) idle 2 s after each, then after
W held 1 s; the 4-byte fields that tell trapped from free (same in both trapped samples, different from both free
ones), as ints and floats."""
import os, sys, struct
WT = r"J:\GameDev\C47-wt\walkthrough\tools"
sys.path.insert(0, os.path.join(WT, "re")); sys.path.insert(0, os.path.join(WT, "tests"))
MINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import numpy as np, walk_c1_4 as W
import test_checkpoint as tc
W.ASI = os.path.join(os.path.dirname(MINE), "mod", "assets", "plugins", "c47menu.asi"); g, call = W.start_game()
try:
    w = W.Walk(g, call); w.run(2)
    snaps = {}
    for tag, dx in (("trap", 0.0), ("free", 20.0), ("trap2", 0.0), ("free2", 20.0)):
        tc.move(g, g.hero(), np.array([-1609.0 + dx, 114.0, 3938.0])); w.run(2)
        a = g.p.read(g.hero(), 0x3200)
        g.hold("forward", 1.0); b = g.p.read(g.hero(), 0x3200); p = np.round(g.hero_pos())
        snaps[tag] = (a, b); print(tag, "after W at", p)
        tc.move(g, g.hero(), np.array([-1300.0, 114.0, 3800.0])); w.run(1)
    def u(buf, o): return struct.unpack_from("<I", buf, o)[0]
    for k in (0, 1):
        print("== %s" % ("idle" if k == 0 else "W held"))
        for o in range(0, 0x3200, 4):
            t1, t2, f1, f2 = (u(snaps[x][k], o) for x in ("trap", "trap2", "free", "free2"))
            if t1 == t2 and f1 == f2 and t1 != f1:
                print("  +%#06x trap %08x free %08x  (float %g / %g)" % (o, t1, f1, struct.unpack("<f", struct.pack("<I", t1))[0], struct.unpack("<f", struct.pack("<I", f1))[0]))
finally:
    g.close()
