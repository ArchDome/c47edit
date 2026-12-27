"""Scratch (Q48, guns float on the water): for every water sheet of a level, what solid (Background 1) surface a falling item
meets under the water's surface. Grid of STEP cm over each water sheet's triangles; per point: the sheet's height and the highest
Background-1 triangle between surf+UP and surf-DOWN. A point with a catch within CATCH cm under the surface = an item stops there.
usage: python water_floor_survey.py level.zip [STEP]   (prints per sheet, then the catching objects with their point counts)"""
import os, sys, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import c47spk as S, c47mesh as M, testcopy

UP, DOWN, CATCH = 60.0, 3000.0, 400.0

def props(o):
    try: return {k: v for k, t, v in o.props()}
    except Exception: return {}

def tris_world(lv, o, W):
    m = M.mesh_raw(lv, o)
    v = np.frombuffer(m["verts"], dtype="<f4").reshape(-1, 3)
    if not len(v): return np.zeros((0, 3, 3))
    w = (np.c_[v, np.ones(len(v))] @ W[o.id])[:, :3]
    t = np.frombuffer(m["tris"], dtype="<u2").reshape(-1, 3) // 2
    q = np.frombuffer(m["quads"], dtype="<u2").reshape(-1, 4) // 2
    f = np.concatenate([t, q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) if len(q) else t
    return w[f]

def heights(T, P):
    """For points P (n,2: x,z), the max y of triangles T (m,3,3) over each point (nan if none)."""
    out = np.full(len(P), np.nan)
    for tri in T:
        a, b, c = tri[:, [0, 2]]
        lo, hi = tri[:, [0, 2]].min(0), tri[:, [0, 2]].max(0)
        sel = np.nonzero((P[:, 0] >= lo[0]) & (P[:, 0] <= hi[0]) & (P[:, 1] >= lo[1]) & (P[:, 1] <= hi[1]))[0]
        if not len(sel): continue
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-6: continue
        x, z = P[sel, 0], P[sel, 1]
        l1 = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (z - c[1])) / d
        l2 = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (z - c[1])) / d
        l3 = 1 - l1 - l2
        inside = (l1 >= -1e-4) & (l2 >= -1e-4) & (l3 >= -1e-4)
        y = l1 * tri[0, 1] + l2 * tri[1, 1] + l3 * tri[2, 1]
        s = sel[inside]; yy = y[inside]
        cur = out[s]; out[s] = np.where(np.isnan(cur), yy, np.maximum(cur, yy))
    return out

def is_water(o):
    n = o.name.lower()
    return "water" in n or "ocean" in n or n.startswith("river surface")

def main():
    zp = sys.argv[1]; step = float(sys.argv[2]) if len(sys.argv) > 2 else 100.0
    lv = S.Level(zp); W = testcopy.world_positions(lv)
    meshes = [o for o in lv.objects if o.id in W and M.has_mesh(lv, o)]
    water = [o for o in meshes if is_water(o)]
    print("%d water-named meshes" % len(water))
    boxes = {}
    for o in meshes:
        T = tris_world(lv, o, W)
        if len(T): boxes[o.id] = (T, T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0))
    solid = [o for o in meshes if o.id in boxes and props(o).get("Background") == 1 and not is_water(o)]
    catch_objs = collections.Counter(); total = caught = 0
    for o in water:
        if o.id not in boxes: continue
        T, lo, hi = boxes[o.id]
        pr = props(o)
        xs = np.arange(lo[0] + step / 2, hi[0], step); zs = np.arange(lo[2] + step / 2, hi[2], step)
        if not len(xs) or not len(zs): continue
        P = np.array([(x, z) for x in xs for z in zs])
        surf = heights(T, P); keep = ~np.isnan(surf); P, surf = P[keep], surf[keep]
        if not len(P): continue
        best = np.full(len(P), -np.inf); who = np.full(len(P), -1)
        for s in solid:
            T2, lo2, hi2 = boxes[s.id]
            if hi2[0] < lo[0] or lo2[0] > hi[0] or hi2[2] < lo[2] or lo2[2] > hi[2]: continue
            if lo2[1] > hi[1] + UP or hi2[1] < lo[1] - DOWN: continue
            h = heights(T2[(T2[:, :, 1].max(1) > lo[1] - DOWN) & (T2[:, :, 1].min(1) < hi[1] + UP)], P)
            ok = ~np.isnan(h) & (h <= surf + UP) & (h >= surf - DOWN) & (h > best)
            best[ok] = h[ok]; who[ok] = s.id
        c = (surf - best) <= CATCH
        total += len(P); caught += int(c.sum())
        byid = {x.id: x for x in solid}
        names = collections.Counter("/".join(byid[i].path[-1:] + [byid[i].name]) for i in who[c])
        for k, n in names.items(): catch_objs[k] += n
        if not o.name.startswith("WaterBottom"):                      # 3 sample spots per sheet: spread along its points
            idx = np.linspace(0, len(P) - 1, 5)[1:4].astype(int)
            SPOTS.append([("/".join(o.path[-1:] + [o.name]), float(P[i, 0]), float(P[i, 1]), float(surf[i]),
                           None if np.isinf(best[i]) else float(best[i])) for i in idx])
        print("%-55s Bg %s Shot %s NoWalk %s y %6.0f..%6.0f x %7.0f..%7.0f z %7.0f..%7.0f  pts %4d caught %4d %s"
              % ("/".join(o.path[-1:] + [o.name])[-55:], pr.get("Background"), pr.get("Shot"), pr.get("NoWalk"), lo[1], hi[1], lo[0], hi[0], lo[2], hi[2],
                 len(P), int(c.sum()), dict(names.most_common(3))))
    print("TOTAL points %d, caught within %d cm under the surface: %d" % (total, CATCH, caught))
    for k, n in catch_objs.most_common(40): print("  %5d  %s" % (n, k))
    if os.environ.get("SPOTS_JSON"):
        import json
        json.dump([s for grp in SPOTS for s in grp], open(os.environ["SPOTS_JSON"], "w"), indent=0)

SPOTS = []

if __name__ == "__main__":
    main()
