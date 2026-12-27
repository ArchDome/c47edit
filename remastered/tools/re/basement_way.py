"""C1_4: can 47 in his suit get from upstairs to the niche by Agent Smith's door unseen? Floors from the meshes, no game.

A 40 cm grid of floors over the basement's east half, joined where 47 can step (45 cm) and no wall is between; doors are open to him
(whether one is locked is not looked at) and closed to eyes. In a forbidden zone (the level's NoGo boxes) he must not be in a standing
guard's view (basement_sight.py, facings from the level data turned by 180 degrees); above them his suit is allowed.
Prints the shortest such way from each way down, and which patrols cross it.
"""
import heapq, math, os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import numpy as np
import levelmap as LM, basement_sight as BS, basement_shift as P
LO, HI, S = np.array([500., -660, 1500]), np.array([5000., 260, 7000]), 40.0
np.seterr(all="ignore")


def build():
    lev = LM.Level(LM.level_zip("C1_4")); tr, _, _ = LM.triangles(lev); k = np.all(tr.max(1) >= LO, 1) & np.all(tr.min(1) <= HI, 1) & ~lev.tri_helper
    T = tr[k].astype(float); ob = lev.tri_obj[k]; door = np.array([bool(re.search(r"doo+r_?\d|Dooor", lev.full[i], re.I)) for i in ob])
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ln = np.maximum(np.linalg.norm(n, axis=1), 1e-9); flat = np.abs(n[:, 1]) > 0.75 * ln
    nodes = {}
    for a, b, c in T[flat & ~door & (ln > 50)]:
        x0, x1 = (min(a[0], b[0], c[0]) - LO[0]) / S, (max(a[0], b[0], c[0]) - LO[0]) / S; z0, z1 = (min(a[2], b[2], c[2]) - LO[2]) / S, (max(a[2], b[2], c[2]) - LO[2]) / S
        X, Z = np.meshgrid(np.arange(max(0, math.ceil(x0)), min((HI[0] - LO[0]) / S, x1) + .001), np.arange(max(0, math.ceil(z0)), min((HI[2] - LO[2]) / S, z1) + .001))
        if not X.size: continue
        x, z = LO[0] + X * S + .37, LO[2] + Z * S + .41; d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
        if abs(d) < 1e-6: continue
        u = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / d; v = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / d; w = 1 - u - v; o = (u >= 0) & (v >= 0) & (w >= 0); y = u * a[1] + v * b[1] + w * c[1]
        for i, j, q in zip(X[o], Z[o], y[o]): nodes.setdefault((int(i), int(j)), set()).add(round(float(q)))
    N = []
    for (i, j), ys in nodes.items():
        ys = sorted(ys)
        for q, up in zip(ys, ys[1:] + [9e9]):
            if up - q > 150 and q < 230: N.append((LO[0] + i * S, q, LO[2] + j * S))      # room to stand
    N = np.array(N); W = T[~flat & ~door]; cell = {}
    for t, (mn, mx) in enumerate(zip(W.min(1), W.max(1))):
        for i in range(int((mn[0] - LO[0] - 45) // 200), int((mx[0] - LO[0] + 45) // 200) + 1):
            for j in range(int((mn[2] - LO[2] - 45) // 200), int((mx[2] - LO[2] + 45) // 200) + 1): cell.setdefault((i, j), []).append(t)
    at = {}
    for q, p in enumerate(N): at.setdefault((round((p[0] - LO[0]) / S), round((p[2] - LO[2]) / S)), []).append(q)
    pairs = {}
    for (i, j), v in at.items():
        for di, dj in ((1, 0), (0, 1), (1, 1), (1, -1)):
            for q in v:
                for r in at.get((i + di, j + dj), ()):
                    if abs(N[q][1] - N[r][1]) <= 45: pairs.setdefault((int((N[q][0] - LO[0]) // 200), int((N[q][2] - LO[2]) // 200)), []).append((q, r))
    adj = {}
    for c, pr in pairs.items():
        w = W[cell.get(c, [])]; pr = np.array(pr); free = np.ones(len(pr), bool)
        if len(w):
            e1, e2 = w[:, 1] - w[:, 0], w[:, 2] - w[:, 0]
            for h in (60, 120):
                a = N[pr[:, 0]] + [0, h, 0]; d = N[pr[:, 1]] + [0, h, 0] - a; g = d / np.linalg.norm(d, axis=1)[:, None] * 12; a = a - g; d = d + 2 * g
                det = d @ np.cross(e2, e1).T; s = a[:, None] - w[None, :, 0]; q = np.cross(s, e1[None])
                with np.errstate(all="ignore"): u = np.einsum("ik,ijk->ij", d, np.cross(e2[None], s)) / det; v = np.einsum("ik,ijk->ij", d, q) / det; t = np.einsum("jk,ijk->ij", e2, q) / det
                free &= ~((np.abs(det) > 1e-6) & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= 1)).any(1)
        for q, r in pr[free]: adj.setdefault(q, []).append(r); adj.setdefault(r, []).append(q)
    return lev, N, adj


def lines(si, eye, pts):
    """BS.Sight.line for many spots at once."""
    out = np.zeros(len(pts), bool); a, e1, e2 = (x.astype(np.float32) for x in (si.a, si.e1, si.e2)); s = (eye - a).astype(np.float32); q = np.cross(s, e1); tn = (e2 * q).sum(1); ce, cs = np.cross(e2, e1).T, np.cross(e2, s).T
    for h in BS.HEADS:
        for i in range(0, len(pts), 300):
            d = (pts[i:i + 300] + [0, h, 0] - eye).astype(np.float32); det = d @ ce; u, v, t = d @ cs / det, d @ q.T / det, tn / det
            out[i:i + 300] |= ~((np.abs(det) > 1e-3) & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-3) & (t < 0.999)).any(1)
    return out


def zone(lev, p):
    q = np.c_[p + [0, 60, 0], np.ones(len(p))]; z = np.zeros(len(p), bool)
    for o in lev.lv.objects:
        if o.classname == "ZBoxPrimitive" and "/NoGos/" in lev.full[o.id] and not lev.is_clip(o.id):
            z |= np.all(np.abs((q @ np.linalg.inv(np.array(lev.world[o.id])))[:, :3]) <= [float(o.get("scale" + a)) for a in "XYZ"], 1)
    return z


def main():
    t0 = time.time(); lev, N, adj = build(); print("floors: %.0f s" % (time.time() - t0)); Z = zone(lev, N); print("floor points %d, joined %d, in a forbidden zone %d" % (len(N), len(adj), Z.sum()))
    ch = LM.characters(lev); _, posts = LM.routes(lev, ch); gp = {p["who"]: p for p in posts if p["var"] == "GuardPoint"}
    men = [(c["name"], np.array(gp[c["name"]]["pos"], float), (gp[c["name"]]["yaw"] + 180) % 360, "Patrol" in c["script"]) for c in ch if c["name"] in gp]
    si = BS.Sight(LO, HI); blind = {}
    for name, p, y, walks in men:
        if walks: continue
        d = N - p; k = np.where(Z & (np.hypot(d[:, 0], d[:, 2]) < 3000) & (np.abs(d[:, 1]) < 700))[0]
        near = np.linalg.norm(d[k], axis=1) < BS.NEAR; hor = np.hypot(d[k, 0], d[k, 2]); a = np.degrees(np.arctan2(d[k, 0], d[k, 2]))
        k = k[near | ((np.abs((a - y + 180) % 360 - 180) <= BS.FOV_H / 2 + 3) & (np.abs(d[k, 1]) <= hor))]
        for i in k[lines(si, p + [0, BS.EYE, 0], N[k])]: blind.setdefault(i, name)
    goal = int(np.linalg.norm(N - P.WAIT, axis=1).argmin()); print("goal", N[goal], "seen by", blind.get(goal))
    def search(avoid):
        dist = {goal: 0.0}; prev = {}; q = [(0.0, goal)]
        while q:
            d, i = heapq.heappop(q)
            if d > dist[i]: continue
            for j in adj.get(i, ()):
                if avoid and j in blind: continue
                nd = d + float(np.linalg.norm(N[i] - N[j]))
                if nd < dist.get(j, 9e9): dist[j] = nd; prev[j] = i; heapq.heappush(q, (nd, j))
        return dist, prev
    for avoid in (False, True):
        dist, prev = search(avoid); out = [i for i in dist if not Z[i]]; print("\n%s: %d points reached, %d of them outside the forbidden zones" % ("unseen" if avoid else "any way", len(dist), len(out)))
        used = []
        for i in sorted(out, key=lambda i: dist[i]):
            if all(np.linalg.norm(N[i] - N[u]) > 900 for u in used):
                used.append(i); way = [i]
                while way[-1] in prev: way.append(prev[way[-1]])
                seen = sorted({blind[j] for j in way if j in blind}); print("  from %s: %.0f m %s" % (N[i].round(), dist[i] / 100, ("seen by " + ", ".join(seen)) if seen else "unseen by standing guards")); print("     ", [tuple(int(v) for v in N[j]) for j in way[::12]])
                for name, p, y, walks in men:
                    if walks and name != "RedDragonMemberBsmtPrisonBlockPtrl":
                        near = min(np.linalg.norm(N[j] - p) for j in way)
                        if near < 1500: print("      patrol %s starts %.0f m from it" % (name, near / 100))
            if len(used) > 5: break
        if not out: 
            far = sorted(dist, key=lambda i: -dist[i])[:1]; print("  farthest reached", [N[i].round().tolist() for i in far], "x %s z %s" % tuple((int(min(N[i][c] for i in dist)), int(max(N[i][c] for i in dist))) for c in (0, 2)))


if __name__ == "__main__": main()
