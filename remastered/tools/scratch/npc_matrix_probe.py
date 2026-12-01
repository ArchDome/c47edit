"""Probe (saves.rs): where is a LIVING character's rotation? checkpoint.rs places bodies with vfunc 0x5a0(track-link
+0x8c4 matrix, geometry +8 pos); for living ones that matrix gave NaN positions (test_saves). Prints, per character,
the 3x3 at track-link +0x8c4 and candidates in its geometry object (+0x44 -> +0x14.., +0x2c..), with how orthonormal
each is. Boots C1_2 directly (DefaultScene-free fast boot)."""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "re"))
import headless

def orth(m):
    m = np.array(m).reshape(3, 3)
    if not np.all(np.isfinite(m)): return 9e9
    return float(np.abs(m @ m.T - np.eye(3)).max())

g = headless.Game("C1_2", lock=True, timeout=90)
try:
    g.advance(5)
    for t in g.characters()[:12]:
        nm = g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 40); par = g.p.u32(t + 0x44)
        dead = g.p.read(t + 0x76e, 1)[0]
        row = ["%-26s dead %d" % (nm, dead), "tlo+8c4 %.3f" % orth(struct.unpack("<9f", g.p.read(t + 0x8c4, 36)))]
        for off in range(0x10, 0x70, 4):
            e = orth(struct.unpack("<9f", g.p.read(par + off, 36)))
            if e < 0.01: row.append("geom+%#x %.4f" % (off, e))
        print("  ".join(row))
finally:
    g.close()
