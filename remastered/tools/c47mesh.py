"""Mesh access for c47spk levels (read; append-style write lives in c47_transplant.py).
Header p: [0]dbl [1]exc [2]name [3]mtx [4]pos [5]type|flags<<16 [6]vert float off [7]quad idx off
          [8]tri idx off [9]ftxo [10]nverts [11]nquads [12]ntris [13]color [14]unknown
"""
import struct, hashlib

def has_mesh(lv, o): return bool(lv.header(o.hoff)[5] >> 16 & 0x20)

def uv2_slots(faces):
    """Lightmap UV slots of a face list (6-u16 face records): the engine (EngineData level loader, 2026-12-03) gives
    EVERY face whose lightmap field f[3] is nonzero 8 floats at the mesh's uv2 offset - a real lightmap id (lit, flag
    0xC0) reads them, 0xFFFF ("default lightmap") gets 0,0 1,0 1,1 0,1 WRITTEN there. The hi-res weapon models are all
    0xFFFF faces without the lit flag: a mesh appended with no uv2 space for them had the engine write past the UV
    buffer into the PEXC copy behind it (C1_1's briefing laptop crashed on the negotiator's skin) or over the next
    mesh's UVs."""
    return sum(1 for f in faces if f[3])

def uv2_overruns(lv):
    """[text] for each mesh whose lightmap UV slots (uv2_slots) run past PUVC's end or over another mesh's uv1."""
    R = lambda t: lv.root.find(t).maindata
    x = R("XTFP"); u = len(R("CVUP")); seen = {}; bad = []
    for o in lv.objects:
        if not has_mesh(lv, o): continue
        f0 = lv.header(o.hoff)[9]
        if f0 & 0x80000000: f0 = struct.unpack_from("<I", R("TADP"), f0 & 0x7FFFFFFF)[0]
        if not f0 or f0 in seen: continue
        uv1, uv2, nf = struct.unpack_from("<III", x, f0 - 1)
        fs = [struct.unpack_from("<6H", x, f0 - 1 + 12 + 12 * i) for i in range(nf)]
        n1 = sum(1 for f in fs if f[0] & 0x30)
        seen[f0] = (o, uv1 * 4, uv1 * 4 + n1 * 32, uv2 * 4, uv2 * 4 + uv2_slots(fs) * 32)
    # (the pair test as numpy masks: the nested pure-python loop was O(n^2) per level - over 25 min on C4_1 with thousands of
    # meshes, which made test_guard_patch_stack time out; same messages in the same order)
    import numpy as np
    ent = list(seen.items())
    A2 = np.array([e[1][3] for e in ent], dtype=np.int64); B2 = np.array([e[1][4] for e in ent], dtype=np.int64)
    C1 = np.array([e[1][1] for e in ent], dtype=np.int64); D1 = np.array([e[1][2] for e in ent], dtype=np.int64)
    has_uv1 = D1 > C1
    for i, (f0, (o, a1, b1, a2, b2)) in enumerate(ent):
        name = "/".join(o.path[-1:] + [o.name])
        if b2 > u: bad.append("%s: lightmap UVs %d..%d past the UV buffer's end %d" % (name, a2, b2, u))
        if b2 > a2:
            hit = has_uv1 & (A2[i] < D1) & (C1 < B2[i]); hit[i] = False
            for j in np.nonzero(hit)[0]:
                bad.append("%s: lightmap UVs over %s's UVs" % (name, ent[int(j)][1][0].name))
    return bad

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
        ntex = sum(1 for f in faces if f[0] & 0x30); nlit = uv2_slots(faces)
        u = R("CVUP")
        uv1 = u[uv1off * 4: uv1off * 4 + ntex * 32]; uv2 = u[uv2off * 4: uv2off * 4 + nlit * 32]
    return {"p": p, "verts": verts, "quads": quads, "tris": tris, "ftx": ftx, "uv1": uv1, "uv2": uv2}

def mesh_hash(m):
    return hashlib.md5(b"|".join([m["verts"], m["quads"], m["tris"], m["ftx"], m["uv1"]])).hexdigest()[:10]

def texids(m):
    return sorted({struct.unpack_from("<6H", m["ftx"], i * 12)[2] for i in range(len(m["ftx"]) // 12)
                   if struct.unpack_from("<6H", m["ftx"], i * 12)[0] & 0x30})
