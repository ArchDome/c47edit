"""Scratch (saves): which built levels / laptops have a mesh whose lightmap UV slots (the engine writes 32 bytes per
face with a lightmap field != 0 at uv2off) run past PUVC's end or over another mesh's UVs?"""
import os, sys, glob, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import c47spk as S, c47mesh as M
def scan(z):
    L = S.Level(z); R = lambda t: L.root.find(t).maindata
    x = R("XTFP"); u = len(R("CVUP")); seen = {}; bad = []; used = []
    for o in L.objects:
        if not M.has_mesh(L, o): continue
        p = L.header(o.hoff); f0 = p[9]
        if f0 & 0x80000000: f0 = struct.unpack_from("<I", R("TADP"), f0 & 0x7FFFFFFF)[0]
        if not f0 or f0 in seen: continue
        uv1, uv2, nf = struct.unpack_from("<III", x, f0 - 1)
        fs = [struct.unpack_from("<6H", x, f0 - 1 + 12 + 12 * i) for i in range(nf)]
        n1 = sum(1 for f in fs if not f[2] & 0x8000); n2 = sum(1 for f in fs if f[3])
        seen[f0] = (o, uv1 * 4, uv1 * 4 + n1 * 32, uv2 * 4, uv2 * 4 + n2 * 32)
    for f0, (o, a1, b1, a2, b2) in seen.items():
        for g0, (q, c1, d1, c2, d2) in seen.items():
            if g0 != f0 and b2 > a2 and a2 < d1 and c1 < b2: bad.append("%s: uv2 writes over %s's uv1" % (o.name, q.name))
        if b2 > u: bad.append("%s: uv2 %d..%d past PUVC end %d (+%d)" % ("/".join(o.path[-1:] + [o.name]), a2, b2, u, b2 - u))
    return bad
for z in sys.argv[1:] or sorted(glob.glob(os.path.join(os.path.dirname(__file__), "..", "..", "build", "Hitman Codename 47 TEST", "C*", "*.zip"))):
    try: b = scan(z)
    except Exception as e: b = ["error %r" % e]
    print(os.path.basename(z), "OK" if not b else b[:4])
