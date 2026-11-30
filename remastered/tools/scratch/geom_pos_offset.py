"""Probe: where does a geom keep the world position its vfunc 0x198 returns? (C1_4 garbage cans / bottles)"""
import os, sys, struct
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(T, "re")); sys.path.insert(0, T); sys.path.insert(0, os.path.join(T, "tests"))
import headless, test_glass_gravity as G
import numpy as np
g = headless.Game("C1_4", lock=True, cmds=["god 1", "invisible 1"])
try:
    g.advance(1.0)
    dlc = g.p.modules()["hitmandlc.dlc"]
    bs = G.find_bodies(g, dlc); ps = G.positions(g, bs)
    for b, p in zip(bs, ps):
        geom = g.p.u32(b + 8); raw = g.p.read(geom, 0x400)
        f = np.frombuffer(raw[:0x400], dtype="<f4")
        hits = [4 * i for i in range(len(f) - 2) if abs(f[i] - p[0]) < 0.5 and abs(f[i + 1] - p[1]) < 0.5 and abs(f[i + 2] - p[2]) < 0.5]
        print("geom %08x pos %s offsets %s" % (geom, np.round(p[:3]), [hex(h) for h in hits]))
finally:
    g.close()
