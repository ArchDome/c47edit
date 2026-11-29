"""Scratch: find 47's object via the SysMem ref tables (vtable of the player class) and locate his position."""
import os, sys, time, struct
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import headless
g = headless.Game("C1_4", cmds=["god 1", "invisible 1"])
try:
    time.sleep(1)
    mods = g.p.modules(); dlc = mods["hitmandlc.dlc"]
    sm = g.p.u32(g._globals()["?g_pSysMem@@3PAVZSysMem@@A"])
    ptrs = g.p.u32(sm + 0xd)
    raw = np.frombuffer(g.p.read(ptrs, 0x40000 * 4), dtype="<u4")
    vt_hero = dlc + (0xfec9eb4 - 0xfcc0000)
    vts = {}
    found = []
    for i, p in enumerate(raw):
        if p == 0: continue
        try: v = g.p.u32(int(p))
        except OSError: continue
        if v == vt_hero: found.append((i, int(p)))
    print("objects with the player vtable:", [(i, hex(p)) for i, p in found])
    for i, p in found:
        blob = np.frombuffer(g.p.read(p, 0x4000), dtype="<f4")
        g.hold("forward", 1.0)
        blob2 = np.frombuffer(g.p.read(p, 0x4000), dtype="<f4")
        ch = [(k * 4, float(blob[k]), float(blob2[k])) for k in range(len(blob)) if np.isfinite(blob[k]) and np.isfinite(blob2[k]) and blob[k] != blob2[k] and 50 < abs(blob[k]) < 100000]
        print("changed big floats after walking:", ch[:20])
finally:
    g.close()
