"""Ground-floor map of C1_4 (levelmap pathfinder cells) as ASCII, for picking test spots (walls-water-1224.md)."""
import os, sys
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [T, os.path.join(T, "re")]
import numpy as np, levelmap as LM
zp = os.path.join(os.path.dirname(T), "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip")
lev = LM.Level(zp); c, res = LM.pf_cells(lev); print("cells", len(c), "res", res)
x0, x1, z0, z1, ylo, yhi = [float(v) for v in (sys.argv[1:7] or (-3000, 2500, -500, 7000, 60, 200))]
s = 100.0; W, H = int((x1 - x0) / s) + 1, int((z1 - z0) / s) + 1
m = [[" "] * W for _ in range(H)]
for p in c:
    if ylo <= p[1] <= yhi and x0 <= p[0] <= x1 and z0 <= p[2] <= z1: m[int((p[2] - z0) / s)][int((p[0] - x0) / s)] = "."
for ch in LM.characters(lev):
    p = ch["pos"] if isinstance(ch, dict) else ch[2]; n = ch["name"] if isinstance(ch, dict) else ch[0]
    if ylo - 60 <= p[1] <= yhi + 60 and x0 <= p[0] <= x1 and z0 <= p[2] <= z1:
        m[int((p[2] - z0) / s)][int((p[0] - x0) / s)] = "G"; print(n, [round(v) for v in p])
for k in range(H - 1, -1, -1): print("%6d %s" % (z0 + k * s, "".join(m[k])))
print("x from", x0, "1 col = 1 m")
