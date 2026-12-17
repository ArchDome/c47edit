"""Probe (saves): the +0x3c flags of world 'Item' wrappers (class 0xfec78fc) in C1_2 (visible items) and C1_4 (the
hidden SuperBowl / FigureJade: 0x4080402) - which bit says hidden?"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
import test_saves_c1_4 as t14
row = int(sys.argv[1]) if len(sys.argv) > 1 else 2
g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[tc.ASI])
try:
    t14.to_level(g, row=row); tc.run(g, 3.0)
    vt = g.p.modules()["hitmandlc.dlc"] + (0x0fec78fc - 0x0fcc0000)
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    for p in raw:
        p = int(p)
        if p < 0x10000 or p == 0xffffffff: continue
        try:
            if g.p.u32(p) != vt: continue
            n = g.p.cstr(g.p.u32(p + 0x34), 40); par = g.p.cstr(g.p.u32(g.p.u32(p + 0x44) + 0x34), 40)
            print("%-22s parent %-26s flags %#010x" % (n, par, g.p.u32(p + 0x3c)))
        except Exception: pass
finally:
    g.close()
