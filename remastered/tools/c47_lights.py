"""Dump a level's light objects (ZLIGHT family) with WORLD positions: python tools/c47_lights.py <level.zip> [out.txt] [--all]

One line per light: "x y z farrange class castshadows local name". World position = the object's local matrix composed with its parents'
(row vectors, group = local @ R + t, as c47_to_glb / rr_detonator_grip). Default: only CastShadows=1 lights.
"""
import math, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import c47spk as S

def local_matrix(lv, h):
    pos = struct.unpack_from("<3f", lv.root.find("SOPP").maindata, h[4])
    mo = struct.unpack_from("<4i", lv.root.find("XTMP").maindata, h[3] * 16)
    mc = [v / 1073741824.0 for v in mo]
    r2 = np.array([mc[0], mc[1], math.sqrt(max(0.0, 1 - mc[0] ** 2 - mc[1] ** 2))])
    r1 = np.array([mc[2], mc[3], math.sqrt(max(0.0, 1 - mc[2] ** 2 - mc[3] ** 2))])
    if mo[0] & 1: r2[2] = -r2[2]
    if mo[2] & 1: r1[2] = -r1[2]
    m = np.identity(4); m[0, :3] = np.cross(r1, r2); m[1, :3] = r1; m[2, :3] = r2; m[3, :3] = pos
    return m

def lights(path, all_lights=False):
    lv = S.Level(path); out = []
    parent = {}
    for o in lv.objects:
        for sc in o.chunk.subchunks:
            parent[id(sc)] = o
    objs = {id(o.chunk): o for o in lv.objects}
    cache = {}
    def world(o):
        k = id(o.chunk)
        if k not in cache:
            m = local_matrix(lv, lv.header(o.hoff)); p = parent.get(k)
            cache[k] = m @ world(p) if p is not None else m
        return cache[k]
    for o in lv.objects:
        cn = o.classname
        if cn not in ("ZLIGHT", "ZOMNILIGHT", "ZSPOTLIGHT", "ZBOXLIGHT", "ZVOLLIGHT"): continue
        try: cast = int(o.get("CastShadows")); far = float(o.get("FarRange")); loc = int(o.get("Local"))
        except Exception: continue
        if not cast and not all_lights: continue
        w = world(o)[3, :3]
        out.append((w[0], w[1], w[2], far, cn, cast, loc, o.name))
    return out

if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    ls = lights(a[0], "--all" in sys.argv)
    txt = "".join("%.1f %.1f %.1f %.0f %s %d %d %s\n" % l for l in ls)
    if len(a) > 1: open(a[1], "w").write(txt)
    else: sys.stdout.write(txt[:3000])
    print(len(ls), "lights", file=sys.stderr)
