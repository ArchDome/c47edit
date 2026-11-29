"""Find 47's orientation in memory and sample it against game time (turn smoothness).

python re/find_yaw.py [--level C1_4] [--speed 0.25] [--secs 1.5]

1. Scan private and DLL read/write memory for orthonormal 3x3 float matrices (det +-1: the engine is left-handed;
   not identity), row stride 3 (3x3)
   or 4 (3x4 with translation).
2. Keep the ones that stay put while 47 stands still and rotate while he turns (turn key held).
3. Sample the best candidates as fast as possible during a slowed-down turn: per game frame, the rotation angle
   since the previous frame -> turn rate. Smooth turning = even rate; jitter = spikes / stalls.
Saves test-results/yaw_samples.csv (game time, cumulative angle per candidate).
"""
import argparse, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import headless, mem

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "test-results")

def snapshot(p):
    out = []
    for base, size, typ in mem.regions(p):
        if typ == 0x40000 or size > 96 << 20: continue           # heaps + DLL data (big static pools live in .bss)
        try: out.append((base, np.frombuffer(p.read(base, size), dtype="<f4")))
        except OSError: pass
    return out

def rot_matrices(arr):
    """[(index, stride)] of orthonormal 3x3 matrices (det +1, not identity) in a float32 array."""
    out = []
    for stride in (3, 4):
        n = len(arr) - (2 * stride + 3)
        if n <= 0: continue
        r = [[arr[k * stride + j: k * stride + j + n] for j in range(3)] for k in range(3)]
        with np.errstate(invalid="ignore", over="ignore"):
            ok = np.ones(n, bool)
            for k in range(3):
                ok &= np.isfinite(r[k][0]) & (np.abs(r[k][0] ** 2 + r[k][1] ** 2 + r[k][2] ** 2 - 1) < 1e-3)
            idx = np.nonzero(ok)[0]
            if not len(idx): continue
            R = np.stack([np.stack([r[k][j][idx] for j in range(3)], -1) for k in range(3)], 1)
            orth = np.abs(np.einsum("mij,mkj->mik", R, R) - np.eye(3)).max(axis=(1, 2)) < 1e-3
            det = np.abs(np.abs(np.linalg.det(R)) - 1) < 0.01        # the engine is left-handed: det -1 too
            notid = np.abs(R - np.eye(3)).max(axis=(1, 2)) > 1e-3
            out += [(int(i), stride) for i in idx[orth & det & notid]]
    return out

def matrix(p, addr, stride):
    m = np.frombuffer(p.read(addr, 4 * (2 * stride + 3)), dtype="<f4")
    return np.array([m[k * stride: k * stride + 3] for k in range(3)], dtype=np.float64)

