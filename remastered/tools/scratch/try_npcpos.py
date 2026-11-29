"""Scratch: where does a standing guard keep his position? Find float triples near the C1_4 stairs guard's post,
then the object (from the ZSysMem table) that contains each hit."""
import os, sys, struct, bisect
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re"))
import headless, mem

TARGET = np.array([456.0, 701.0, 11335.0])
g = headless.Game("C1_4", cmds=["god 1", "invisible 1"], lock=True)
try:
    g.step(30)
    dlc = g.p.modules()["hitmandlc.dlc"]
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    objs = sorted(set(int(p) for p in raw if p))
    hits = []
    for base, size, typ in mem.regions(g.p):
        if typ == 0x40000 or size > 96 << 20: continue
        try: a = np.frombuffer(g.p.read(base, size), dtype="<f4")
        except OSError: continue
        n = len(a) - 2
        with np.errstate(invalid="ignore"):
            m = (np.abs(a[:n] - TARGET[0]) < 60) & (np.abs(a[1:n + 1] - TARGET[1]) < 120) & (np.abs(a[2:n + 2] - TARGET[2]) < 60)
        for i in np.nonzero(m)[0]: hits.append((base + 4 * int(i), a[i:i + 3].copy()))
    print(len(hits), "hits")
    for addr, v in hits[:40]:
        k = bisect.bisect_right(objs, addr) - 1
        o = objs[k] if k >= 0 else 0
        vt = g.p.u32(o) if o else 0
        off = addr - o
        tag = ("object vt %#x +%#x" % (vt - dlc, off)) if o and off < 0x4000 else "not in a table object"
        print("%08x %s  %s" % (addr, np.round(v, 1), tag))
finally:
    g.close()
