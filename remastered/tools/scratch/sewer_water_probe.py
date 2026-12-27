"""Q48 follow-up: sewer water sheets: surface height, and the highest Background-1 face within 6 m under it on a grid
of points over the sheet (is there a bed a gun would lie on?). python sewer_water_probe.py release_dir"""
import collections, glob, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.dirname(HERE); sys.path[:0] = [T, os.path.join(T, "re"), HERE]
import numpy as np, c47spk as S, c47mesh as M, testcopy
from water_floor_survey import tris_world, heights
for tag in ("C1_2", "C1_3", "C1_4"):
    lv = S.Level(glob.glob(os.path.join(sys.argv[1], "*", tag + ".zip"))[0]); W = testcopy.world_positions(lv)
    me = [o for o in lv.objects if o.classname == "ZSTDOBJ" and o.id in W and M.has_mesh(lv, o)]
    tr = {o.id: tris_world(lv, o, W) for o in me if o.get("Background") == 1 or "Sewer" in o.name}
    for o in me:
        if not ("Sewer" in o.name and "Water" in o.name): continue
        V = tr[o.id].reshape(-1, 3); lo, hi = V.min(0), V.max(0); surf = float(np.median(V[:, 1]))
        P = np.array([[x, z] for x in np.linspace(lo[0] + 20, hi[0] - 20, 9) for z in np.linspace(lo[2] + 20, hi[2] - 20, 9)])
        on = ~np.isnan(heights(tr[o.id], P)); best = np.full(len(P), np.nan); who = [None] * len(P); above = np.zeros(len(P), bool)
        for q in me:
            if q.get("Background") != 1 or q.id == o.id or not len(tr[q.id]): continue
            t = tr[q.id]; b0, b1 = t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)
            if b0[1] > surf + 200 or b1[1] < surf - 600 or b1[0] < lo[0] or b0[0] > hi[0] or b1[2] < lo[2] or b0[2] > hi[2]: continue
            low = t[t[:, :, 1].max(1) <= surf - 1]
            if len(low):
                h = heights(low, P)
                for i in np.where(~np.isnan(h))[0]:
                    if h[i] > surf - 600 and (np.isnan(best[i]) or h[i] > best[i]): best[i] = h[i]; who[i] = q.name
        d = surf - best[on]
        print(tag, o.name, (o.path[-1] if o.path else ""), "x %.0f..%.0f z %.0f..%.0f surface %.0f; points %d, bed under %d, depth %s cm, %s" % (
            lo[0], hi[0], lo[2], hi[2], surf, on.sum(), (~np.isnan(d)).sum(), "%.0f..%.0f" % (np.nanmin(d), np.nanmax(d)) if (~np.isnan(d)).any() else "-",
            collections.Counter(w for w, k in zip(who, on) if k and w).most_common(3)))
