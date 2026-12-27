"""Import .glb models (mesh, UVs, embedded textures) into C47 level meshes - new guns, or a gun's moving parts.

python c47_glb.py TARGET.zip OUT.zip OBJECT_SUFFIX=MODEL.glb[:EXCLUDE_REGEX] ...
  e.g.  Items/GunHardBaller/Hardballer="Silverballer.glb:Silencer"  Items/GunHardBaller/Hardballer_Slide="Silverballer Slide.glb"
Each object (matched by the end of its path, as c47_transplant does) gets the model's mesh; a moving part (a slide,
a hammer) is simply its own object with its own .glb. Several objects may take the same .glb (the Hardballer's
Hardballer_Slide and Hardballer_Slide_MatPos_Activate both carry the slide).

Same result as c47edit's Import (editors/c47edit-master: ModelImporter.cpp ImportWithAssimp + texture.cpp
ImportTexture), so models made for c47edit come out the same - checked by tests/test_glb_import.py, which re-imports
the owner's c47edit Silverballer (C1_3) from its .glb files and compares:
  - every mesh of the file (node transforms NOT applied: each mesh's own coordinates; the frame c47edit imports in,
    so a model lines up with the game's item the same way) - z negated (glTF right-handed -> the game's left-handed),
    winding kept; vertices merged by position across the whole file; triangles only; index = vertex x 2;
    (c47edit's source also doubles double-sided faces and flags alpha textures: apply(double_sided=, alpha=), off by
    default - the c47edit build the owner used did neither);
  - a face record (6 x u16): flags (0x20 = bilinear texture when the mesh has UVs and a texture, | 0x200 when the
    texture has any alpha < 255), 0, texture id, 0, 0, 0; per textured face 8 floats of UVs (3 corners + 1 unused),
    the glTF values as stored in the file; a double-sided material adds each face again reversed;
  - textures (the material's base colour image) appended to Pack.PAL (RGBA, tag "RGBA") and Pack.DXT (DXT1):
    id u32, height u16, width u16, mipmaps u32 1, flags u32 0x14, u32 0x12345678, the image name + NUL, size, pixels;
    an image is named by its glTF name (else the material's); an identical texture of that name in the level is reused.
Limits (the engine's, per c47edit): 16384 vertices, 10000 faces per mesh.
"""
import io, json, os, re, struct, sys, zipfile
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c47spk as S, c47mesh as M
from c47_transplant import find_by_suffix, tex_ids

MAX_VERTS, MAX_FACES = 16384, 10000
TEX_FLAGS, TEX_RANDOM = 0x14, 0x12345678
TAG_RGBA = struct.unpack("<I", b"ABGR")[0]          # c47edit's 'RGBA' / 'DXT1' multi-char constants as stored
TAG_DXT1 = struct.unpack("<I", b"1TXD")[0]

# ---------------------------------------------------------------- glTF reading
_CT = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
_NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}

def read_glb(path):
    """-> (json dict, binary chunk bytes)."""
    d = open(path, "rb").read()
    magic, ver, ln = struct.unpack_from("<4sII", d, 0)
    if magic != b"glTF" or ver != 2: raise SystemExit("%s: not a glTF 2 .glb" % path)
    p, js, binc = 12, None, b""
    while p < ln:
        clen, ctype = struct.unpack_from("<I4s", d, p)
        body = d[p + 8: p + 8 + clen]
        if ctype == b"JSON": js = json.loads(body.decode("utf-8"))
        elif ctype == b"BIN\0": binc = body
        p += 8 + clen
    return js, binc

def _accessor(js, binc, i):
    a = js["accessors"][i]; bv = js["bufferViews"][a["bufferView"]]
    n, nc, ct = a["count"], _NC[a["type"]], _CT[a["componentType"]]
    size = struct.calcsize("<" + ct)
    stride = bv.get("byteStride") or nc * size
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    rows = [struct.unpack_from("<%d%s" % (nc, ct), binc, off + k * stride) for k in range(n)]
    out = np.array(rows, dtype=np.float64 if ct == "f" else np.int64)
    if a.get("normalized") and ct != "f":
        out = out / float((1 << (8 * size - (1 if ct.islower() else 0))) - 1)
    return out

