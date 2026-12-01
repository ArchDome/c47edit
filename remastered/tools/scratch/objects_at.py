"""Scratch: every object of a level (the built copy) whose world mesh box overlaps a given box, with its key flags.
usage: python objects_at.py <chapter> <tag> x0,y0,z0 x1,y1,z1"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, testcopy, c47spk as S, c47mesh as M
import numpy as np
CH, TAG = sys.argv[1:3]; A = np.array([float(v) for v in sys.argv[3].split(",")]); B = np.array([float(v) for v in sys.argv[4].split(",")])
lv = S.Level(os.path.join(headless.GAME, CH, TAG + ".zip")); W = testcopy.world_positions(lv)
for o in lv.objects:
    if o.id not in W or not M.has_mesh(lv, o): continue
    v = np.frombuffer(M.mesh_raw(lv, o)["verts"], dtype="<f4").reshape(-1, 3)
    if not len(v): continue
    w = (np.c_[v, np.ones(len(v))] @ W[o.id])[:, :3]; lo, hi = w.min(0), w.max(0)
    if np.all(lo <= B) and np.all(hi >= A):
        pr = {k: v for k, t, v in o.props()} if o.classname == "ZSTDOBJ" else {}
        print("%-10s %-60s %s..%s NoWalk %s Inv %s Bg %s Shot %s" % (o.classname, "/".join(o.path[-2:] + [o.name])[-60:],
              [round(float(x)) for x in lo], [round(float(x)) for x in hi], pr.get("NoWalk"), pr.get("Invisible"), pr.get("Background"), pr.get("Shot")))
