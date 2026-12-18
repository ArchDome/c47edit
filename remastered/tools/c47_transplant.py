"""Copy weapon/item meshes (and the textures they use) from a donor level into a target level.

python c47_transplant.py DONOR.zip TARGET.zip OUT.zip Items/GunHardBaller/Hardballer Items/GunHardBaller/Hardballer_Slide ...

Each object is matched by the end of its path (e.g. "Items/GunHardBaller/Hardballer"). Mesh data is
appended to the target's vertex/face/UV buffers and the object's header is pointed at it; nothing
already in the level moves. Textures used by the copied faces are appended to Pack.PAL and Pack.DXT with
new ids. Only unlit faces (no lightmaps) and meshes without texture animation are supported.
"""
import os, struct, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c47spk as S, c47mesh as M

def path_key(o, n): return "/".join((o.path + [o.name])[-n:])

BAKE_FRAMES = ("Beretta92", "Beretta92Silenced")
# build_mod sets this from [silverballer] bake_pistol_slides: False = transplant(bake_slide=...) copies frames as they are
# (pistol_slide_at_rest shows the separate slide object instead; tasks/notes/pistol-slides.md)
BAKE = True

def slide_of(D, suf, any_frame=False):
    """The donor's slide object for a pistol frame suffix (path ending in a BAKE_FRAMES name under Items/), or None.
    any_frame: any object under Items/Gun* that has a sibling <name>_Slide (bake_slide="all")."""
    base = suf.split("#")[0]; head, name = base.rsplit("/", 1) if "/" in base else ("", base)
    if (name not in BAKE_FRAMES and not any_frame) or "Items/Gun" not in base or name.endswith("_Slide"): return None
    try: o = find_by_suffix(D, (head + "/" if head else "") + name + "_Slide")
    except SystemExit: return None
    return o if M.has_mesh(D, o) else None