def _image(js, binc, tex_index):
    t = js["textures"][tex_index]; src = t.get("source")
    if src is None: return None, None
    im = js["images"][src]
    if "bufferView" not in im: raise SystemExit("external image files are not supported (embed the textures in the .glb)")
    bv = js["bufferViews"][im["bufferView"]]
    data = binc[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]
    return Image.open(io.BytesIO(data)).convert("RGBA"), im.get("name")

def load_parts(path, exclude=None):
    """The file's primitives in order: dicts with pos (n,3), tris (m,3), uv (n,2) or None, image (PIL RGBA) or None,
    texname, double (bool). exclude: regex on mesh / material / node names (e.g. "Silencer")."""
    js, binc = read_glb(path)
    names = {}                                        # mesh index -> node names using it
    for nd in js.get("nodes", []):
        if "mesh" in nd: names.setdefault(nd["mesh"], []).append(nd.get("name", ""))
    out = []
    for mi, mesh in enumerate(js.get("meshes", [])):
        for prim in mesh["primitives"]:
            if prim.get("mode", 4) != 4: continue     # triangles only
            mat = js["materials"][prim["material"]] if "material" in prim else {}
            label = " ".join([mesh.get("name", ""), mat.get("name", "")] + names.get(mi, []))
            if exclude and re.search(exclude, label, re.I): continue
            at = prim["attributes"]
            pos = _accessor(js, binc, at["POSITION"])
            tris = (_accessor(js, binc, prim["indices"]).reshape(-1, 3) if "indices" in prim
                    else np.arange(len(pos)).reshape(-1, 3))
            uv = _accessor(js, binc, at["TEXCOORD_0"]) if "TEXCOORD_0" in at else None
            img = texname = None
            bct = mat.get("pbrMetallicRoughness", {}).get("baseColorTexture")
            if bct is not None:
                img, texname = _image(js, binc, bct["index"])
                texname = texname or mat.get("name") or "glb texture"
            out.append(dict(pos=pos, tris=tris, uv=uv, image=img, texname=texname, double=bool(mat.get("doubleSided")),
                            label=label))
    return out

def fill_untextured(parts):
    """Give the parts without a texture the texture of the textured part they touch (most shared corner positions), every
    corner at one plain texel of it. The engine reads a mesh's UV list by FACE NUMBER, but the list has records for the
    textured faces only: each untextured face shifts the UVs of all the faces after it by one. Silverballer Slide.glb has six
    (the underside of its rear sight, never seen): its insignia and lettering were torn and moved in the shop and in the
    missions (owner 2026-12-24; tasks/notes/shop-ballers-1224.md)."""
    bare = [p for p in parts if p["uv"] is None or p["image"] is None]
    solid = [p for p in parts if p["uv"] is not None and p["image"] is not None]
    if not bare or not solid: return parts
    corners = lambda p: {tuple(v) for v in np.round(p["pos"], 4).tolist()}
    for p in bare:
        q = max(solid, key=lambda s: len(corners(s) & corners(p)))
        at = q["uv"][[int(i) for i in q["tris"][0]]].mean(0)
        p.update(uv=np.tile(at, (len(p["pos"]), 1)), image=q["image"], texname=q["texname"])
    return parts

# ---------------------------------------------------------------- game mesh
def build_mesh(parts, texid_of):
    """parts -> {verts, tris, quads, faces (list of 6-tuples), uv1} in the game's layout. texid_of(part) -> id or None."""
    vid = {}; verts = []; tris = []; faces = []; uvs = []
    for p in parts:
        tid = texid_of(p) if p["uv"] is not None else None             # no UVs: untextured, no texture added
        textured = tid is not None
        flags = (0x20 if textured else 0) | (0x200 if textured and p["alpha"] else 0)
        remap = []
        for x, y, z in p["pos"]:
            k = (np.float32(x).item(), np.float32(y).item(), np.float32(z).item())
            if k not in vid: vid[k] = len(verts); verts.append(k)
            remap.append(vid[k])
        for f in p["tris"]:
            ind = [remap[int(i)] * 2 for i in f]
            sides = [ind, [ind[0], ind[2], ind[1]]] if p["double"] else [ind]
            for s, idx in enumerate(sides):
                tris.extend(idx); faces.append((flags, 0, tid if textured else 0, 0, 0, 0))
                if textured:
                    c = [p["uv"][int(i)] for i in f]
                    if s: c = [c[0], c[2], c[1]]
                    uvs.extend([c[0][0], c[0][1], c[1][0], c[1][1], c[2][0], c[2][1], 0.0, 0.0])
    if len(verts) > MAX_VERTS: raise SystemExit("%d vertices: the game's limit is %d" % (len(verts), MAX_VERTS))
    if len(faces) > MAX_FACES: raise SystemExit("%d faces: the game's limit is %d per mesh" % (len(faces), MAX_FACES))
    v = np.array(verts, np.float32); v[:, 2] = -v[:, 2]             # glTF right-handed -> the game's left-handed
    return dict(verts=v.tobytes(), tris=struct.pack("<%dH" % len(tris), *tris), quads=b"", faces=faces,
                uv1=struct.pack("<%df" % len(uvs), *uvs))

