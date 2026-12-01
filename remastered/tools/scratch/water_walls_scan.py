"""Scratch (playtest 004: remove invisible walls by water): per level, the invisible walk blockers (ZSTDOBJ NoWalk 1,
Invisible 1, not the elevator door blockers) and the water surfaces (names with Water / River / Ocean / Pond / Sea),
with world boxes, and which blockers stand within MARGIN of a water surface (in x/z, above it in y).
usage: python water_walls_scan.py C4_ColombianRainForest/C4_1.zip [all]   (the clean GOG copy)"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import c47spk as S, c47mesh as M, testcopy, headless
MARGIN = 600.0
rel = sys.argv[1]; show_all = len(sys.argv) > 2
fresh = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")
lv = S.Level(os.path.join(fresh, rel)); W = testcopy.world_positions(lv)

def box(o):
    if not (M.has_mesh(lv, o) and o.id in W): return None
    v = np.frombuffer(M.mesh_raw(lv, o)["verts"], dtype="<f4").reshape(-1, 3)
    w = (np.c_[v, np.ones(len(v))] @ W[o.id])[:, :3]
    return w.min(0), w.max(0)

walls, water = [], []
for o in lv.objects:
    full = "/".join(o.path + [o.name])
    if o.classname == "ZSTDOBJ":
        pr = {k: v for k, t, v in o.props()}
        if pr.get("NoWalk") == 1 and pr.get("Invisible") == 1 and "Door" not in full and "Dooor" not in full:
            b = box(o)
            if b: walls.append((full, b))
    if any(k in o.name.lower() for k in ("water", "river", "ocean", "pond", "sea", "lake")) and "sound" not in o.name.lower():
        b = box(o)
        if b: water.append((full, b))
fmt = lambda b: "%s..%s" % ([round(float(x)) for x in b[0]], [round(float(x)) for x in b[1]])
print("water:")
for n, b in water: print("  %-80s %s" % (n[-80:], fmt(b)))
print("invisible blockers: %d" % len(walls))
for n, b in walls:
    near = [wn.rsplit("/", 1)[-1] for wn, wb in water
            if b[0][0] < wb[1][0] + MARGIN and b[1][0] > wb[0][0] - MARGIN and b[0][2] < wb[1][2] + MARGIN
            and b[1][2] > wb[0][2] - MARGIN and b[1][1] > wb[0][1] - 50]
    if near or show_all: print("  %-80s %s  near %s" % (n[-80:], fmt(b), near))
