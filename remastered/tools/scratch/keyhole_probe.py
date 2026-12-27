"""Probe for keyhole peeking: C1_4's doors (world matrix + position), 47's start. Prints the closed doors nearest 47.
python tools/scratch/keyhole_probe.py [level]"""
import os, sys, struct, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import numpy as np
import headless
from test_doors_stay_open import doors, LEVELS

def world(g, o):
    m = g.remote.alloc(bytes(64)); p = g.remote.alloc(bytes(16))
    g.remote.call(g.p.u32(g.p.u32(o) + 0x190), (m, p), this=o)
    return np.array(struct.unpack("<16f", g.p.read(m, 64))), np.array(struct.unpack("<3f", g.p.read(p, 12)))

lv = sys.argv[1] if len(sys.argv) > 1 else "C1_4"
g = headless.Game(LEVELS[lv], lock=True, timeout=200, cmds=["god 1", "invisible 1"], plugins=[])
try:
    g.advance(3.0)
    h = np.array(g.hero_pos()); print("47", np.round(h).tolist(), "yaw", round(g.hero_yaw(), 1))
    rows = []
    for d, nm in doors(g):
        geo = g.p.u32(d + 0x91); m, p = world(g, geo)
        rows.append((np.linalg.norm(p - h), d, nm, g.p.u32(d + 0x7d), g.p.read(d + 0x1d, 1)[0], p, m))
    rows.sort(key=lambda r: r[0])
    for dist, d, nm, st, lk, p, m in rows[:25]:
        print("%6.0f %-30s st %d lk %d pos %s r0 %s r1 %s r2 %s extra %s" % (dist, nm, st, lk, np.round(p).tolist(),
              np.round(m[0:3], 2).tolist(), np.round(m[3:6], 2).tolist(), np.round(m[6:9], 2).tolist(), np.round(m[9:16], 2).tolist()))
finally:
    g.close()