def merge_meshes(a, b):
    """Mesh a with mesh b appended (triangles only, unlit faces; b's indices shifted by a's vertex count)."""
    if a["quads"] or b["quads"] or a["uv2"] or b["uv2"]: raise SystemExit("bake_slide: quads / lit faces not supported")
    na = len(a["verts"]) // 12
    tb = struct.unpack("<%dH" % (len(b["tris"]) // 2), b["tris"])
    p = list(a["p"]); p[10] += b["p"][10]; p[12] += b["p"][12]
    return {"p": tuple(p), "verts": a["verts"] + b["verts"], "quads": b"",
            "tris": a["tris"] + struct.pack("<%dH" % len(tb), *[i + 2 * na for i in tb]),
            "ftx": a["ftx"] + b["ftx"], "uv1": a["uv1"] + b["uv1"], "uv2": b""}

def find_by_suffix(lv, suffix):
    """Object whose path ends with suffix. "...#k" picks the k-th (1-based) of several objects with that path."""
    k = None
    if "#" in suffix.rsplit("/", 1)[-1] and suffix.rsplit("#", 1)[-1].isdigit():
        suffix, k = suffix.rsplit("#", 1); k = int(k)
    n = suffix.count("/") + 1
    hits = [o for o in lv.objects if path_key(o, n) == suffix]
    if k is not None:
        if len(hits) < k: raise SystemExit("%s#%d: only %d matches in %s" % (suffix, k, len(hits), lv.zpath))
        return hits[k - 1]
    if len(hits) != 1: raise SystemExit("%s: %d matches in %s" % (suffix, len(hits), lv.zpath))
    return hits[0]

def tex_ids(pack):
    return {struct.unpack_from("<I", c.maindata, 0)[0]: c for c in pack.subchunks if len(c.maindata) >= 4}

def transplant(donor_zip, target_zip, out_zip, suffixes, log=print, skip_missing=False, reuse_textures=False,
               drop_lightmaps=False, target_of=None, vert_xform=None, bake_slide=False):
    """reuse_textures: keep the donor's texture id when the target already has the identical texture under it.
    Lit faces (lightmaps) are copied only when donor and target have the identical Pack.LGT; drop_lightmaps=True
    copies them as plain textured faces instead (lightmap flag 0xC0 cleared, no lightmap UVs).
    target_of: {donor suffix: target suffix} for objects named differently in the target (default: the same path).
    vert_xform: {donor suffix: fn(vertex bytes) -> vertex bytes} applied to the copied vertices (e.g. another axis
    frame / scale; same vertex count).
    bake_slide: the pistol frames Beretta92 / Beretta92Silenced also get the donor's <name>_Slide mesh merged in. The
    engine draws the separate Slide object only once the gun has fired; at rest the slide is part of the frame mesh
    (the stock frame carries it). A hand-made frame without one shows no slide until the first shot (playtest 017)."""
    if not BAKE: bake_slide = False
    target_of = target_of or {}; vert_xform = vert_xform or {}
    tgt = lambda s: target_of.get(s, s)
    D, T = S.Level(donor_zip), S.Level(target_zip)
    if skip_missing:
        def present(lv, s):
            n = s.count("/") + 1
            return sum(1 for o in lv.objects if path_key(o, n) == s) == 1
        suffixes = [s for s in suffixes if present(T, tgt(s))]
        if not suffixes: return None
    zd, zt = zipfile.ZipFile(donor_zip), zipfile.ZipFile(target_zip)
    packs = {}
    for m in ("Pack.PAL", "Pack.DXT"):
        packs[m] = (tex_ids(S.read_chunk(zd.read(m))), S.read_chunk(zt.read(m)))
    lgt_ids = set(tex_ids(S.read_chunk(zt.read("Pack.LGT")))) if "Pack.LGT" in zt.namelist() else set()
    same_lgt = "Pack.LGT" in zt.namelist() and "Pack.LGT" in zd.namelist() and zt.read("Pack.LGT") == zd.read("Pack.LGT")
    target_tex = {m: tex_ids(packs[m][1]) for m in packs}
    next_id = max([max(tex_ids(packs[m][1])) for m in packs] + list(lgt_ids) + [0]) + 1
    texmap = {}

    def map_tex(tid):
        nonlocal next_id
        if tid not in texmap and reuse_textures and all(
                tid in target_tex[m] and target_tex[m][tid].maindata == packs[m][0][tid].maindata for m in packs if tid in packs[m][0]):
            texmap[tid] = tid                      # identical texture already there under the same id
        if tid not in texmap:
            texmap[tid] = next_id
            for m, (donor_tex, tpack) in packs.items():
                src = donor_tex.get(tid)
                if src is None: raise SystemExit("texture %d missing from donor %s" % (tid, m))
                c = S.Chunk(); c.tag = src.tag; c.has_sub = src.has_sub; c.has_multi = src.has_multi
                c.subchunks = []; c.multidata = []
                c.maindata = struct.pack("<I", next_id) + src.maindata[4:]
                tpack.subchunks.append(c)
            next_id += 1
        return texmap[tid]

    R = lambda t: T.root.find(t)
    heads = bytearray(R("AEHP").maindata)
    done = {}
    # allocate new texture ids in ascending donor-id order
    needed = set()
    for suf in suffixes:
        mm = M.mesh_raw(D, find_by_suffix(D, suf))
        needed |= set(M.texids(mm))
        sl = slide_of(D, suf, bake_slide == "all") if bake_slide else None
        if sl is not None: needed |= set(M.texids(M.mesh_raw(D, sl)))
    for tid in sorted(needed): map_tex(tid)
    for suf in suffixes:
        do, to = find_by_suffix(D, suf), find_by_suffix(T, tgt(suf))
        if not (M.has_mesh(D, do) and M.has_mesh(T, to)): raise SystemExit("%s: not a mesh object in both levels" % suf)
        m = M.mesh_raw(D, do)
        sl = slide_of(D, suf, bake_slide == "all") if bake_slide else None
        if sl is not None: m = merge_meshes(m, M.mesh_raw(D, sl))
        p = m["p"]
        if p[9] & 0x80000000: raise SystemExit("%s: texture-animated mesh not supported" % suf)
        mk = tuple(p[6:13]) + (p[14],)
        if mk not in done:
            faces = [list(struct.unpack_from("<6H", m["ftx"], i * 12)) for i in range(len(m["ftx"]) // 12)]
            uv2 = m["uv2"]                         # 32 bytes per face with a lightmap slot (M.uv2_slots), in order
            if any(f[0] & 0xC0 for f in faces) and not same_lgt:
                if not drop_lightmaps: raise SystemExit("%s: lit faces need the identical Pack.LGT" % suf)
                keep, k = b"", 0
                for f in faces:                    # a dropped lightmap gives up its slot (lightmap field 0); the
                    lit = f[0] & 0xC0; f[0] &= ~0xC0   # 0xFFFF faces keep theirs - the engine writes defaults there
                    if not f[3]: continue
                    if lit: f[3] = 0
                    else: keep += uv2[32 * k: 32 * k + 32]
                    k += 1
                uv2 = keep
            assert len(uv2) == 32 * M.uv2_slots(faces), suf
            for f in faces:
                if f[0] & 0x30: f[2] = map_tex(f[2])
                if f[0] & 0x1000: f[4] = map_tex(f[4])   # second texture (shine map; see c47lvl.copy_mesh)
            rev, caf, xtf, cvu = (bytearray(R(t).maindata) for t in ("REVP", "CAFP", "XTFP", "CVUP"))
            vx = vert_xform.get(suf)
            verts = vx(m["verts"]) if vx else m["verts"]
            assert len(verts) == len(m["verts"]), suf
            voff = len(rev) // 4; rev += verts
            qoff = len(caf) // 2; caf += m["quads"]
            toff = len(caf) // 2; caf += m["tris"]
            ftxo = 0
            if m["ftx"]:
                uv1o = len(cvu) // 4; cvu += m["uv1"]; uv2o = len(cvu) // 4; cvu += uv2
                ftxo = len(xtf) + 1
                xtf += struct.pack("<III", uv1o, uv2o, len(faces)) + b"".join(struct.pack("<6H", *f) for f in faces)
                T.add_ftx_faces(len(faces))
            R("REVP").maindata, R("CAFP").maindata, R("XTFP").maindata, R("CVUP").maindata = bytes(rev), bytes(caf), bytes(xtf), bytes(cvu)
            done[mk] = (voff, qoff, toff, ftxo)
        voff, qoff, toff, ftxo = done[mk]
        h = list(T.header(to.hoff))
        h[6], h[7], h[8], h[9] = voff, qoff, toff, ftxo
        h[10], h[11], h[12], h[13], h[14] = p[10], p[11], p[12], p[13], p[14]
        n = min(15, (len(heads) - to.hoff) // 4)
        struct.pack_into("<%dI" % n, heads, to.hoff, *h[:n])
        log("  %s: %d verts, %d tris, %d quads" % (suf, p[10], p[12], p[11]))
    R("AEHP").maindata = bytes(heads)
    ixtp = R("IXTP")                              # "last texture id": the engine sizes its texture table from it
    old_last = struct.unpack_from("<I", ixtp.maindata, 0)[0]
    ixtp.maindata = struct.pack("<I", max(old_last, next_id - 1)) + ixtp.maindata[4:]
    log("  last texture id %d -> %d" % (old_last, max(old_last, next_id - 1)))
    for m in packs:                               # the engine expects packs sorted by texture id
        packs[m][1].subchunks.sort(key=lambda c: struct.unpack_from("<I", c.maindata, 0)[0])
    log("  textures copied: " + ", ".join("%d->%d" % kv for kv in sorted(texmap.items()) if kv[0] != kv[1]))
    spk = T.build_spk()
    new_packs = {m: bytes(S.write_chunk(packs[m][1], bytearray())) for m in packs}
    with zipfile.ZipFile(out_zip, "w") as zout:
        for info in zt.infolist():
            zi = zipfile.ZipInfo(info.filename, info.date_time); zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            data = spk if info.filename == T.spkname else new_packs.get(info.filename) or zt.read(info.filename)
            zout.writestr(zi, data)
    # verify: re-read and compare transplanted meshes with the donor's
    V = S.Level(out_zip)
    for suf in suffixes:
        a, b = M.mesh_raw(D, find_by_suffix(D, suf)), M.mesh_raw(V, find_by_suffix(V, tgt(suf)))
        sl = slide_of(D, suf, bake_slide == "all") if bake_slide else None
        if sl is not None: a = merge_meshes(a, M.mesh_raw(D, sl))
        av = vert_xform[suf](a["verts"]) if suf in vert_xform else a["verts"]
        assert (av, a["quads"], a["tris"], a["uv1"]) == (b["verts"], b["quads"], b["tris"], b["uv1"]), suf
    bad = M.uv2_overruns(V)
    assert not bad, "lightmap UV slots: %s" % bad[:3]
    return texmap

if __name__ == "__main__":
    transplant(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:])


def bake_all_slides(zpath, log=print):
    """Every gun frame under Items/Gun* with a sibling <name>_Slide mesh whose vertices are not all in the frame yet gets
    the slide merged in (in place). The engine draws the separate slide object only after the first shot, so a frame
    without its slide shows a slide-less pistol until then (Silverballer, Desert Eagle, clones; playtest 031).
    Returns the number of frames changed."""
    import tempfile, shutil
    import numpy as np
    lv = S.Level(zpath); byp = {}
    for o in lv.objects: byp.setdefault("/".join(o.path + [o.name]), []).append(o)
    sufs = []
    for p, os_ in byp.items():
        if "Items/Gun" not in p or p.endswith("_Slide") or len(os_) != 1 or not M.has_mesh(lv, os_[0]): continue
        sl = byp.get(p + "_Slide")
        if not sl or len(sl) != 1 or not M.has_mesh(lv, sl[0]): continue
        f, s = M.mesh_raw(lv, os_[0]), M.mesh_raw(lv, sl[0])
        fv = np.frombuffer(f["verts"], "<f4").reshape(-1, 3); sv = np.frombuffer(s["verts"], "<f4").reshape(-1, 3)
        have = {tuple(v) for v in fv.round(4)}
        if f["quads"] or s["quads"] or f["uv2"] or s["uv2"]:
            log("  bake slides: %s skipped (quads / lit faces)" % p.split("/")[-1]); continue
        if any(tuple(v) not in have for v in sv.round(4)): sufs.append("/".join(p.split("/")[-3:]))
    sufs = [x for x in sufs if sum(1 for q in byp if q.endswith("/" + x)) == 1]     # path_key(o, 3) must be unique
    if not sufs: return 0
    tmp = os.path.join(tempfile.gettempdir(), "c47_bakeslides_%d.zip" % os.getpid())
    if transplant(zpath, zpath, tmp, sufs, log=lambda m: None, reuse_textures=True, bake_slide="all") is None: return 0
    shutil.move(tmp, zpath)
    return len(sufs)


# ---------------------------------------------------------------- pistol slides at rest (playtest 035)
# A pistol's meshes are ZGEOM_ItemState objects: State = enumbits {IS_DEFAULT, IS_PICKUP, IS_HOLD, IS_HIDE, IS_USE,
# IS_ACTIVATE (0x20), IS_ACTIVATE2, IS_DROP, IS_EMPTY, IS_RELOAD, IS_RELOAD2, IS_ACTION, IS_ACTION2 (0x1000)} (the entry
# "<end ZGEOM_ItemState>"), then bIsMain (HitmanDlc's ItemState property string; FUN_0fdae810 files the object under
# every state bit of its mask, 13 slots). Stock: frame 0x1FFF, <gun>_Slide 0xDF (Hardballer 0x1FDF), the moving
# <gun>_Slide*Activate (ZGEOM_MatPosAnim) 0x20. Probes 2026-12-17 (tools/test-results/pistol_slides/exp_*.py, first
# person, C1_4, all six pistols):
#  - before the first shot neither slide object draws (why the slide was baked into the frames in playtest 031);
#  - from the first shot on the Activate slide draws for good (frame by frame: it moves back and stays on), and
#    <gun>_Slide with a mask that shows it at rest (0x1FDF + bIsMain) ALSO stays on - two slides while firing;
#  - the Activate slide with IS_ACTION2 (0x1000) in its mask draws at rest too (all six; bIsMain not needed).
# So: the Activate slide gets the frame's mask (0x1FFF: every state, also dropped / held by an NPC), <gun>_Slide gets
# mask 0 (filed under no state: never drawn), and the frame keeps no copy of the slide (bake_pistol_slides, off now).
# One slide, drawn from the start, the one that moves (owner playtest 035: "you see two slides").

def item_state_main(o):
    """Index of bIsMain in a ZGEOM_ItemState object's DBL entries (after the state mask), or None."""
    es = o.dbl.entries
    try: names = [n for n, t, v in o.props()]
    except Exception: return None
    if "<end ZGEOM_ItemState>" not in names: return None
    i = names.index("<end ZGEOM_ItemState>") + 1
    return i if i < len(es) and es[i][0] == S.T_INT else None

def item_state_mask(o):
    names = [n for n, t, v in o.props()]
    return o.dbl.entries[names.index("<end ZGEOM_ItemState>")][2] if "<end ZGEOM_ItemState>" in names else None

def _set_item_state_mask(o, mask):
    names = [n for n, t, v in o.props()]
    o.dbl.entries[names.index("<end ZGEOM_ItemState>")][2] = mask

def slide_at_rest_ok(fr, sl, act):
    """One slide drawn from the start: an Activate (MatPosAnim, IS_ACTIVATE) slide whose mask has every state of the
    frame's, and <frame>_Slide filed under no state."""
    fmask, smask = item_state_mask(fr), item_state_mask(sl)
    moving = [a for a in act if (item_state_mask(a) or 0) & 0x20]
    return fmask is not None and smask == 0 and len(moving) >= 1 and all(item_state_mask(a) & fmask == fmask for a in moving)

def pistol_pairs(lv):
    """[(path, frame, slide, [activate objects])] for every Items/Gun* frame mesh with a sibling <frame>_Slide mesh
    (paths unique in the level). The activate objects: siblings named <frame>_Slide*Activate / <frame>_SlideMatPos."""
    byp = {}
    for o in lv.objects: byp.setdefault("/".join(o.path + [o.name]), []).append(o)
    out = []
    for p, os_ in byp.items():
        if "Items/Gun" not in p or p.endswith("_Slide") or len(os_) != 1 or not M.has_mesh(lv, os_[0]): continue
        sl = byp.get(p + "_Slide")
        if not sl or len(sl) != 1 or not M.has_mesh(lv, sl[0]): continue
        act = [v[0] for q, v in byp.items() if len(v) == 1 and q.startswith(p + "_Slide") and q != p + "_Slide"]
        out.append((p, os_[0], sl[0], act))
    return out

def frame_slide_tris(lv, frame, slide, tol=1e-3):
    """Frame triangles (indices into the frame's triangle list) that sit on the slide: all three corners at slide
    vertex positions. Frames with quads / lit faces (stock low-res) -> None (not handled)."""
    import numpy as np
    f, s = M.mesh_raw(lv, frame), M.mesh_raw(lv, slide)
    if f["quads"] or f["uv2"]: return None
    fv = np.frombuffer(f["verts"], "<f4").reshape(-1, 3); sv = np.frombuffer(s["verts"], "<f4").reshape(-1, 3)
    if not len(f["tris"]) or not len(sv): return []
    q = 1.0 / tol
    have = {tuple(v) for v in np.round(sv * q).astype(np.int64)}
    on = np.array([tuple(v) in have for v in np.round(fv * q).astype(np.int64)])
    tr = np.frombuffer(f["tris"], "<u2").reshape(-1, 3) // 2
    return [int(i) for i in np.nonzero(on[tr].all(1))[0]]

def _drop_tris(T, heads, o, drop):
    """Rewrite o's mesh without the triangles in drop (triangle-only, unlit mesh): new triangle / face / UV data appended,
    vertices shared with the old mesh."""
    m = M.mesh_raw(T, o); p = list(m["p"])
    nt = len(m["tris"]) // 6; drop = set(drop)
    faces = [struct.unpack_from("<6H", m["ftx"], i * 12) for i in range(len(m["ftx"]) // 12)]
    assert not m["ftx"] or len(faces) == nt, "faces != triangles"
    tris, ftx, uv1, k = b"", b"", b"", 0
    for i in range(nt):
        f = faces[i] if faces else None
        tex = bool(f and f[0] & 0x30)
        if i not in drop:
            tris += m["tris"][6 * i: 6 * i + 6]
            if f is not None: ftx += m["ftx"][12 * i: 12 * i + 12]
            if tex: uv1 += m["uv1"][32 * k: 32 * k + 32]
        if tex: k += 1
    R = lambda t: T.root.find(t)
    caf, xtf, cvu = (bytearray(R(t).maindata) for t in ("CAFP", "XTFP", "CVUP"))
    toff = len(caf) // 2; caf += tris
    ftxo = 0
    if faces:
        uv1o = len(cvu) // 4; cvu += uv1
        ftxo = len(xtf) + 1; nf = len(ftx) // 12
        xtf += struct.pack("<III", uv1o, uv1o, nf) + ftx
        T.add_ftx_faces(nf)
    R("CAFP").maindata, R("XTFP").maindata, R("CVUP").maindata = bytes(caf), bytes(xtf), bytes(cvu)
    p[8], p[9], p[12] = toff, ftxo, len(tris) // 6
    struct.pack_into("<I", heads, o.hoff + 32, p[8]); struct.pack_into("<I", heads, o.hoff + 36, p[9])
    struct.pack_into("<I", heads, o.hoff + 48, p[12])

def slides_at_rest(zpath, out_zip=None, log=print):
    """Every Items/Gun* pistol (pistol_pairs) whose frame is triangle-only: drop the frame triangles that duplicate its
    slide (frame_slide_tris), give its Activate slide the frame's state mask (drawn from the start) and file
    <frame>_Slide under no state (see the note above). Stock low-res frames (quads / lit faces, their own slide
    modelled in) are left as the game has them. In place unless out_zip. Returns (frames stripped, slides changed)."""
    lv = S.Level(zpath); heads = bytearray(lv.phea.maindata); stripped = shown = 0
    for p, fr, sl, act in pistol_pairs(lv):
        drop = frame_slide_tris(lv, fr, sl)
        if drop is None: continue
        if drop:
            _drop_tris(lv, heads, fr, drop); stripped += 1
            log("  %s: %d slide triangles taken out of the frame" % (p.split("/")[-1], len(drop)))
        fmask, smask = item_state_mask(fr), item_state_mask(sl)
        moving = [a for a in act if (item_state_mask(a) or 0) & 0x20]
        if fmask is None or smask is None or not moving or slide_at_rest_ok(fr, sl, act): continue
        for a in moving: _set_item_state_mask(a, item_state_mask(a) | fmask); lv.dirty.add(a)
        _set_item_state_mask(sl, 0); shown += 1
        i = item_state_main(sl)
        if i is not None: sl.dbl.entries[i][2] = 0
        lv.dirty.add(sl)
    if not (stripped or shown): return 0, 0
    lv.phea.maindata = bytes(heads); lv.dirty.add(lv.objects[0])
    if out_zip: lv.save(out_zip)
    else:
        import tempfile, shutil
        tmp = os.path.join(tempfile.gettempdir(), "c47_slidesrest_%d.zip" % os.getpid())
        lv.save(tmp); shutil.move(tmp, zpath)
    return stripped, shown

def _surface_samples(v, t, n, rng):
    """n points spread over the triangles t of vertices v by area (uniform), with their triangle normals."""
    import numpy as np
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    cr = np.cross(b - a, c - a); ar = np.linalg.norm(cr, axis=1)
    keep = ar > 1e-9
    a, b, c, cr, ar = a[keep], b[keep], c[keep], cr[keep], ar[keep]
    if not len(ar): return np.zeros((0, 3)), np.zeros((0, 3)), 0.0
    k = rng.choice(len(ar), n, p=ar / ar.sum())
    r1, r2 = rng.random(n), rng.random(n); fl = r1 + r2 > 1; r1[fl], r2[fl] = 1 - r1[fl], 1 - r2[fl]
    pts = a[k] + (b[k] - a[k]) * r1[:, None] + (c[k] - a[k]) * r2[:, None]
    return pts, cr[k] / ar[k][:, None], ar.sum() / 2

def slide_cover(lv, frame, slide, eps=0.12, n=4000):
    """Share (0..1) of the slide's surface that the frame mesh doubles: a slide surface point counts when frame surface
    lies within eps of it with a parallel face (|cos| > 0.9). A frame carrying a copy of its slide (baked, or modelled
    with the frame) gives ~1; a frame whose slide is only the separate object gives a small share (the rails the slide
    rides on). Units: the item's (the Beretta's slide is about 2.8 wide). None for quad / lit (stock low-res) frames."""
    import numpy as np
    from scipy.spatial import cKDTree
    f, s = M.mesh_raw(lv, frame), M.mesh_raw(lv, slide)
    if f["quads"] or f["uv2"] or not s["tris"]: return None
    if not f["tris"]: return 0.0
    rng = np.random.default_rng(47)
    fv = np.frombuffer(f["verts"], "<f4").reshape(-1, 3).astype(float); sv = np.frombuffer(s["verts"], "<f4").reshape(-1, 3).astype(float)
    ft = np.frombuffer(f["tris"], "<u2").reshape(-1, 3) // 2; st = np.frombuffer(s["tris"], "<u2").reshape(-1, 3) // 2
    sp, sn, _ = _surface_samples(sv, st, n, rng)
    fp, fn, _ = _surface_samples(fv, ft, 12 * n, rng)
    if not len(sp) or not len(fp): return 0.0
    tree = cKDTree(fp); hits = tree.query_ball_point(sp, eps)
    cov = [any(abs(float(np.dot(sn[i], fn[j]))) > 0.9 for j in h) for i, h in enumerate(hits)]
    return float(np.mean(cov))