def angle(a, b):
    """Rotation angle (deg) between two rotation matrices."""
    c = (np.trace(a.T @ b) - 1) / 2
    return float(np.degrees(np.arccos(np.clip(c, -1, 1))))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--level", default="C1_4"); ap.add_argument("--speed", type=float, default=0.25)
    ap.add_argument("--secs", type=float, default=1.5)
    ap.add_argument("--who", action="store_true", help="also list the code that writes each candidate while turning")
    a = ap.parse_args()
    g = headless.Game(a.level, cmds=["god 1"], res="800x600")
    try:
        time.sleep(2)
        g.key_down("turnleft"); time.sleep(0.4); g.key_up("turnleft"); time.sleep(1.0)   # not the identity
        cands = [(base + 4 * i, st) for base, arr in snapshot(g.p) for i, st in rot_matrices(arr)]
        print("rotation matrices:", len(cands))
        def read_all(cs):
            out = {}
            for c in cs:
                try: out[c] = matrix(g.p, *c)
                except OSError: pass
            return out
        time.sleep(0.5); m1 = read_all(cands); time.sleep(0.5); m2 = read_all(cands)
        static = [c for c in cands if c in m1 and c in m2 and angle(m1[c], m2[c]) < 0.01]
        print("static while standing:", len(static))
        g.key_down("turnleft"); time.sleep(0.6); m3 = read_all(static); g.key_up("turnleft"); time.sleep(0.8)
        def vertical(m): return abs(abs(m[1][1]) - 1) < 1e-3        # Y-up, pure yaw (row 1 = (0, +-1, 0))
        moved = sorted(((c, angle(m2[c], m3[c])) for c in static if c in m3 and vertical(m2[c]) and vertical(m3[c])),
                       key=lambda x: -x[1])
        moved = [(c, d) for c, d in moved if 10 < d < 179]
        print("rotated while turning:", len(moved))
        for (addr, st), d in moved[:15]: print("   %08x stride %d  rotated %.1f deg" % (addr, st, d))
        if not moved: return
        cands = [c for c, d in moved]
        # slow-motion sample of every candidate
        g.speed(a.speed); g.key_down("turnleft"); t0 = g.time(); rows = []
        while g.time() - t0 < a.secs:
            t = g.time() - t0
            try: rows.append((t, [matrix(g.p, *c) for c in cands]))
            except OSError: pass
        g.key_up("turnleft"); g.speed(1.0)
        frames = [rows[0]]
        for r in rows[1:]:
            if r[0] != frames[-1][0]: frames.append(r)
        ts = np.array([f[0] for f in frames]); ok = ts[1:] > 0.3
        stats = []
        for k, c in enumerate(cands):
            yaw = np.unwrap([np.arctan2(f[1][k][0][2], f[1][k][0][0]) for f in frames])
            steps = np.abs(np.degrees(np.diff(yaw)))
            moving = int((steps[ok] > 1e-3).sum())
            stats.append((c, steps.sum(), moving, steps, yaw))
        # 47 turns ~150 deg/s: keep candidates whose total matches, then split smooth (moves most frames) / stepped
        tot = np.median([s_[1] for s_ in stats if s_[1] > 10]) if any(s_[1] > 10 for s_ in stats) else 0
        good = [s_ for s_ in stats if tot and abs(s_[1] - tot) < 0.2 * tot]
        smooth = [s_ for s_ in good if s_[2] > 0.8 * ok.sum()]
        stepped = [s_ for s_ in good if 0 < s_[2] < 0.2 * ok.sum()]
        print("\n%d game frames (median dt %.1f ms); total turn ~%.0f deg; smooth %d, stepped %d" %
              (len(frames), 1000 * np.median(np.diff(ts)), tot, len(smooth), len(stepped)))
        for name, grp in (("smooth", smooth), ("stepped", stepped)):
            for (ad, st), total, mv, steps, yaw in grp[:3]:
                rate = steps / np.maximum(np.diff(ts), 1e-6)
                line = "%-7s %08x: %.1f deg, moves on %d/%d frames" % (name, ad, total, mv, int(ok.sum()))
                if name == "stepped":
                    mi = np.nonzero(steps > 1e-3)[0]; iv = np.diff(ts[mi + 1]) * 1000
                    line += "; step %.2f deg every %.1f ms" % (np.median(steps[mi]), np.median(iv) if len(iv) else 0)
                else:
                    line += "; rate %.1f +- %.1f deg/s" % (rate[ok].mean(), rate[ok].std())
                print(line)
        watch = [s_[0] for s_ in smooth[:2]] + [s_[0] for s_ in stepped[:2]]
        if a.who:
            import watch as W
            mods = g.p.modules(); inv = sorted((v, k) for k, v in mods.items())
            def where(x):
                b = max((m for m in inv if m[0] <= x), default=(0, "?"))
                return "%s+%x" % (b[1], x - b[0]) if b[1] != "?" and x - b[0] < 0x400000 else "%x" % x
            for ad, st in watch:
                g.key_down("turnleft")
                hits = W.watch(g.pid, ad, 4, "w", 0.8, stack=10)
                g.key_up("turnleft"); time.sleep(0.2)
                print("writers of %08x:" % ad)
                for (e, stk), n in sorted(hits.items(), key=lambda h: -h[1])[:3]:
                    print("    x%-4d %s  stack: %s" % (n, where(e), " ".join(where(v) for v in stk)))
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, "yaw_samples.csv"), "w") as f:
            sel = smooth[:2] + stepped[:2]
            f.write("t," + ",".join("%08x" % s_[0][0] for s_ in sel) + "\n")
            for i, t in enumerate(ts): f.write("%.5f," % t + ",".join("%.4f" % np.degrees(s_[4][i]) for s_ in sel) + "\n")
        print("saved test-results/yaw_samples.csv")
    finally:
        g.close()

if __name__ == "__main__":
    main()
