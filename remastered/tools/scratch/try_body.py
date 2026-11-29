"""Scratch: what does the victim's script ref point to, and where is its position?"""
import os, sys, time, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "re")); sys.path.insert(0, os.path.join(HERE, "..", "tests")); sys.path.insert(0, os.path.join(HERE, ".."))
import headless, test_garrote_drag as T
path, rel = headless.private_level("C1_HongKong")
try:
    T.build(path)
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1"], timeout=120)
    try:
        g.capture_log(); t0 = g.time(); lines = []
        while g.time() - t0 < 15 and not any("RRDRAGGING" in l for l in lines):
            lines += [l for l in g.take_log() if "RRDRAG" in l]; time.sleep(0.2)
        ref = int(re.search(r"RRDRAG (\d+)", [l for l in lines if "RRDRAG " in l][0]).group(1))
        o = g.obj(ref); hp = np.array(g.hero_pos())
        dlc = g.p.modules()["hitmandlc.dlc"]
        print("ref", ref, "obj %#x vtable rva %#x" % (o, g.p.u32(o) - dlc), "hero", hp)
        blob = np.frombuffer(g.p.read(o, 0x3000), dtype="<f4")
        for k in range(len(blob) - 2):
            v = blob[k:k + 3]
            if np.all(np.isfinite(v)) and np.linalg.norm((v - hp)[[0, 2]]) < 300 and abs(v[1] - hp[1]) < 200:
                print("  +%#x" % (4 * k), np.round(v, 1))
        import struct
        def p98(): return np.array(struct.unpack("<3f", g.p.read(o + 0xa98, 12)))
        a, ha = p98(), hp
        g.hold("back", 2.0); time.sleep(0.3)
        b, hb = p98(), np.array(g.hero_pos())
        print("hero moved", np.round(hb - ha, 1), " +0xa98 moved", np.round(b - a, 1))
        # pointers in the object that lead to something with a position near 47
        ints = np.frombuffer(g.p.read(o, 0x400), dtype="<u4")
        for k, p in enumerate(ints):
            if 0x100000 < p < 0x7fff0000:
                try: v = np.array(g.obj_pos(int(p)))
                except OSError: continue
                if np.all(np.isfinite(v)) and np.linalg.norm((v - hp)[[0, 2]]) < 300:
                    print("  ptr at +%#x -> %#x (vt rva %#x) pos %s" % (4 * k, p, g.p.u32(int(p)) - dlc, np.round(v, 1)))
    finally:
        g.close()
finally:
    if os.path.exists(path): os.remove(path)
