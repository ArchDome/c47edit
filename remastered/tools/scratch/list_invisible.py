"""Scratch (playtest 004: invisible walls that stop bodies): every ZSTDOBJ of a level with Invisible=1 or NoWalk=1,
with its property flags and world bounding box (mesh vertices through the object's world matrix).
usage: python list_invisible.py C2_RotterdamHarbor/C2_1.zip [name filter]   (the clean GOG copy)"""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import c47spk as S, c47mesh as M, testcopy
rel = sys.argv[1]; filt = sys.argv[2].lower() if len(sys.argv) > 2 else ""
lv = S.Level(os.path.join(C47, "Hitman Codename 47 GOG FRESH", rel)); W = testcopy.world_positions(lv)
n = 0
for o in lv.objects:
    if o.classname != "ZSTDOBJ" or filt not in (o.name + "/".join(o.path)).lower(): continue
    pr = {k: v for k, t, v in o.props()}
    if not (pr.get("Invisible") == 1 or pr.get("NoWalk") == 1): continue
    box = "-"
    if M.has_mesh(lv, o) and o.id in W:
        v = np.frombuffer(M.mesh_raw(lv, o)["verts"], dtype="<f4").reshape(-1, 3)
        w = np.c_[v, np.ones(len(v))] @ W[o.id]
        lo, hi = w[:, :3].min(0), w[:, :3].max(0); box = "%s..%s" % ([round(float(x)) for x in lo], [round(float(x)) for x in hi])
    n += 1
    print("%-26s %-44s NoWalk %s Invis %s Shot %s Coli3 %s Bg %s  %s" % (o.name, "/".join(o.path)[-44:], pr.get("NoWalk"),
          pr.get("Invisible"), pr.get("Shot"), pr.get("Coli3"), pr.get("Background"), box))
print(n, "objects")
