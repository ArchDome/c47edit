"""Scratch: objects of a level zip whose world bbox covers (x,z) within R in x/z. usage: obj_at.py level.zip x z [R] [ymin ymax]"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import c47spk as S, c47mesh as M, testcopy
zp = sys.argv[1]; X, Z = float(sys.argv[2]), float(sys.argv[3]); R = float(sys.argv[4]) if len(sys.argv) > 4 else 50
lo, hi = (float(sys.argv[5]), float(sys.argv[6])) if len(sys.argv) > 6 else (-1e9, 1e9)
lv = S.Level(zp); W = testcopy.world_positions(lv)
for o in lv.objects:
    if not (M.has_mesh(lv, o) and o.id in W): continue
    v = np.frombuffer(M.mesh_raw(lv, o)["verts"], dtype="<f4").reshape(-1, 3)
    if not len(v): continue
    w = (np.c_[v, np.ones(len(v))] @ W[o.id])[:, :3]; a, b = w.min(0), w.max(0)
    if a[0] - R <= X <= b[0] + R and a[2] - R <= Z <= b[2] + R and b[1] >= lo and a[1] <= hi:
        pr = {k: val for k, t, val in o.props()} if o.classname == "ZSTDOBJ" else {}
        print("%-70s %-8s y %7.0f..%7.0f x %7.0f..%7.0f z %7.0f..%7.0f %s" % ("/".join(o.path + [o.name])[-70:], o.classname, a[1], b[1], a[0], b[0], a[2], b[2],
              {k: pr[k] for k in ("NoWalk", "Background", "Invisible") if k in pr}))
