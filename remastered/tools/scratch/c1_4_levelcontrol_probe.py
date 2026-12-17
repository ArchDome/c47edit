"""Probe (saves, C1_4 progress): find the C1_4 LevelControl (the object whose vtable holds the level's message
handler HitmanDlc 0x0fcfa190 - slot at 0x0feb24c0) and print its poison-action flags +0x1d8 / +0x1d9 and the refs
around (+0x1da.. +0x20a)."""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
import test_saves_c1_4 as t14
g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[tc.ASI])
try:
    t14.to_level(g); tc.run(g, 3.0)
    d = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000
    slot = 0x0feb24c0 + d
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    for p in raw:
        p = int(p)
        if p < 0x10000 or p == 0xffffffff: continue
        try: vt = g.p.u32(p)
        except OSError: continue
        if 0 <= slot - vt < 0x800:
            print("object %#x vtable %#x (VA %#x), handler slot +%#x" % (p, vt, vt - d, slot - vt))
            b = g.p.read(p + 0x1d8, 0x36)
            print("  +0x1d8 %d +0x1d9 %d; dwords +0x1da..:" % (b[0], b[1]), [hex(x) for x in struct.unpack_from("<13I", b, 2)])
finally:
    g.close()
