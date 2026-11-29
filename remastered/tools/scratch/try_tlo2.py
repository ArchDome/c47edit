"""Scratch: [track-link + 0x44] -> object (vt 0x1ffe48?) position at +0x8, for every character; do they move?"""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re"))
import headless

g = headless.Game("C1_4", cmds=["god 1", "invisible 1"], lock=True)
try:
    dlc = g.p.modules()["hitmandlc.dlc"]
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    tlos = []
    for i, p in enumerate(raw):
        if not p or p == 0xffffffff: continue
        try:
            if g.p.u32(int(p)) == dlc + 0x20a998: tlos.append((i, int(p)))
        except OSError: pass
    def pos(t):
        o = g.p.u32(t + 0x44)
        if not o: return None, None
        return g.p.u32(o) - dlc, np.array(struct.unpack("<3f", g.p.read(o + 8, 12)))
    a = [pos(t) for i, t in tlos]; g.step(240); b = [pos(t) for i, t in tlos]
    from collections import Counter
    print("classes at +0x44:", Counter(hex(x[0]) if x[0] is not None else None for x in a).most_common(5))
    moved = 0
    for (i, t), (vt, p0), (_, p1) in zip(tlos, a, b):
        if p0 is None: continue
        d = np.linalg.norm(p1 - p0)
        moved += d > 30
        if d > 30 or i == tlos[0][0]: print("index %5d %s -> %s moved %.0f cm" % (i, np.round(p0), np.round(p1), d))
    print(moved, "of", len(tlos), "moved > 30 cm in 8 s")
finally:
    g.close()
