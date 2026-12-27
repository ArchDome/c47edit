"""Remastered and Restored: the shop's hi-res M60 as the game's M60 (owner, playtest 041: "from the shop menus, there is
a high-resolution M60 ... it's stored as a bunch of different pieces, and so you'll have to arrange these pieces to
actually make the full model. Probably save it as one object." QUEUE Q35; feature `m60_hires`).

Where the pieces are (found 2026-12-22, every *_Laptop.zip has the same copy; C1_1_Laptop.zip is used):
  <clip>/AllLevels/LapTopMain.zip/AllLevels/Items_hires.zip/Weapons/M60_Hires      ZGROUP (identity)
    Group                                                                         ZGROUP (identity)
      Bipod            ZGROUP at (-36.64, -5.41, 0), 8 meshes (two legs, feet, hinges)
      M60_Main_group   ZGROUP at (-37.65, 5.66, 2.15), turned 8.5 deg about z (the shop tilts the gun on its
                       bipod), 27 meshes (Body, Barrel02, GasBarrel, Handle, Top Lid01, sights, ForwardGrip, ...)
  35 ZSTDOBJ meshes, quads + triangles, unlit (face flags 0x20 / 0x220 / 0x227, no lightmap slots),
  textures 80..90 of the laptop's PackRepeat.PAL/.DXT.
The game's M60 is ONE mesh: Items/RifleM60/M60 (57 vertices, texture 1025), placed in the item group RifleM60 by a
fixed matrix (its local -z = the group's +x). Hold pose, muzzle / cartridge boxes and stats are the item group's and
its other children's; only this mesh changes.

How the pieces are put together (the shop scene is the source of truth): every piece's vertices go through its own
matrix and position and those of each parent group up to M60_Hires (rows = axes, world = local * M + pos, c47lvl),
then into M60_Main_group's frame (the inverse of that group's placement), so the 8.5 deg display tilt goes and the
bipod stays attached exactly where the shop shows it (deployed, as in the shop). In that frame the barrel runs along
+x (muzzle at -x), up is +y - the same axes as the game's M60 in its item group, and the same size (110.2 vs 110.0
long). The fit is therefore a shift and a 0.998 scale: the hi-res muzzle (the centre of Barrel02's end ring) goes
onto the stock muzzle (the centre of the stock mesh's front end, which is where PosBox_MuzzleExit / Flash sit:
y -0.1, z 0), and the length matches the stock length. Then into the M60 object's own frame (inverse of its matrix
and position), so the object, the item group and everything the engine reads from them stay as they are.

The 35 meshes become one (triangles of all pieces, then quads of all pieces - the engine's face order, see
mind palace c47_to_glb.py build_mesh; face records and UVs follow the same order) and go onto Items/RifleM60/M60
with c47_transplant (its textures copied into the level's Pack.PAL/.DXT with new ids). The laptop keeps its textures
as PackRepeat.* (an index into the game folder's Repeat.*): a temporary copy with full packs is the donor.

python rr_m60_model.py LEVEL.zip OUT.zip [GAME_DIR]     (GAME_DIR: clean install with the laptops + Repeat.*;
                                                          default "Hitman Codename 47 GOG FRESH")
"""
import os, shutil, struct, sys, tempfile, zipfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c47spk as S, c47mesh as M, c47lvl as L

FRESH = os.path.join(os.path.dirname(HERE), "Hitman Codename 47 GOG FRESH")
LAPTOP = ("C1_HongKong", "C1_1_Laptop.zip")
HIRES, MAIN, BARREL = "M60_Hires", "M60_Main_group", "Barrel02"
TARGET = "Items/RifleM60/M60"
DONOR_PART = MAIN + "/Body"        # the donor object whose mesh slot carries the merged mesh into c47_transplant
N_PARTS = 35


# ------------------------------------------------------------------ the shop model
def _xf(lv, o, stop):
    """(R, p) with v_in_stop = v_local @ R + p: o's placement composed through its parents up to the group `stop`."""
    R, p = np.eye(3), np.zeros(3)
    while o is not None and o.name != stop:
        r, q = np.array(L.get_rot(lv, o)), np.array(L.get_pos(lv, o))
        R, p = R @ r, p @ r + q
        o = L.parent_of(lv, o)
    if o is None: raise ValueError("not under the group " + stop)
    return R, p

def _verts(m):
    return np.frombuffer(m["verts"], "<f4").reshape(-1, 3).astype(np.float64)

