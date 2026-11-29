"""Scratch: other copies of 47's position inside his object (generic geometry transform?)"""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re"))
import headless
g = headless.Game("C1_4", cmds=["god 1", "invisible 1"], lock=True)
try:
    h = g.hero(); hp = np.array(g.hero_pos())
    blob = np.frombuffer(g.p.read(h, 0x3200), dtype="<f4")
    for k in range(len(blob) - 2):
        v = blob[k:k + 3].astype(float)
        if np.all(np.isfinite(v)) and np.linalg.norm(v - hp) < 5: print("float copy at +%#x" % (4 * k), np.round(v, 2))
    # pointers inside 47's object to blocks that hold his position (e.g. a separate transform node)
    ints = np.frombuffer(g.p.read(h, 0x3200), dtype="<u4")
    for k, p in enumerate(ints):
        if 0x100000 < p < 0x7fff0000 and p != h:
            try: b = np.frombuffer(g.p.read(int(p), 0x200), dtype="<f4")
            except OSError: continue
            for j in range(len(b) - 2):
                v = b[j:j + 3].astype(float)
                if np.all(np.isfinite(v)) and np.linalg.norm(v - hp) < 5:
                    print("ptr at +%#x -> %#x holds the position at +%#x" % (4 * k, p, 4 * j)); break
finally:
    g.close()
