"""Mesh access for c47spk levels (read; append-style write lives in c47_transplant.py).
Header p: [0]dbl [1]exc [2]name [3]mtx [4]pos [5]type|flags<<16 [6]vert float off [7]quad idx off
          [8]tri idx off [9]ftxo [10]nverts [11]nquads [12]ntris [13]color [14]unknown
"""
import struct, hashlib

def has_mesh(lv, o): return bool(lv.header(o.hoff)[5] >> 16 & 0x20)

def mesh_raw(lv, o):
    p = lv.header(o.hoff)
    R = lambda t: lv.root.find(t).maindata
    verts = R("REVP")[p[6] * 4: p[6] * 4 + p[10] * 12]
    quads = R("CAFP")[p[7] * 2: p[7] * 2 + p[11] * 8]
    tris = R("CAFP")[p[8] * 2: p[8] * 2 + p[12] * 6]
    ftx = uv1 = uv2 = b""
    ftxo = p[9]
    if ftxo & 0x80000000:                     # mesh with texture-animation extension (TADP chunk)
        ftxo = struct.unpack_from("<I", R("TADP"), ftxo & 0x7FFFFFFF)[0]
    if ftxo:
        x = R("XTFP"); o0 = ftxo - 1
        uv1off, uv2off, nf = struct.unpack_from("<III", x, o0)
        ftx = x[o0 + 12: o0 + 12 + nf * 12]
        faces = [struct.unpack_from("<6H", ftx, i * 12) for i in range(nf)]
        ntex = sum(1 for f in faces if f[0] & 0x30); nlit = sum(1 for f in faces if f[0] & 0xC0)
        u = R("CVUP")
        uv1 = u[uv1off * 4: uv1off * 4 + ntex * 32]; uv2 = u[uv2off * 4: uv2off * 4 + nlit * 32]
    return {"p": p, "verts": verts, "quads": quads, "tris": tris, "ftx": ftx, "uv1": uv1, "uv2": uv2}

def mesh_hash(m):
    return hashlib.md5(b"|".join([m["verts"], m["quads"], m["tris"], m["ftx"], m["uv1"]])).hexdigest()[:10]

def texids(m):
    return sorted({struct.unpack_from("<6H", m["ftx"], i * 12)[2] for i in range(len(m["ftx"]) // 12)
                   if struct.unpack_from("<6H", m["ftx"], i * 12)[0] & 0x30})
