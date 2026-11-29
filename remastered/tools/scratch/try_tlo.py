"""Scratch: from each track-link object (HitmanDlc vtable RVA 0x20a998, one per scripted character), follow pointers
(two levels) to a float triple near the C1_4 stairs guard's post. Prints the pointer path that leads there."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re"))
import headless

TARGET = np.array([456.0, 701.0, 11335.0])
g = headless.Game("C1_4", cmds=["god 1", "invisible 1"], lock=True)
try:
    g.step(30)
    dlc = g.p.modules()["hitmandlc.dlc"]
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    tlos = []
    for p in raw:
        if not p or p == 0xffffffff: continue
        try:
            if g.p.u32(int(p)) == dlc + 0x20a998: tlos.append(int(p))
        except OSError: pass
    print(len(tlos), "track-link objects")
    def near(addr, size):
        try: a = np.frombuffer(g.p.read(addr, size), dtype="<f4")
        except OSError: return []
        out = []
        for k in range(len(a) - 2):
            v = a[k:k + 3].astype(np.float64)
            if np.all(np.isfinite(v)) and np.linalg.norm(v - TARGET) < 100: out.append((4 * k, np.round(v, 1)))
        return out
    for t in tlos:
        for off, v in near(t, 0x1000): print("tlo %#x +%#x %s" % (t, off, v))
        ints = np.frombuffer(g.p.read(t, 0x400), dtype="<u4")
        for k, p in enumerate(ints):
            if not (0x10000 < p < 0x7fff0000): continue
            for off, v in near(int(p), 0x1000):
                try: vt = g.p.u32(int(p)) - dlc
                except OSError: vt = -1
                print("tlo %#x +%#x -> %#x (vt %#x) +%#x %s" % (t, 4 * k, p, vt, off, v))
finally:
    g.close()
