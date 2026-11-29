"""Which memory changes only while 47 turns? (to find his orientation / the camera)

python re/turn_diff.py [--level C1_4]
Snapshots: A, B while standing still (0.5 s apart), C after holding the turn key. Prints the clusters of 4-byte
values that are equal in A and B but different in C, with their float / double interpretations.
"""
import argparse, os, struct, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import headless, mem

def snapshot(p):
    out = {}
    for base, size, typ in mem.regions(p):
        if typ == 0x40000 or size > 96 << 20: continue
        try: out[base] = np.frombuffer(p.read(base, size), dtype="<u4")
        except OSError: pass
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--level", default="C1_4"); a = ap.parse_args()
    g = headless.Game(a.level, cmds=["god 1"], res="640x480")
    try:
        time.sleep(2)
        A = snapshot(g.p); time.sleep(0.5); B = snapshot(g.p)
        g.key_down("turnleft"); time.sleep(0.5); g.key_up("turnleft"); time.sleep(0.3)
        C = snapshot(g.p)
        hits = []
        for base in A:
            if base not in B or base not in C or len(A[base]) != len(C[base]) or len(B[base]) != len(A[base]): continue
            m = (A[base] == B[base]) & (B[base] != C[base])
            for i in np.nonzero(m)[0]: hits.append((base + 4 * int(i), int(B[base][i]), int(C[base][i])))
        print("changed only by turning:", len(hits))
        # clusters: runs of hits within 16 bytes
        clusters = []; cur = []
        for h in hits:
            if cur and h[0] - cur[-1][0] > 16: clusters.append(cur); cur = []
            cur.append(h)
        if cur: clusters.append(cur)
        clusters.sort(key=lambda c: -len(c))
        for c in clusters[:25]:
            vals = ["%08x %9.4f->%9.4f" % (ad, struct.unpack("<f", struct.pack("<I", b))[0],
                                          struct.unpack("<f", struct.pack("<I", cc))[0]) for ad, b, cc in c[:12]]
            print("cluster %08x  n=%d" % (c[0][0], len(c))); print("   " + "\n   ".join(vals))
    finally:
        g.close()

if __name__ == "__main__":
    main()
