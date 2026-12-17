"""Level edit operations for the level editor (tasks/notes/level-editor.md, milestone 1), on top of c47spk.

    import c47lvl as L
    lv = L.open_level("C1_1.zip")
    o = lv.find("Security scanner")
    L.set_pos(lv, o, (x, y, z))                    # local to the parent (cm)
    L.set_rot(lv, o, L.euler_to_rows(0, 90, 0))    # degrees, c47edit's order (Z, then X, then Y)
    L.duplicate(lv, o)                             # copy next to it, name gets a number suffix
    L.delete(lv, o)                                # refuses while other objects refer to it (RefError lists who)
    src = L.open_level("C3_1.zip")
    L.import_subtree(lv, src, src.find("Security scanner"), parent)   # objects + meshes + textures + sounds
    L.save(lv, "OUT.zip", base="C1_1.zip")         # writes only if validate() (and compare with base) pass

Why not C47 edit's way (rewrite everything): see the note. Here only what an edit touches changes:
- Positions / rotations are appended as NEW SOPP / XTMP entries (the stock levels share them between objects, e.g.
  both C3_1 scanners use matrix 640), and the header points at the new entry.
- Rotation XTMP = 4 signed int32 at 2^30: row 2 x,y and row 1 x,y; bit 0 of words 0 / 2 = the row's z is negative;
  row 0 = row1 x row2 (c47edit gameobj.cpp). Rows are row vectors: world = local * M * parent.
- Delete: inverse of c47spk.insert_object - every later id moves DOWN, refs and the ZDEF globals follow. PHEA is
  rewritten in tree order on save (drops the dead headers).
- Pack.LGT is NOT per-object data: its NLAP chunks are the lightmap textures, keyed by TEXTURE id (C3_1: ids 5..3301
  = IXTP, none shared with Pack.PAL; c47edit texture.cpp reads them as palettes). Object inserts/deletes leave it
  alone. (c47spk.Level.save used to renumber it like object ids - that scrambled the lightmaps of every level with
  an insert; 2026-12-06.)
- Import: like c47spk.clone_subtree but from another level: meshes and their textures AND lightmaps are copied
  (new texture ids in the target's Pack.PAL/.DXT/.LGT, as c47edit's subscene import does), sound refs
  are mapped by name (SNDR), message ids by name (MSGV), refs inside the copied subtree point at the copies, refs to
  outside objects are looked up by path in the target.
- Levels from the clean install keep their textures as PackRepeat.PAL/.DXT (an index into the game folder's
  Repeat.*). When textures are added the pack is expanded to a full Pack.PAL/.DXT and PackRepeat.* is dropped
  (same as c47edit's save and tools/anm_crouch_port.py do).
"""
import copy, math, os, struct, zipfile, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c47spk as S, c47mesh as M

Q = 1 << 30


class RefError(Exception):
    def __init__(self, refs):
        self.refs = refs
        super().__init__("still referenced by: " + ", ".join("%s.%s" % r for r in refs[:12]) +
                         (" (+%d more)" % (len(refs) - 12) if len(refs) > 12 else ""))


class SaveRefused(Exception):
    def __init__(self, errors):
        self.errors = errors
        super().__init__("save refused, %d problem(s):\n  " % len(errors) + "\n  ".join(errors[:30]))


def open_level(zpath, repeat_dir=None):
    """repeat_dir: the folder with the global Repeat.PAL / .DXT for PackRepeat levels (default: the level's game
    folder, two levels up)."""
    lv = S.Level(zpath)
    lv.lvl_repeat_dir = repeat_dir
    lv.lvl_hoffs = set(o.hoff for o in lv.objects)    # every header start ever seen (for sizes when reordering)
    lv.lvl_reorder = False
    lv.lvl_packs = None
    lv.lvl_warnings = []
    lv.lvl_files = {}                                  # zip member -> bytes, added on save if the zip lacks it
    return lv


def _game_dir(zpath):
    return os.path.dirname(os.path.dirname(os.path.abspath(zpath)))


