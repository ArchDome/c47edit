"""Find 47's animated head in memory (for first person following his head). C1_2: every private readable region is
scanned for float triples within 50 cm sideways and 140-185 cm above 47's feet (world space); the candidates are
kept if, after sneaking (crouch) they dropped 20-70 cm and stay over him, then followed while he runs (the head
bobs with the animation; logical points move smoothly). Prints candidate addresses, the owning region and series.
python tools/scratch/mv_head_scan.py [--local] [--double]   (--local: model-space points around (0, 140-185, 0))"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import numpy as np
import headless, mem
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"])
try:
    g.advance(2)
    LOCAL = "--local" in sys.argv                     # model space: around (0, 140-185, 0)
    DBL = "--double" in sys.argv                      # bone matrices as doubles (c47edit's HMTX layout)
    T, W = ("<f8", 8) if DBL else ("<f4", 4)
    f = np.zeros(3, np.float32) if LOCAL else np.array(g.hero_pos(), np.float32)
    cands = []
    for base, size, typ in mem.regions(g.p):
        if typ != 0x20000 or size > 64 << 20: continue
        try: d = g.p.read(base, size)
        except OSError: continue
        a = np.frombuffer(d[: len(d) // W * W], T)
        if len(a) < 3: continue
        x, y, z = a[:-2], a[1:-1], a[2:]
        ok = (np.abs(x - f[0]) < 50) & (y - f[1] > 140) & (y - f[1] < 185) & (np.abs(z - f[2]) < 50)
        for i in np.nonzero(ok)[0]: cands.append(base + W * int(i))
    print("stand: %d candidates" % len(cands))
    rd = lambda ad: np.array(struct.unpack("<3d" if DBL else "<3f", g.p.read(ad, 3 * W)), np.float32)
    y0 = {ad: rd(ad)[1] for ad in cands}
    g.key_down("sneak"); g.advance(1.5)
    f = np.zeros(3, np.float32) if LOCAL else np.array(g.hero_pos(), np.float32); keep = []
    for ad in cands:
        try: v = rd(ad)
        except OSError: continue
        drop = y0[ad] - v[1]
        if 20 < drop < 70 and abs(v[0] - f[0]) < 60 and abs(v[2] - f[2]) < 60: keep.append(ad)
    g.key_up("sneak"); g.advance(1.5)
    print("crouch drop 20-70 cm: %d" % len(keep))
    series = {ad: [] for ad in keep}
    g.key_down("forward")
    for k in range(20):
        g.step(2); f = np.zeros(3, np.float32) if LOCAL else np.array(g.hero_pos(), np.float32)
        for ad in keep:
            v = rd(ad); series[ad].append((v - f).round(1))
    g.key_up("forward")
    for ad in keep:
        s = np.array(series[ad]); still = (np.abs(s[:, [0, 2]]).max() < 70)
        if not still and not LOCAL: continue
        print("%08x  up %s  side/ahead range x %.1f..%.1f z %.1f..%.1f" % (ad, " ".join("%.1f" % u for u in s[:, 1]),
              s[:, 0].min(), s[:, 0].max(), s[:, 2].min(), s[:, 2].max()))
finally:
    g.close()