def dxt1(img):
    """RGBA image -> DXT1 blocks (Pillow's BC1 encoder; the DDS header dropped)."""
    b = io.BytesIO(); img.convert("RGBA").save(b, "DDS", pixel_format="DXT1")
    d = b.getvalue(); assert d[:4] == b"DDS "
    return d[128:]

def texture_chunks(img, name, texid):
    w, h = img.size
    head = struct.pack("<IHHIII", texid, h, w, 1, TEX_FLAGS, TEX_RANDOM) + name.encode("latin-1", "replace") + b"\0"
    rgba = img.convert("RGBA").tobytes(); dx = dxt1(img)
    return head + struct.pack("<i", len(rgba)) + rgba, head + struct.pack("<i", len(dx)) + dx

def _chunk(tag, data):
    c = S.Chunk(); c.tag = tag; c.has_sub = c.has_multi = False; c.subchunks = []; c.multidata = []; c.maindata = data
    return c

# ---------------------------------------------------------------- level writing
def apply(target_zip, out_zip, jobs, log=print, double_sided=False, alpha=False, fill=True):
    """jobs: [(object suffix, glb path, exclude regex or None)]. Writes out_zip; returns {suffix: mesh stats}.
    double_sided / alpha: honour glTF doubleSided (faces added reversed) / flag textures with alpha (0x200) - c47edit's
    source does both, but the c47edit build the owner's Silverballer came from did neither (its meshes match only
    without them; test_glb_import), so both are off by default. fill: no face without a texture (fill_untextured)."""
    T = S.Level(target_zip); zt = zipfile.ZipFile(target_zip)
    pal, dxt = (S.read_chunk(zt.read(m)) for m in ("Pack.PAL", "Pack.DXT"))
    lgt = set(tex_ids(S.read_chunk(zt.read("Pack.LGT")))) if "Pack.LGT" in zt.namelist() else set()
    next_id = max(list(tex_ids(pal)) + list(tex_ids(dxt)) + list(lgt) + [0]) + 1
    by_name = {}
    for c in pal.subchunks:
        d = c.maindata
        if len(d) > 20: by_name.setdefault(d[20:d.index(b"\0", 20)].decode("latin-1"), []).append(c)
    pal_by_id, dxt_by_id = tex_ids(pal), tex_ids(dxt)
    made = {}                                         # (name, pixel bytes) -> id
    def texid_of(p):
        nonlocal next_id
        if p["image"] is None: return None
        key = (p["texname"], p["image"].tobytes())
        if key in made: return made[key]
        tid = None
        for c in by_name.get(p["texname"], []):       # identical texture already in the level: reuse it
            old = struct.unpack_from("<I", c.maindata, 0)[0]
            if c.tag == TAG_RGBA and texture_chunks(p["image"], p["texname"], old)[0] == c.maindata and old in dxt_by_id:
                tid = old; break
        if tid is None:
            tid = next_id; next_id += 1
            a, b = texture_chunks(p["image"], p["texname"], tid)
            pal.subchunks.append(_chunk(TAG_RGBA, a)); dxt.subchunks.append(_chunk(TAG_DXT1, b))
        made[key] = tid
        return tid
    R = lambda t: T.root.find(t)
    heads = bytearray(R("AEHP").maindata)
    built, stats = {}, {}
    for suf, glb, excl in jobs:
        key = (os.path.abspath(glb), excl)
        if key not in built:
            parts = load_parts(glb, excl)
            if not parts: raise SystemExit("%s: no meshes left (exclude %r)" % (glb, excl))
            if fill: fill_untextured(parts)
            for p in parts:
                p["alpha"] = alpha and p["image"] is not None and np.asarray(p["image"])[:, :, 3].min() < 255
                p["double"] = double_sided and p["double"]
            m = build_mesh(parts, texid_of)
            rev, caf, xtf, cvu = (bytearray(R(t).maindata) for t in ("REVP", "CAFP", "XTFP", "CVUP"))
            voff = len(rev) // 4; rev += m["verts"]
            qoff = len(caf) // 2; caf += m["quads"]
            toff = len(caf) // 2; caf += m["tris"]
            uv1o = len(cvu) // 4; cvu += m["uv1"]; uv2o = len(cvu) // 4
            ftxo = len(xtf) + 1
            xtf += struct.pack("<III", uv1o, uv2o, len(m["faces"])) + b"".join(struct.pack("<6H", *f) for f in m["faces"])
            T.add_ftx_faces(len(m["faces"]))
            R("REVP").maindata, R("CAFP").maindata, R("XTFP").maindata, R("CVUP").maindata = bytes(rev), bytes(caf), bytes(xtf), bytes(cvu)
            nv, nt = len(m["verts"]) // 12, len(m["tris"]) // 6
            built[key] = (voff, qoff, toff, ftxo, nv, nt)
            u = np.frombuffer(m["uv1"], "<f4").reshape(-1, 8)[:, :6] if m["uv1"] else np.zeros((0, 6), np.float32)
            stats[glb, excl] = dict(verts=nv, tris=nt, faces=len(m["faces"]), textured=len(u),
                                    uv=(float(u.min()), float(u.max())) if len(u) else None,
                                    bbox=(np.frombuffer(m["verts"], "<f4").reshape(-1, 3).min(0).round(2).tolist(),
                                          np.frombuffer(m["verts"], "<f4").reshape(-1, 3).max(0).round(2).tolist()))
        voff, qoff, toff, ftxo, nv, nt = built[key]
        o = find_by_suffix(T, suf)
        if not M.has_mesh(T, o): raise SystemExit("%s: not a mesh object" % suf)
        h = list(T.header(o.hoff))
        h[6], h[7], h[8], h[9], h[10], h[11], h[12], h[14] = voff, qoff, toff, ftxo, nv, 0, nt, 0
        n = min(15, (len(heads) - o.hoff) // 4)
        struct.pack_into("<%dI" % n, heads, o.hoff, *h[:n])
        log("  %s <- %s: %d verts, %d tris" % (suf, os.path.basename(glb), nv, nt))
    R("AEHP").maindata = bytes(heads)
    ixtp = R("IXTP")                                  # "last texture id": the engine sizes its texture table from it
    ixtp.maindata = struct.pack("<I", max(struct.unpack_from("<I", ixtp.maindata, 0)[0], next_id - 1)) + ixtp.maindata[4:]
    for pk in (pal, dxt): pk.subchunks.sort(key=lambda c: struct.unpack_from("<I", c.maindata, 0)[0])
    spk = T.build_spk()
    new = {"Pack.PAL": bytes(S.write_chunk(pal, bytearray())), "Pack.DXT": bytes(S.write_chunk(dxt, bytearray()))}
    with zipfile.ZipFile(out_zip, "w") as zout:
        for info in zt.infolist():
            zi = zipfile.ZipInfo(info.filename, info.date_time); zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zout.writestr(zi, spk if info.filename == T.spkname else new.get(info.filename) or zt.read(info.filename))
    return {suf: stats[g, e] for suf, g, e in jobs}

def parse_job(arg):
    suf, rest = arg.split("=", 1)
    glb, excl = (rest.rsplit(":", 1) + [None])[:2] if re.search(r"\.glb:", rest, re.I) else (rest, None)
    return suf, glb, excl

if __name__ == "__main__":
    if len(sys.argv) < 4: raise SystemExit(__doc__)
    apply(sys.argv[1], sys.argv[2], [parse_job(a) for a in sys.argv[3:]])