# ------------------------------------------------------------------ tree helpers
def _count(ch):
    return 1 + sum(_count(sc) for sc in ch.subchunks)


def subtree(lv, o):
    """o and all its descendants, depth-first (= a contiguous run of lv.objects)."""
    i = o.id - 1
    assert lv.objects[i] is o
    return lv.objects[i:i + _count(o.chunk)]


def parent_chunk(lv, o):
    for c in [lv.root.find("TORP"), lv.root.find("PLCP")] + [x.chunk for x in lv.objects]:
        if c is not None and any(sc is o.chunk for sc in c.subchunks):
            return c
    raise ValueError("no parent for %s" % o.name)


def parent_of(lv, o):
    """Parent Obj, or None for a top-level object."""
    pc = parent_chunk(lv, o)
    for x in lv.objects:
        if x.chunk is pc: return x
    return None


def path_of(o):
    return "/".join(o.path + [o.name])


def find_path(lv, path, k=1):
    """k-th object (1-based) whose full path is `path`."""
    hits = [o for o in lv.objects if path_of(o) == path]
    return hits[k - 1] if len(hits) >= k else None


def _set_hword(lv, o, idx, val):
    b = bytearray(lv.phea.maindata)
    struct.pack_into("<I", b, o.hoff + 4 * idx, val & 0xFFFFFFFF)
    lv.phea.maindata = bytes(b)


def _walk(dbl, fn_ref, fn_snd=None, fn_msg=None):
    """Apply fn_ref to every object ref (T_REF, T_REFTAB items; nested script DBLs too). fn_ref may return None
    in a ref table to drop the item. Returns True if anything changed."""
    ch = False
    for e in dbl.entries:
        t = e[0]
        if t == S.T_REF:
            v = fn_ref(e[2]) if e[2] else 0
            v = 0 if v is None else v
            if v != e[2]: e[2] = v; ch = True
        elif t == S.T_REFTAB:
            v = [fn_ref(x) if x else 0 for x in e[2]]
            v = [x for x in v if x is not None]
            if v != e[2]: e[2] = v; ch = True
        elif t == S.T_SCRIPT:
            ch = _walk(e[2], fn_ref, fn_snd, fn_msg) or ch
        elif t == S.T_SND and fn_snd and e[2]:
            v = fn_snd(e[2])
            if v != e[2]: e[2] = v; ch = True
        elif t == S.T_MSG and fn_msg and e[2]:
            v = fn_msg(e[2])
            if v != e[2]: e[2] = v; ch = True
    return ch


def _refs_in(dbl):
    out = []
    _walk(dbl, lambda v: (out.append(v), v)[1])
    return out


def _zdef(lv):
    z = lv.root.find("FEDZ")
    if z is None or len(z.multidata or []) < 2: return None, None
    return z, S.DBL.parse(bytes(z.multidata[1]), 0)


# ------------------------------------------------------------------ position / rotation
def get_pos(lv, o):
    return struct.unpack_from("<3f", lv.root.find("SOPP").maindata, lv.header(o.hoff)[4])


def set_pos(lv, o, xyz):
    c = lv.root.find("SOPP"); off = len(c.maindata)
    c.maindata = c.maindata + struct.pack("<3f", *map(float, xyz))
    _set_hword(lv, o, 4, off)


def get_rot(lv, o):
    """3 row vectors (row 0 = the object's x axis in the parent frame, ...)."""
    w = struct.unpack_from("<4i", lv.root.find("XTMP").maindata, lv.header(o.hoff)[3] * 16)
    mc = [x / Q for x in w]
    r2 = [mc[0], mc[1], math.sqrt(max(0.0, 1 - mc[0] ** 2 - mc[1] ** 2))]
    r1 = [mc[2], mc[3], math.sqrt(max(0.0, 1 - mc[2] ** 2 - mc[3] ** 2))]
    if w[0] & 1: r2[2] = -r2[2]
    if w[2] & 1: r1[2] = -r1[2]
    r0 = _cross(r1, r2)
    return [r0, r1, r2]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _q(v):
    return max(-0x7FFFFFFF, min(0x7FFFFFFF, int(round(v * Q))))


