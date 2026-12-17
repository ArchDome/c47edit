"""Remastered and Restored: C1_4 - the sea round Lee Hong's HQ reaches the horizon (switch `wide_sea`).

Owner, playtest 031: "extend the ocean around Lee Hong's HQ so it looks ok with our expanded draw distance". The sea is
one flat plane, OceanWater (C1-4_TriadLeaderHQOutside; 543 vertices, local x -7300..8639, z -4772..8450, y 0). With
c47menu DrawDistance=250 its straight outer edges show. Its texture coordinates are a plain projection of the plane
(u = 0.0005 x + 1.9, v = -0.0005 z + 1.7, exact to 1e-4), so:
- the vertices on the three open-sea edges (x = -7300, x = 8639, z = 8450) move out by EXTEND units; the shore side
  (z -4772..-2600, jagged) and every inner vertex stay where they are;
- every texture coordinate is recomputed from that projection, so the wave texture keeps its size (scaling the whole
  plane, tried 2026-11-29, only stretched it).
Same vertex / face / UV counts: the level's chunks keep their sizes. The face list's UVs come triangles first, then
quads (each 4 pairs; a triangle's 4th pair is 0,0 and stays so).
"""
import struct
import numpy as np

NAME = "OceanWater"
EXTEND = 40000.0                  # 400 m past each open edge
U_A, U_B, V_A, V_B = 0.0005, 1.9, -0.0005, 1.7

def apply(lv):
    import c47mesh as M
    obs = [o for o in lv.objects if o.name == NAME]
    if len(obs) != 1: return False
    o = obs[0]; m = M.mesh_raw(lv, o); p = m["p"]
    if p[9] & 0x80000000 or not p[9]: return False
    R = lambda t: lv.root.find(t)
    v = np.frombuffer(m["verts"], np.float32).reshape(-1, 3).copy()
    if len(v) != 543 or v[:, 1].any(): return False                  # not the stock plane: leave it
    x0, x1, z1 = v[:, 0].min(), v[:, 0].max(), v[:, 2].max()
    if abs(x0 + 7300) > 1 or abs(x1 - 8639.15) > 1 or abs(z1 - 8450) > 1: return False
    v[np.abs(v[:, 0] - x0) < 1, 0] -= EXTEND
    v[np.abs(v[:, 0] - x1) < 1, 0] += EXTEND
    v[np.abs(v[:, 2] - z1) < 1, 2] += EXTEND
    rev = bytearray(R("REVP").maindata); rev[p[6] * 4: p[6] * 4 + p[10] * 12] = v.astype(np.float32).tobytes()
    q = np.frombuffer(m["quads"], np.uint16).reshape(-1, 4) // 2
    t = np.frombuffer(m["tris"], np.uint16).reshape(-1, 3) // 2
    faces = [list(f) for f in t] + [list(f) for f in q]
    uv = np.zeros((len(faces), 4, 2), np.float32)
    for i, f in enumerate(faces):
        for c, vi in enumerate(f):
            uv[i, c] = (U_A * v[vi, 0] + U_B, V_A * v[vi, 2] + V_B)
    old = np.frombuffer(m["uv1"], np.float32).reshape(-1, 4, 2)
    if old.shape != uv.shape: return False
    x = R("XTFP").maindata; uv1off = struct.unpack_from("<I", x, p[9] - 1)[0]
    cvu = bytearray(R("CVUP").maindata); cvu[uv1off * 4: uv1off * 4 + uv.nbytes] = uv.tobytes()
    R("REVP").maindata = bytes(rev); R("CVUP").maindata = bytes(cvu)
    lv.dirty.add(lv.objects[0])
    return True
