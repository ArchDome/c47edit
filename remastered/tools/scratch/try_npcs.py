"""Scratch: which object classes in the ZSysMem table have a character-like position at +0x8e8 (like 47)?"""
import os, sys, struct, collections, math
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re"))
import headless

g = headless.Game("C1_4", cmds=["god 1", "invisible 1"], lock=True)
try:
    dlc = g.p.modules()["hitmandlc.dlc"]
    hero = g.hero(); hp = np.array(g.hero_pos())
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    by_vt = collections.defaultdict(list)
    for i, p in enumerate(raw):
        if not p: continue
        try: vt = g.p.u32(int(p))
        except OSError: continue
        by_vt[vt].append((i, int(p)))
    print("objects:", sum(len(v) for v in by_vt.values()), "classes:", len(by_vt))
    rows = []
    for vt, objs in by_vt.items():
        good = 0; sample = None
        for i, p in objs[:200]:
            try:
                m = struct.unpack("<9f", g.p.read(p + 0x8c4, 36)); pos = struct.unpack("<3f", g.p.read(p + 0x8e8, 12))
            except OSError: continue
            rownorm = [m[0] ** 2 + m[1] ** 2 + m[2] ** 2, m[3] ** 2 + m[4] ** 2 + m[5] ** 2]
            if all(math.isfinite(v) for v in pos + m) and all(abs(r - 1) < 1e-3 for r in rownorm) and max(map(abs, pos)) < 1e6:
                good += 1; sample = sample or (i, p, pos)
        if good:
            rows.append((vt - dlc if dlc <= vt < dlc + 0x400000 else vt, len(objs), good, sample))
    for vt, n, good, s in sorted(rows, key=lambda r: -r[2])[:15]:
        print("vtable %#x: %d objects, %d with a matrix+position; e.g. index %d pos %s" % (vt, n, good, s[0], np.round(s[2], 1)))
    print("47:", np.round(hp, 1))
finally:
    g.close()