def rot_words(rows):
    r1, r2 = rows[1], rows[2]
    w0 = (_q(r2[0]) & ~1) | (1 if r2[2] < 0 else 0)
    w2 = (_q(r1[0]) & ~1) | (1 if r1[2] < 0 else 0)
    return struct.pack("<4i", w0, _q(r2[1]), w2, _q(r1[1]))


def set_rot(lv, o, rows):
    c = lv.root.find("XTMP"); idx = len(c.maindata) // 16
    c.maindata = c.maindata + rot_words(rows)
    _set_hword(lv, o, 3, idx)


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def euler_to_rows(x, y, z):
    """Degrees; c47edit's order: M = Rz * Rx * Ry (row vectors)."""
    x, y, z = (math.radians(v) for v in (x, y, z))
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    rx = [[1, 0, 0], [0, cx, sx], [0, -sx, cx]]
    ry = [[cy, 0, -sy], [0, 1, 0], [sy, 0, cy]]
    rz = [[cz, sz, 0], [-sz, cz, 0], [0, 0, 1]]
    return _mul(_mul(rz, rx), ry)


def rows_to_euler(m):
    x = math.asin(max(-1.0, min(1.0, -m[2][1])))
    if abs(math.cos(x)) > 1e-6:
        y = math.atan2(m[2][0], m[2][2]); z = math.atan2(m[0][1], m[1][1])
    else:                                            # gimbal lock: put it all in y
        y = math.atan2(-m[0][2], m[0][0]); z = 0.0
    return tuple(math.degrees(v) for v in (x, y, z))


# ------------------------------------------------------------------ refs and script variables
def set_ref(lv, o, member, target_id):
    """An object-ref member of o -> object id (0 = none), or a ref table (T_REFTAB, e.g. a ZConditionList's
    GeomList) -> a list of ids."""
    e = o.dbl.entries[o.index_of(member)]
    if isinstance(target_id, (list, tuple)):
        if e[0] != S.T_REFTAB: raise ValueError("%s.%s is not a ref table" % (o.name, member))
        e[2] = [int(x) for x in target_id]
    else:
        if e[0] != S.T_REF: raise ValueError("%s.%s is not an object ref" % (o.name, member))
        e[2] = int(target_id)
    lv.dirty.add(o)


def script_vars(o):
    """(script DBL, [variable names]) of o's level script: the SCRIPT member whose first entry is the .sdl path and
    whose second is the declaration string ("int MaxHitpoints=20;ZGEOMREF LevelControl;..."); values follow in
    that order from entry 2."""
    for e in o.dbl.entries:
        if e[0] != S.T_SCRIPT: continue
        d = e[2]
        if len(d.entries) >= 2 and d.entries[0][0] == S.T_STRING and str(d.entries[0][2]).lower().endswith(".sdl"):
            names = []
            for part in str(d.entries[1][2]).split(";"):
                part = part.split("=")[0].split()
                if part: names.append(part[-1])
            return d, names
    raise ValueError("%s has no level script" % o.name)


def set_script_var(lv, o, name, value, ref=False):
    d, names = script_vars(o)
    if name not in names: raise ValueError("%s's script has no variable %s (has %s)" % (o.name, name, ", ".join(names)))
    e = d.entries[2 + names.index(name)]
    if ref and e[0] != S.T_REF: raise ValueError("%s is not an object ref" % name)
    if e[0] in (S.T_FLOAT, S.T_DOUBLE): value = float(value)
    elif e[0] in (S.T_INT, S.T_REF): value = int(value)
    e[2] = value; lv.dirty.add(o)