def shop_parts(lv):
    """[(name, mesh_raw, verts in M60_Main_group's frame)] for every mesh under Weapons/M60_Hires, in level order."""
    root = [o for o in lv.objects if o.name == HIRES and o.classname == "ZGROUP" and o.path[-1:] == ["Weapons"]]
    if len(root) != 1: return []
    main = [o for o in lv.objects if o.name == MAIN and o.path[-2:] == [HIRES, "Group"]]
    if len(main) != 1: return []
    Rm, pm = _xf(lv, main[0], HIRES)
    pre = root[0].path + [HIRES]
    out = []
    for o in lv.objects:
        if o.path[:len(pre)] != pre or not M.has_mesh(lv, o): continue
        m = M.mesh_raw(lv, o)
        R, p = _xf(lv, o, HIRES)
        out.append((o.name, m, ((_verts(m) @ R + p) - pm) @ Rm.T))     # Rm is a rotation: its inverse = transpose
    return out

def _faces(m):
    return [struct.unpack_from("<6H", m["ftx"], 12 * i) for i in range(len(m["ftx"]) // 12)]

def merge(parts):
    """One mesh from the pieces (verts as float32 in the pieces' common frame): the engine's face order is all
    triangles, then all quads (face records + UVs in that order); indices are stored as 2 * vertex index."""
    tris, quads, ftx_t, ftx_q, uv_t, uv_q, verts = [], [], [], [], [], [], []
    base = 0
    for name, m, v in parts:
        p = m["p"]
        if m["uv2"] or (p[9] & 0x80000000): raise ValueError("%s: lit or texture-animated faces" % name)
        nt, nq = p[12], p[11]
        fs = _faces(m)
        if len(fs) != nt + nq: raise ValueError("%s: %d face records for %d tris + %d quads" % (name, len(fs), nt, nq))
        if any(f[3] for f in fs): raise ValueError("%s: lightmap slots" % name)
        t = struct.unpack("<%dH" % (3 * nt), m["tris"]); q = struct.unpack("<%dH" % (4 * nq), m["quads"])
        tris += [i + 2 * base for i in t]; quads += [i + 2 * base for i in q]
        k = 0                                          # uv1: 32 bytes per textured face, in face order
        for j, f in enumerate(fs):
            uv = b""
            if f[0] & 0x30: uv = m["uv1"][32 * k: 32 * k + 32]; k += 1
            (ftx_t if j < nt else ftx_q).append(struct.pack("<6H", *f))
            (uv_t if j < nt else uv_q).append(uv)
        assert 32 * k == len(m["uv1"]), name
        verts.append(v); base += len(v)
    if 2 * base > 0xFFFF: raise ValueError("too many vertices for 16-bit indices: %d" % base)
    p0 = list(parts[[n for n, _, _ in parts].index("Body")][1]["p"])
    p0[10], p0[11], p0[12] = base, len(quads) // 4, len(tris) // 3
    return {"p": tuple(p0), "verts": np.vstack(verts).astype("<f4").tobytes(),
            "tris": struct.pack("<%dH" % len(tris), *tris), "quads": struct.pack("<%dH" % len(quads), *quads),
            "ftx": b"".join(ftx_t + ftx_q), "uv1": b"".join(uv_t + uv_q), "uv2": b""}

def barrel_tip(parts):
    """Centre of the barrel's front end (Barrel02's vertices within 1 unit of its frontmost x), in the parts' frame."""
    v = [v for n, _, v in parts if n == BARREL][0]
    e = v[v[:, 0] < v[:, 0].min() + 1.0]
    return (e.min(0) + e.max(0)) / 2

def stock_tip(v):
    e = v[v[:, 0] < v[:, 0].min() + 1.0]
    return (e.min(0) + e.max(0)) / 2

def fit(shop_v, shop_tip, stock_v, stock_tip_):
    """(s, fn) mapping the shop frame into the item group's: muzzle onto muzzle, length onto length."""
    s = float(np.ptp(stock_v[:, 0]) / np.ptp(shop_v[:, 0]))
    return s, (lambda v: (v - shop_tip) * s + stock_tip_)

def placement(lv, o):
    """(R, p) of an item child in its item group (one level: the M60 sits directly under RifleM60)."""
    return np.array(L.get_rot(lv, o)), np.array(L.get_pos(lv, o))


# ------------------------------------------------------------------ level files
def _full_packs(zpath, out, repeat_dir):
    """A copy of zpath with Pack.PAL/.DXT (expanded from PackRepeat.* + Repeat.* when needed); returns out."""
    lv = L.open_level(zpath, repeat_dir)
    pk = L.packs(lv)
    z = zipfile.ZipFile(zpath)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info in z.infolist():
            if info.filename.lower() in ("packrepeat.pal", "packrepeat.dxt", "pack.pal", "pack.dxt"): continue
            zo.writestr(info, z.read(info.filename))
        for ext in ("PAL", "DXT"): zo.writestr("Pack." + ext, bytes(S.write_chunk(pk[ext], bytearray())))
    z.close()
    return out

def _has_member(zpath, name):
    with zipfile.ZipFile(zpath) as z: return any(n.lower() == name.lower() for n in z.namelist())

def _find(lv, suffix):
    from c47_transplant import find_by_suffix
    try: return find_by_suffix(lv, suffix)
    except SystemExit: return None

def laptop_zip(game_dir=None):
    return os.path.join(game_dir or FRESH, *LAPTOP)

def model_in_group(laptop=None):
    """(shop parts, merged mesh with verts in the M60 item group's frame, scale) - fitted to the stock M60 of the
    clean C1_1 (every level's Items.zip M60 is the same 57-vertex mesh)."""
    laptop = laptop or laptop_zip()
    parts = shop_parts(S.Level(laptop))
    if len(parts) != N_PARTS: raise ValueError("%s: %d M60_Hires meshes, expected %d" % (laptop, len(parts), N_PARTS))
    stock_lv = S.Level(os.path.join(os.path.dirname(os.path.dirname(laptop)), "C1_HongKong", "C1_1.zip"))
    so = _find(stock_lv, TARGET)
    R, p = placement(stock_lv, so)
    stock_v = _verts(M.mesh_raw(stock_lv, so)) @ R + p
    allv = np.vstack([v for _, _, v in parts])
    s, fn = fit(allv, barrel_tip(parts), stock_v, stock_tip(stock_v))
    m = merge([(n, mm, fn(v)) for n, mm, v in parts])
    return parts, m, s

def apply_zip(src, out, game_dir=None, repeat_dir=None, log=lambda m: None):
    """The hi-res M60 on src's Items/RifleM60/M60 (if it has one); writes out. Returns a short note ('' = nothing)."""
    game_dir = game_dir or FRESH
    T = S.Level(src)
    to = _find(T, TARGET)
    if to is None or not M.has_mesh(T, to):
        if src != out: shutil.copy2(src, out)
        return ""
    parts, m, s = model_in_group(laptop_zip(game_dir))
    if T.header(to.hoff)[10] == m["p"][10]:             # already the hi-res one (a re-run)
        if src != out: shutil.copy2(src, out)
        return ""
    R, p = placement(T, to)
    local = ((np.frombuffer(m["verts"], "<f4").reshape(-1, 3).astype(np.float64) - p) @ R.T).astype("<f4").tobytes()
    m = dict(m, verts=local)
    tmpd = tempfile.mkdtemp(prefix="c47_m60_")       # build_mod points tempfile at build/tmp (not C:)
    try:
        donor = _full_packs(laptop_zip(game_dir), os.path.join(tmpd, "donor.zip"), repeat_dir or game_dir)
        tgt = src
        if not _has_member(src, "Pack.PAL"): tgt = _full_packs(src, os.path.join(tmpd, "target.zip"), repeat_dir or game_dir)
        D = S.Level(donor)
        body = _find(D, DONOR_PART)
        dkey = (os.path.normcase(os.path.abspath(donor)), body.hoff)
        import c47_transplant
        orig = M.mesh_raw
        def mesh_raw(lv, o):                            # the donor's Body slot hands the merged mesh to transplant
            if (os.path.normcase(os.path.abspath(lv.zpath)), o.hoff) == dkey: return m
            return orig(lv, o)
        M.mesh_raw = mesh_raw
        quiet = []
        try:
            c47_transplant.transplant(donor, tgt, os.path.join(tmpd, "out.zip"), [DONOR_PART],
                                      target_of={DONOR_PART: TARGET}, log=quiet.append)
        finally:
            M.mesh_raw = orig
        shutil.move(os.path.join(tmpd, "out.zip"), out)
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)
    log("\n".join(quiet))
    return "hi-res M60 (%d shop parts, %d verts, scale %.3f)" % (len(parts), m["p"][10], s)

if __name__ == "__main__":
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    tempfile.tempdir = os.path.join(os.path.dirname(HERE), "build", "tmp"); os.makedirs(tempfile.tempdir, exist_ok=True)
    print(apply_zip(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None, log=print) or "nothing to do")
