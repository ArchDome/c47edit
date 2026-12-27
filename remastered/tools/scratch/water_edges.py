"""Scratch (Q48): spots where 47 can stand on solid ground (Background 1) right at the edge of a level's open water
(rr_water_walls.water_surface), facing it: for each water sheet, points along its bounding box sides every STEP cm; the stand
point is OUT cm outside the side, on the highest Background-1 face there; the water must be open IN cm inside (the sheet there,
no Background-1 face above it). Prints the candidates (stand x, y, z, facing fx, fz, ground - surface).
usage: python water_edges.py level.zip TAG [STEP]
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import c47spk as S, c47mesh as M, testcopy, rr_water_walls as W
from water_floor_survey import tris_world, heights, props

def main():
    zp, tag = sys.argv[1], sys.argv[2]; step = float(sys.argv[3]) if len(sys.argv) > 3 else 1000.0
    lv = S.Level(zp); Wm = testcopy.world_positions(lv)
    meshes = [o for o in lv.objects if o.id in Wm and M.has_mesh(lv, o)]
    def is_water(o):                    # water_surface without its Background test (the stock C2_2 sheets are Background 1)
        bg = o.get("Background")
        try: o.get = lambda k, _g=o.get: 0 if k == "Background" else _g(k); return W.water_surface(tag, o)
        finally: del o.get
    wset = {o.id for o in meshes if is_water(o)}
    water = [o for o in meshes if o.id in wset and o.name.startswith(("WaterTop", "OceanWater", "River"))]
    solid = []
    for o in meshes:
        pr = props(o)
        if o.id not in wset and pr.get("Background") == 1 and pr.get("Invisible") != 1 and o.classname == "ZSTDOBJ":
            T = tris_world(lv, o, Wm)
            if len(T): solid.append((o, T, T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)))
    def top(P, lo_y, hi_y):
        best = np.full(len(P), np.nan)
        for o, T, lo, hi in solid:
            if hi[1] < lo_y or lo[1] > hi_y: continue
            if hi[0] < P[:, 0].min() or lo[0] > P[:, 0].max() or hi[2] < P[:, 1].min() or lo[2] > P[:, 1].max(): continue
            T2 = T[(T[:, :, 1].max(1) >= lo_y) & (T[:, :, 1].min(1) <= hi_y)]
            if not len(T2): continue
            h = heights(T2, P); h[(h < lo_y) | (h > hi_y)] = np.nan
            best = np.where(np.isnan(best), h, np.fmax(best, h))
        return best
    out = []
    for o in water:
        T = tris_world(lv, o, Wm)
        if not len(T): continue
        lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0); surf = float(np.median(T[:, :, 1]))
        for (fx, fz) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if fx: xs = [lo[0] if fx > 0 else hi[0]]; zs = list(np.arange(lo[2] + step / 2, hi[2], step))
            else: zs = [lo[2] if fz > 0 else hi[2]]; xs = list(np.arange(lo[0] + step / 2, hi[0], step))
            for x0 in xs:
                for z0 in zs:
                    for OUT in (60.0, 120.0, 200.0):
                        sx, sz = x0 - fx * OUT, z0 - fz * OUT
                        for IN in (300.0,):
                            wx, wz = x0 + fx * IN, z0 + fz * IN
                            s_here = heights(T, np.array([[wx, wz]]))[0]
                            if np.isnan(s_here): continue
                            above = top(np.array([[wx, wz]]), surf - 50, surf + 3000)[0]
                            if not np.isnan(above): continue                  # something solid over the water there
                            g = top(np.array([[sx, sz]]), surf + 30, surf + 1500)[0]
                            if np.isnan(g): continue
                            out.append((o.name, "/".join(o.path[-1:]), round(sx), round(g + 10), round(sz), fx, fz, round(g - surf)))
                            break
                        else: continue
                        break
    for r in out: print("%-14s %-28s stand (%d, %d, %d) facing (%d, %d) ground %+d over the water" % r)
    print("%d candidates" % len(out))

if __name__ == "__main__":
    main()