# ------------------------------------------------------------------ duplicate / delete
def _unique_name(lv, parent_obj, name):
    """c47edit's rule: bump the number at the end of the name (or add one) until no sibling has it."""
    sib = {x.name for x in lv.objects if parent_obj is not None and x.path == parent_obj.path + [parent_obj.name]}
    head = name.rstrip("0123456789"); digits = name[len(head):]
    n = int(digits) if digits else 0
    while True:
        n += 1
        cand = head + str(n).zfill(len(digits))
        if cand not in sib: return cand


def duplicate(lv, o, name=None):
    p = parent_of(lv, o)
    if p is None: raise ValueError("can't duplicate a top-level object")
    src = [(x, copy.deepcopy(x.dbl)) for x in subtree(lv, o)]      # DBLs before the insert renumbers them
    top = lv.clone_subtree(o, name or _unique_name(lv, p, o.name), p)
    srcnow = [x for x, _ in src]
    copies = subtree(lv, top)
    # the source refs were renumbered by the insert too: map each source object (current id) -> its copy
    pairs = list(zip(srcnow, copies))
    _point_inside(lv, pairs)
    return top


def referrers(lv, ids):
    """[(holder name, member name)] of every ref into `ids` from objects outside them (and the ZDEF globals)."""
    out = []
    for x in lv.objects:
        if x.id in ids: continue
        hit = []
        def chk(v, x=x):
            if v in ids: hit.append(v)
            return v
        for i, (t, fl, v) in enumerate(x.dbl.entries):
            hit.clear()
            if t in (S.T_REF, S.T_REFTAB, S.T_SCRIPT):
                d = S.DBL(); d.entries = [[t, fl, v]]
                _walk(d, chk)
                if hit:
                    names = x._names()
                    out.append((x.name, names[i] if i < len(names) else "#%d" % i))
    z, zd = _zdef(lv)
    if zd is not None and any(v in ids for v in _refs_in(zd)):
        out.append(("<scene globals ZDEF>", "ref"))
    return out


def delete(lv, o, null_refs=False):
    """Remove o and its subtree. Refuses (RefError) while objects outside it refer into it, unless null_refs
    (then those refs become 0 / are dropped from ref tables)."""
    if lv.objects[o.id - 1] is not o: raise ValueError("stale object")
    sub = subtree(lv, o); sids = {x.id for x in sub}
    refs = referrers(lv, sids)
    if refs and not null_refs: raise RefError(refs)
    pc = parent_chunk(lv, o)
    pc.subchunks = [sc for sc in pc.subchunks if sc is not o.chunk]
    if pc is not lv.root.find("TORP") and pc is not lv.root.find("PLCP"):
        pc.has_sub = bool(pc.subchunks)
    tree = lv.root.find("PLCP") if o.path[:1] == ["<clip>"] else lv.root.find("TORP")
    tree.maindata = struct.pack("<I", struct.unpack_from("<I", tree.maindata, 0)[0] - len(sub)) + tree.maindata[4:]
    keep = [x for x in lv.objects if x.id not in sids]
    newid = {x.id: i for i, x in enumerate(keep, 1)}
    fn = lambda v: newid.get(v, None if v in sids else v)
    for x in keep:
        if _walk(x.dbl, fn): lv.dirty.add(x)
    z, zd = _zdef(lv)
    if zd is not None and _walk(zd, fn): z.multidata[1] = zd.serialize()
    for x in keep: x.id = newid[x.id]
    lv.objects = keep; lv.byid = {x.id: x for x in keep}
    lv.dirty.difference_update(sub); lv.dirty.add(keep[0])
    lv.lvl_reorder = True
    return len(sub)


# ------------------------------------------------------------------ packs (textures) and sounds
def _member(z, name):
    n = [x for x in z.namelist() if x.lower() == name.lower()]
    return n[0] if n else None


