"""C1_4 basement: who can see what, by the level's own meshes (no game). Used by basement_shift.py.

Sight as the engine does it (tasks/notes/detection-tuning.md): 30 m, 140 x 90 degrees round the facing, a ray from the
guard's eyes to 47's head against every textured BlockSight mesh; closer than 200 cm a guard sees 47 whichever way he
looks. Ray code after mansion_route.py's Sight (branch mansion-patrols), the box and the doors made arguments.
Angles as on the level map: 0 = +z, 90 = +x.
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path.insert(0, TOOLS)
import numpy as np
import levelmap as LM

EYE, HEADS = 165.0, (165.0, 140.0)            # a guard's eyes; 47's head standing / sneaking (seen if either is)
RANGE, FOV_H, FOV_V, NEAR = 3000.0, 140.0, 90.0, 200.0


def az(a, b): return math.degrees(math.atan2(b[0] - a[0], b[2] - a[2])) % 360
def off(a, b): return abs((a - b + 180) % 360 - 180)


class Sight:
    def __init__(self, lo, hi, zpath=None, open_doors=()):
        lev = self.lev = LM.Level(LM.level_zip("C1_4", zpath)); tr, _, _ = LM.triangles(lev)
        k = np.all(tr.max(1) >= np.array(lo, float), 1) & np.all(tr.min(1) <= np.array(hi, float), 1) & ~lev.tri_helper
        def blocks(i):
            if any(d in lev.full[i] for d in open_doors): return False
            try: return lev.byid[i].get("BlockSight") == 1
            except KeyError: return False
        ok = {i: blocks(i) for i in np.unique(lev.tri_obj[k])}
        t = self.t = tr[k & np.array([ok.get(i, False) for i in lev.tri_obj])].astype(np.float64)
        self.e1, self.e2, self.a = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0], t[:, 0]

    def clear(self, eye, head):
        """Nothing between two points (Moeller-Trumbore against all triangles)."""
        eye, d = np.array(eye, float), np.array(head, float) - np.array(eye, float)
        p = np.cross(d, self.e2); det = (self.e1 * p).sum(1); ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        s = eye - self.a; u = (s * p).sum(1) * inv; q = np.cross(s, self.e1); v = (q @ d) * inv; t = (self.e2 * q).sum(1) * inv
        return not (ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-3) & (t < 0.999)).any()

    def line(self, man, spot): return any(self.clear((man[0], man[1] + EYE, man[2]), (spot[0], spot[1] + h, spot[2])) for h in HEADS)

    def sees(self, man, yaw, spot, margin=0.0):
        """Does a guard standing at `man`, body turned to `yaw`, see 47 at `spot`? margin: degrees added to each side of his view."""
        hor = math.hypot(spot[0] - man[0], spot[2] - man[2]); dy = abs(spot[1] - man[1])
        if hor > RANGE: return False
        near = math.hypot(hor, dy) < NEAR
        if not near and (off(az(man, spot), yaw) > FOV_H / 2 + margin or dy > hor * math.tan(math.radians(FOV_V / 2))): return False
        return self.line(man, spot)
