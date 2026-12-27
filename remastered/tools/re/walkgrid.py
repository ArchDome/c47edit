"""Where can 47 walk? Worked out from a level's own solid faces, no game needed (made for C1_4's Lei gate, 2026-12-25).

    G = Grid(level zip, (x0, y0, z0), (x1, y1, z1), radius)     world cm; cells of 10 cm
    seen = G.flood([(x, y, z), ...])                            {(ix, iz, floor height)} reached from there

A cell has a floor at every height where a solid face looks up. He gets from floor to floor over a step of at most STEP and stands
nowhere where a solid face comes nearer than `radius` between knee and head (LOW..HIGH above the floor). That is a model, not the
game's own check: a gap within a few cm of `radius` may differ. Solid = Background 1 (what stops 47, tasks/notes on water_walls)."""
import os, sys
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if T not in sys.path: sys.path.insert(0, T)
import numpy as np
import levelmap as LM, c47mesh as M

CELL, STEP, LOW, HIGH = 10.0, 38.0, 45.0, 165.0


def solid(lev, skip=()):
    """(triangles (N,3,3), object ids) of everything that stops 47."""
    lv = lev.lv; tris, ids = [], []
    for o in lv.objects:
        if o.classname != "ZSTDOBJ" or lev.is_clip(o.id) or o.path[:1] == ["Characters"] or o.name in skip or not M.has_mesh(lv, o): continue
        try:
            if not o.get("Background"): continue
        except KeyError: continue
        m = M.mesh_raw(lv, o); v = np.frombuffer(m["verts"], "<f4").reshape(-1, 3)
        if not len(v): continue
        w = (np.c_[v, np.ones(len(v))] @ lev.world[o.id])[:, :3]
        t = np.frombuffer(m["tris"], "<u2").reshape(-1, 3).astype(int) // 2; q = np.frombuffer(m["quads"], "<u2").reshape(-1, 4).astype(int) // 2
        f = np.concatenate([t, q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
        tris.append(w[f]); ids.append(np.full(len(f), o.id))
    return np.concatenate(tris), np.concatenate(ids)


class Grid:
    def __init__(self, zpath, lo, hi, radius, skip=()):
        lev = LM.Level(zpath); self.lev = lev; T_, _ = solid(lev, skip)
        lo, hi = np.array(lo, float), np.array(hi, float); self.lo = lo
        n = np.ceil((hi - lo) / CELL).astype(int); self.n = n
        T_ = T_[((T_.max(1) >= lo - 50) & (T_.min(1) <= hi + 50)).all(1)]
        occ = np.zeros(n, bool); self.floors = {}
        for a, b, c in T_:
            nrm = np.cross(b - a, c - a); L = max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)); A = np.linalg.norm(nrm)
            if A < 1e-3: continue
            # only the part inside the box is sampled: cut big faces up first
            st = [(a, b, c)]; parts = []
            while st:
                t = np.array(st.pop())
                if (t.max(0) < lo).any() or (t.min(0) > hi).any(): continue
                e = [np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[1]), np.linalg.norm(t[0] - t[2])]; k = int(np.argmax(e))
                if e[k] > 400:
                    p, q, r = t[k], t[(k + 1) % 3], t[(k + 2) % 3]; m = (p + q) / 2; st += [(p, m, r), (m, q, r)]
                else: parts.append((t, e[k]))
            up = abs(nrm[1]) / A > 0.6
            for t, e in parts:
                k = max(2, int(e / 6.0) + 2); i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1)); ok = i + j <= k; i, j = i[ok] / k, j[ok] / k
                P = t[0] + i[:, None] * (t[1] - t[0]) + j[:, None] * (t[2] - t[0])
                P = P[((P >= lo) & (P < hi)).all(1)]
                if not len(P): continue
                I = ((P - lo) / CELL).astype(int); occ[I[:, 0], I[:, 1], I[:, 2]] = True
                if up:
                    for (x, z), y in zip(I[:, [0, 2]].tolist(), P[:, 1].tolist()): self.floors.setdefault((x, z), set()).add(round(y / 5) * 5)
        r = int(np.ceil(radius / CELL)); fat = np.zeros_like(occ)
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if (dx * dx + dz * dz) * CELL * CELL > radius * radius: continue
                s = occ[max(0, -dx):n[0] - max(0, dx), :, max(0, -dz):n[2] - max(0, dz)]
                fat[max(0, dx):n[0] - max(0, -dx), :, max(0, dz):n[2] - max(0, -dz)] |= s
        self.sum = np.concatenate([np.zeros((n[0], 1, n[2]), np.int16), np.cumsum(fat, 1, dtype=np.int16)], 1)

    def free(self, x, z, y):
        a = int((y + LOW - self.lo[1]) / CELL); b = int((y + HIGH - self.lo[1]) / CELL) + 1
        a, b = max(0, a), min(self.n[1], b)
        return a >= b or self.sum[x, b, z] == self.sum[x, a, z]

    def cell(self, x, z): return int((x - self.lo[0]) / CELL), int((z - self.lo[2]) / CELL)

    def spot(self, c): return (self.lo[0] + (c[0] + .5) * CELL, c[2], self.lo[2] + (c[1] + .5) * CELL)

    def flood(self, starts):
        st = []
        for x, y, z in starts:
            i, j = self.cell(x, z); f = [h for h in self.floors.get((i, j), ()) if abs(h - y) < 60 and self.free(i, j, h)]
            if f: st.append((i, j, min(f, key=lambda h: abs(h - y))))
        seen = set(st)
        while st:
            i, j, h = st.pop()
            for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                for q in self.floors.get((a, b), ()):
                    if abs(q - h) <= STEP and (a, b, q) not in seen and self.free(a, b, q): seen.add((a, b, q)); st.append((a, b, q))
        return seen