def packs(lv):
    """{'PAL': Chunk, 'DXT': Chunk, 'LGT': Chunk} full texture packs (PAL/DXT expanded from PackRepeat.* if
    needed; LGT = Pack.LGT, the lightmaps and a few other textures, keyed by texture id like the others)."""
    if lv.lvl_packs is None:
        import anm_expand as E
        z = zipfile.ZipFile(lv.zpath); out = {}
        for ext in ("PAL", "DXT"):
            full = _member(z, "Pack." + ext)
            if full: out[ext] = S.read_chunk(z.read(full))
            else:
                rep = _member(z, "PackRepeat." + ext)
                if not rep: raise ValueError("%s has neither Pack.%s nor PackRepeat.%s" % (lv.zpath, ext, ext))
                with open(os.path.join(getattr(lv, "lvl_repeat_dir", None) or _game_dir(lv.zpath), "Repeat." + ext), "rb") as f:
                    out[ext] = E.expand_chunk(z.read(rep), f.read())
        lg = _member(z, "Pack.LGT")
        if lg: out["LGT"] = S.read_chunk(z.read(lg))
        z.close()
        lv.lvl_packs = out; lv.lvl_packs_dirty = False
    return lv.lvl_packs


def _texmap(pack):
    return {struct.unpack_from("<I", c.maindata, 0)[0]: c for c in pack.subchunks if len(c.maindata) >= 4}


def sounds(lv):
    """{id: name} from SNDR."""
    r = lv.root.find("RDNS")
    if r is None: return {}
    md = r.multidata
    return {struct.unpack("<I", md[i][:4])[0]: md[i + 1].split(b"\0")[0].decode("latin-1") for i in range(0, len(md) - 1, 2)}


def messages(lv):
    """{id: name} from MSGV (per-scene message definitions)."""
    m = lv.root.find("VGSM")
    if m is None: return {}
    return {c.tag: c.multidata[0].split(b"\0")[0].decode("latin-1") for c in m.subchunks if c.multidata}


# ------------------------------------------------------------------ import from another level
def _copy_pexc(src, dst, off):
    if not off: return 0
    sp = src.root.find("CXEP").maindata
    c = S.read_chunk(sp, off - 1)
    raw = bytes(S.write_chunk(c, bytearray()))
    d = dst.root.find("CXEP"); new = len(d.maindata) + 1
    d.maindata = d.maindata + raw
    return new


