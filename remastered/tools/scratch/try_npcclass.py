"""Scratch: objects of class 0x1fc95c - how many, positions at +0x250, which move over 5 s."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re"))
import headless
VT = 0x1fc95c
g = headless.Game("C1_4", cmds=["god 1", "invisible 1"], lock=True)
try:
    dlc = g.p.modules()["hitmandlc.dlc"]
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    objs = []
    for i, p in enumerate(raw):
        if not p or p == 0xffffffff: continue
        try:
            if g.p.u32(int(p)) == dlc + VT: objs.append((i, int(p)))
        except OSError: pass
    def pos(p): return np.array(struct.unpack("<3f", g.p.read(p + 0x250, 12)))
    a = [pos(p) for i, p in objs]; g.step(150); b = [pos(p) for i, p in objs]
    print(len(objs), "objects of class %#x" % VT)
    for (i, p), x, y in zip(objs, a, b):
        print("  index %5d  %s  moved %.0f cm" % (i, np.round(x, 0), np.linalg.norm(y - x)))
    # a matrix right before the position?
    i, p = objs[0]
    print("floats before +0x250:", np.round(np.frombuffer(g.p.read(p + 0x220, 0x30), dtype="<f4"), 3))
finally:
    g.close()