def import_subtree(dst, src, so, parent, index=None, name=None, pos=None, missing="error", resolve=None):
    """Copy src object `so` and its subtree into dst under `parent` (an Obj of dst). Returns the new top Obj.
    missing='error' | 'null': what to do with a ref to an object outside the subtree that dst doesn't have
    (by full path), a sound name dst doesn't have, or a message name dst doesn't define.
    resolve(src_obj) -> dst id or 0: asked when a ref's full path does not match exactly one dst object (e.g. the
    same object under another path prefix: rr_armory_groups.py matches by path tail and class)."""
    sub = subtree(src, so); internal = {x.id for x in sub}
    warn = dst.lvl_warnings
    ssnd, dsnd = sounds(src), sounds(dst); dsnd_by = {v: k for k, v in dsnd.items()}
    smsg, dmsg = messages(src), messages(dst); dmsg_by = {v: k for k, v in dmsg.items()}

    def problem(text):
        if missing == "error": raise ValueError(text)
        warn.append(text)

    def ext_ref(v):
        if v in internal: return 0                   # filled in after all inserts
        t = src.byid.get(v)
        if t is None: problem("ref %d out of range in %s" % (v, src.zpath)); return 0
        hit = [o for o in dst.objects if path_of(o) == path_of(t)]
        if len(hit) == 1: return hit[0].id
        if resolve is not None:
            r = resolve(t)
            if r: return r
        problem("ref to %s: %d matches in the target" % (path_of(t), len(hit))); return 0

    def snd(v):
        n = ssnd.get(v)
        if n is not None and n in dsnd_by: return dsnd_by[n]
        problem("sound %r (id %d) not in the target level" % (n, v)); return 0

    def msg(v):
        if v not in smsg: return v                   # engine-wide message id
        n = smsg[v]
        if n in dmsg_by: return dmsg_by[n]
        problem("message %r not defined in the target level" % n); return v

    same_lgt = False
    try:
        za, zb = zipfile.ZipFile(src.zpath), zipfile.ZipFile(dst.zpath)
        same_lgt = za.read("Pack.LGT") == zb.read("Pack.LGT")
        za.close(); zb.close()
    except KeyError:
        pass
    texmap = {}
    meshes = {}
    src_lgt_ids = lambda: set(_texmap(packs(src)["LGT"])) if "LGT" in packs(src) else set()

    def map_tex(tid):
        """Copy texture tid (Pack.PAL + .DXT, or Pack.LGT for lightmaps and the few textures kept there) from src
        to dst under a new id (above every id in dst's packs and IXTP)."""
        if tid & 0x8000: return tid
        if tid not in texmap:
            sp, dp = packs(src), packs(dst)
            sm = {k: _texmap(sp[k]) for k in sp}
            kinds = ["PAL", "DXT"] if tid in sm["PAL"] else ["LGT"] if tid in sm.get("LGT", {}) else None
            if kinds is None: raise ValueError("texture %d not in %s's packs" % (tid, src.zpath))
            if "LGT" in kinds and "LGT" not in dp: raise ValueError("%s has no Pack.LGT" % dst.zpath)
            ids = set()
            for k in dp: ids |= set(_texmap(dp[k]))
            ixtp = dst.root.find("IXTP"); last = struct.unpack_from("<I", ixtp.maindata, 0)[0]
            new = max(ids | {last}) + 1
            for k in kinds:
                c0 = sm[k][tid]
                c = S.Chunk(); c.tag = c0.tag; c.has_sub = c0.has_sub; c.has_multi = c0.has_multi
                c.subchunks = copy.deepcopy(c0.subchunks); c.multidata = list(c0.multidata)
                c.maindata = struct.pack("<I", new) + c0.maindata[4:]
                head = [x for x in dp[k].subchunks if len(x.maindata) < 4]   # (none seen; ABGR = 32-bit textures, sorted too)
                body = [x for x in dp[k].subchunks if x not in head] + [c]
                body.sort(key=lambda c: struct.unpack_from("<I", c.maindata, 0)[0])
                dp[k].subchunks = head + body
            ixtp.maindata = struct.pack("<I", max(last, new)) + ixtp.maindata[4:]
            dst.lvl_packs_dirty = True
            texmap[tid] = new
        return texmap[tid]

    def copy_mesh(o, h):
        p = src.header(o.hoff)
        key = tuple(p[6:13]) + (p[14],)
        if key not in meshes:
            m = M.mesh_raw(src, o)
            R = lambda t: dst.root.find(t)
            faces = [list(struct.unpack_from("<6H", m["ftx"], i * 12)) for i in range(len(m["ftx"]) // 12)]
            uv2 = m["uv2"]
            assert len(uv2) == 32 * M.uv2_slots(faces), path_of(o)
            for f in faces:                          # textures and real lightmaps travel with the mesh
                if f[0] & 0x30: f[2] = f[2] if same_lgt and f[2] in src_lgt_ids() else map_tex(f[2])
                if f[0] & 0xC0 and f[3] not in (0, 0xFFFF) and not same_lgt: f[3] = map_tex(f[3])
                # flag 0x1000: f[4] is a SECOND texture id (the Oyabun knife blade's shine map: C1_1 tex 1029 + 1030).
                # Left unmapped it pointed past the target's texture table: the engine read a garbage handle while
                # building the laptop scene -> System.dll+0x12baa crash (playtest 032 C4_1 laptop, 030 C2_1 F11)
                if f[0] & 0x1000: f[4] = f[4] if same_lgt and f[4] in src_lgt_ids() else map_tex(f[4])
            rev, caf, xtf, cvu = (bytearray(R(t).maindata) for t in ("REVP", "CAFP", "XTFP", "CVUP"))
            voff = len(rev) // 4; rev += m["verts"]
            qoff = len(caf) // 2; caf += m["quads"]
            toff = len(caf) // 2; caf += m["tris"]
            ftxo = 0
            if faces:
                uv1o = len(cvu) // 4; cvu += m["uv1"]; uv2o = len(cvu) // 4; cvu += uv2
                ftxo = len(xtf) + 1
                xtf += struct.pack("<III", uv1o, uv2o, len(faces)) + b"".join(struct.pack("<6H", *f) for f in faces)
                dst.add_ftx_faces(len(faces))
            R("REVP").maindata, R("CAFP").maindata, R("XTFP").maindata, R("CVUP").maindata = bytes(rev), bytes(caf), bytes(xtf), bytes(cvu)
            if p[9] & 0x80000000:                    # texture animation (TADP): {ftx offset, type 3|4, anim offsets}
                ftxo = copy_texanim(p[9] & 0x7FFFFFFF, ftxo) | 0x80000000
            meshes[key] = (voff, qoff, toff, ftxo)
        h[6], h[7], h[8], h[9] = meshes[key]

    def copy_texanim(off, ftxo):
        """Each anim = u32 n, n x (u32 frame time, u32 texture id), name\0 (c47edit gameobj.cpp). Texture ids are
        mapped like the faces' textures."""
        sd = src.root.find("TADP").maindata
        dc = dst.root.find("TADP"); dd = bytearray(dc.maindata)
        a = struct.unpack_from("<4I", sd, off)
        if a[1] not in (3, 4): raise ValueError("unknown texture animation type %d" % a[1])
        ext = [ftxo, a[1]]
        for i in range(2 if a[1] == 4 else 1):
            q = a[2 + i]; n = struct.unpack_from("<I", sd, q)[0]
            fr = list(struct.unpack_from("<%dI" % (2 * n), sd, q + 4))
            for j in range(1, 2 * n, 2):
                fr[j] = fr[j] if fr[j] & 0x8000 else map_tex(fr[j])
            e = sd.index(b"\0", q + 4 + 8 * n)
            ext.append(len(dd))
            dd += struct.pack("<I%dI" % (2 * n), n, *fr) + sd[q + 4 + 8 * n:e + 1]
        new = len(dd); dd += struct.pack("<%dI" % len(ext), *ext)
        dc.maindata = bytes(dd)
        return new

    pairs = []

    def one(o, dparent, idx, nm, top):
        h = list(src.header(o.hoff))
        flags = h[5] >> 16
        if flags & 0x0400: raise ValueError("%s: line objects not supported yet" % path_of(o))
        h[1] = _copy_pexc(src, dst, h[1])
        if flags & 0x20: copy_mesh(o, h)
        p = pos if (top and pos is not None) else get_pos(src, o)
        mtx = src.root.find("XTMP").maindata[h[3] * 16:h[3] * 16 + 16]
        d = copy.deepcopy(o.dbl)
        _walk(d, ext_ref, snd, msg)
        new = dst.insert_object(dparent, nm, h, d, p, mtx, keep_exc=True, index=idx)
        pairs.append((o, new))
        for sc in o.chunk.subchunks:
            k = next(x for x in sub if x.chunk is sc)
            one(k, new, None, k.name, False)
        return new

    top = one(so, parent, index, name or so.name, True)
    _point_inside(dst, pairs)
    return top


def _fill(ds, dd, f):
    """Walk two DBLs of the same shape; where the source holds a ref that f maps (not None), set it in dd."""
    ch = False
    for es, ed in zip(ds.entries, dd.entries):
        if es[0] == S.T_REF and es[2] and f(es[2]) is not None:
            ed[2] = f(es[2]); ch = True
        elif es[0] == S.T_REFTAB:
            v = [f(s) if (s and f(s) is not None) else d for s, d in zip(es[2], ed[2])]
            if v != ed[2]: ed[2] = v; ch = True
        elif es[0] == S.T_SCRIPT:
            ch = _fill(es[2], ed[2], f) or ch
    return ch


def _point_inside(lv, pairs):
    """pairs = [(source Obj, copy Obj)]: refs between objects of the copied subtree point at the copies
    (c47edit 0.1's Duplicate does the same)."""
    newof = {o.id: n for o, n in pairs}
    f = lambda s: newof[s].id if s in newof else None
    for o, n in pairs:
        if _fill(o.dbl, n.dbl, f): lv.dirty.add(n)


# ------------------------------------------------------------------ save
def _reorder_headers(lv):
    """PHEA in depth-first order, dead headers dropped. Header sizes vary (meshes 15 words, others fewer):
    each header is the byte range up to the next header start ever seen in this level."""
    heads = lv.phea.maindata
    offs = sorted(lv.lvl_hoffs | set(o.hoff for o in lv.objects))
    size = {a: b - a for a, b in zip(offs, offs[1:] + [len(heads)])}
    out = bytearray(); moved = {}
    for o in lv.objects:
        if o.hoff not in moved:
            moved[o.hoff] = len(out); out += heads[o.hoff:o.hoff + size[o.hoff]]
    for o in lv.objects:
        o.chunk.tag = (o.chunk.tag & ~0xFFFFFF) | moved[o.hoff]; o.hoff = moved[o.hoff]
    lv.phea.maindata = bytes(out)
    lv.lvl_hoffs = set(moved.values())
    lv.dirty.add(lv.objects[0])


def build_zip(lv, out_zip):
    """Write lv to out_zip (no checks)."""
    for o in lv.objects:                             # every new header start counts for later reorders
        lv.lvl_hoffs.add(o.hoff)
    if lv.lvl_reorder:
        _reorder_headers(lv); lv.lvl_reorder = False
    spk = lv.build_spk()
    newpacks = {}
    if lv.lvl_packs is not None and getattr(lv, "lvl_packs_dirty", False):
        newpacks = {"pack." + k.lower(): bytes(S.write_chunk(v, bytearray())) for k, v in lv.lvl_packs.items()}
    zin = zipfile.ZipFile(lv.zpath)
    with zipfile.ZipFile(out_zip, "w") as zout:
        written = set()
        for info in zin.infolist():
            low = info.filename.lower()
            if newpacks and low in ("packrepeat.pal", "packrepeat.dxt"):
                continue
            zi = zipfile.ZipInfo(info.filename, info.date_time); zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            if info.filename == lv.spkname: data = spk
            elif low in newpacks: data = newpacks[low]; written.add(low)
            else: data = zin.read(info.filename)
            zout.writestr(zi, data)
        for low, data in newpacks.items():
            if low not in written:
                zi = zipfile.ZipInfo("Pack." + low.split(".")[1].upper(), (2000, 11, 13, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zout.writestr(zi, data)
        have = {i.filename.lower() for i in zin.infolist()}
        for name, data in getattr(lv, "lvl_files", {}).items():
            if name.lower() not in have:
                zi = zipfile.ZipInfo(name, (2000, 11, 13, 0, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED
                zout.writestr(zi, data)
    zin.close()


def save(lv, out_zip, base=None, game_dir=None):
    """Write lv to out_zip only if validate() passes (and, with base = the unedited level zip, compare() too).
    Raises SaveRefused with the list of problems; out_zip is left untouched then."""
    assert os.path.abspath(out_zip) != os.path.abspath(lv.zpath)
    tmp = out_zip + ".tmp"
    build_zip(lv, tmp)
    try:
        import c47lvl_check as C
        gd = game_dir or getattr(lv, "lvl_repeat_dir", None) or _game_dir(lv.zpath)
        errs = C.validate(tmp, game_dir=gd)
        if base:                                     # stock quirks (e.g. the cartridge texture every level lacks) don't count
            known = set(C.validate(base, game_dir=game_dir or getattr(lv, "lvl_repeat_dir", None) or _game_dir(base)))
            errs = [e for e in errs if e not in known]
            if not errs: errs = C.compare(base, tmp)
    except Exception:
        os.remove(tmp); raise
    if errs:
        os.remove(tmp); raise SaveRefused(errs)
    os.replace(tmp, out_zip)
    return out_zip
