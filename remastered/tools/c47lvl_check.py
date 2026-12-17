"""Save gate for edited level packs (level editor, tasks/notes/level-editor.md). Static, no game run.

python tools/c47lvl_check.py LEVEL.zip [...]                 problems in each pack (exit 1 if any)
python tools/c47lvl_check.py --base BASE.zip EDITED.zip       also compare the edit with its unedited level

validate(zip) -> [problem text]:
  1. Pack.SPK chunk round trip (c47spk.Level asserts it)
  2. scene header word 1 (textured faces) not below the face records in XTFP (tests/test_level_face_count.py rule:
     too low = objects at the end of the list lose their textures)
  3. PROT / PCLP object counts = objects in the main / clip tree
  4. every object ref (T_REF, T_REFTAB, nested script DBLs, ZDEF scene globals) inside 1..objects
  5. Pack.LGT (lightmap textures, NLAP chunks keyed by TEXTURE id): ids ascending, none shared with Pack.PAL
  6. headers: inside PHEA; tag state byte 0-3; mesh vertex / face / UV ranges inside their buffers
  7. lightmap UV slots don't run over (c47mesh.uv2_overruns)
  8. textures used by faces exist in Pack.PAL + .DXT (or PackRepeat.*) or Pack.LGT, lightmaps (faces with the lit
     flag 0xC0, not the 0xFFFF default) exist in Pack.LGT, ids sorted, IXTP >= the highest id
  9. sound refs (T_SND: sounds, rooms, materials) are SNDR ids
compare(base, edited) -> [problem text]: every object that is in both (same path + name + occurrence) still refers
to the same objects (by path), and no texture / lightmap id of the base went missing (c47spk's old Pack.LGT
"remap" renumbered lightmap textures like object ids after an insert: caught here).
"""
import os, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c47spk as S, c47mesh as M


def _refs(dbl, out):
    for e in dbl.entries:
        if e[0] == S.T_REF and e[2]: out.append(e[2])
        elif e[0] == S.T_REFTAB: out.extend(x for x in e[2] if x)
        elif e[0] == S.T_SCRIPT: _refs(e[2], out)
    return out


def _snds(dbl, out):
    for e in dbl.entries:
        if e[0] == S.T_SND and e[2]: out.append(e[2])
        elif e[0] == S.T_SCRIPT: _snds(e[2], out)
    return out


def _lgt_ids(z):
    if "Pack.LGT" not in z.namelist(): return None
    root = S.read_chunk(z.read("Pack.LGT"))
    return [struct.unpack_from("<I", c.maindata, 0)[0] for c in root.subchunks
            if c.tag == S.tag("PALN") and len(c.maindata) >= 4]


def _tex_ids(z, game_dir):
    out = {}
    for ext in ("PAL", "DXT"):
        names = {n.lower(): n for n in z.namelist()}
        if "pack." + ext.lower() in names:
            root = S.read_chunk(z.read(names["pack." + ext.lower()]))
        elif "packrepeat." + ext.lower() in names:
            import anm_expand as E
            rep = os.path.join(game_dir or "", "Repeat." + ext)
            if not os.path.exists(rep): return None
            with open(rep, "rb") as f:
                root = E.expand_chunk(z.read(names["packrepeat." + ext.lower()]), f.read())
        else:
            return None
        out[ext] = [struct.unpack_from("<I", c.maindata, 0)[0] for c in root.subchunks if len(c.maindata) >= 4]
    return out


def validate(zpath, game_dir=None):
    errs = []
    try:
        lv = S.Level(zpath)
    except Exception as e:
        return ["can't read Pack.SPK: %s: %s" % (type(e).__name__, e)]
    R = lambda t: lv.root.find(t)
    n = len(lv.objects)
    # 2. face count
    x = R("XTFP").maindata; i = tot = 0
    while i + 12 <= len(x):
        k = struct.unpack_from("<I", x, i + 8)[0]; tot += k; i += 12 + 12 * k
    hdr = struct.unpack_from("<2I", lv.root.maindata, 0)[1]
    if hdr < tot: errs.append("scene header says %d textured faces, XTFP holds %d (objects would lose textures)" % (hdr, tot))
    # 3. tree counts
    nclip = sum(1 for o in lv.objects if o.path[:1] == ["<clip>"])
    for t, want in (("TORP", n - nclip), ("PLCP", nclip)):
        c = R(t)
        if c is not None and struct.unpack_from("<I", c.maindata, 0)[0] != want:
            errs.append("%s object count %d, tree has %d" % (t[::-1], struct.unpack_from("<I", c.maindata, 0)[0], want))
    # 4. refs
    for o in lv.objects:
        bad = [r for r in _refs(o.dbl, []) if not 1 <= r <= n]
        if bad: errs.append("%s: refs out of range %s" % ("/".join(o.path[-2:] + [o.name]), bad[:5]))
    z = R("FEDZ")
    if z is not None and len(z.multidata or []) > 1:
        bad = [r for r in _refs(S.DBL.parse(bytes(z.multidata[1]), 0), []) if not 1 <= r <= n]
        if bad: errs.append("ZDEF scene globals: refs out of range %s" % bad[:5])
    zf = zipfile.ZipFile(zpath)
    # 5. LGT
    ids = _lgt_ids(zf)
    if ids and any(b <= a for a, b in zip(ids, ids[1:])): errs.append("Pack.LGT: textures not in ascending id order")
    # 6. headers + mesh ranges
    ph = len(lv.phea.maindata)
    lens = {t: len(R(t).maindata) for t in ("REVP", "CAFP", "XTFP", "CVUP")}
    for o in lv.objects:
        nm = "/".join(o.path[-2:] + [o.name])
        if o.hoff + 24 > ph: errs.append("%s: header outside PHEA" % nm); continue
        if (o.chunk.tag >> 24) > 3: errs.append("%s: tag state byte %d" % (nm, o.chunk.tag >> 24))
        if not M.has_mesh(lv, o): continue
        p = lv.header(o.hoff)
        if p[6] * 4 + p[10] * 12 > lens["REVP"]: errs.append("%s: vertices past the vertex buffer" % nm)
        if p[7] * 2 + p[11] * 8 > lens["CAFP"] or p[8] * 2 + p[12] * 6 > lens["CAFP"]: errs.append("%s: faces past the face buffer" % nm)
        f0 = p[9]
        if f0 and not f0 & 0x80000000 and f0 - 1 + 12 > lens["XTFP"]: errs.append("%s: textured faces past XTFP" % nm)
    # 7. lightmap UV slots
    errs += ["lightmap UVs: " + b for b in M.uv2_overruns(lv)[:10]]
    # 8. textures
    tex = _tex_ids(zf, game_dir)
    if tex is None:
        errs.append("texture packs not found (Pack.PAL/.DXT or PackRepeat.* + the game folder's Repeat.*)")
    else:
        used = set(); lit = set(); seen = set()
        for o in lv.objects:
            if not M.has_mesh(lv, o): continue
            f0 = lv.header(o.hoff)[9]
            if f0 & 0x80000000: f0 = struct.unpack_from("<I", R("TADP").maindata, f0 & 0x7FFFFFFF)[0]
            if not f0 or f0 in seen or f0 - 1 + 12 > lens["XTFP"]: continue
            seen.add(f0)
            k = struct.unpack_from("<I", x, f0 - 1 + 8)[0]
            for j in range(k):
                f = struct.unpack_from("<6H", x, f0 - 1 + 12 + 12 * j)
                if f[0] & 0x30 and not f[2] & 0x8000: used.add(f[2])
                if f[0] & 0x1000 and not f[4] & 0x8000: used.add(f[4])   # second texture (shine map): playtest 032 crash
                if f[0] & 0xC0 and f[3] not in (0, 0xFFFF) and not f[3] & 0x8000: lit.add(f[3])
        lg = set(ids or [])
        for ext, lst in tex.items():
            missing = sorted(used - set(lst) - lg)
            if missing: errs.append("Pack.%s: %d textures used by faces are missing (e.g. %s)" % (ext, len(missing), missing[:5]))
            if lst != sorted(lst): errs.append("Pack.%s: textures not sorted by id" % ext)
        if lg & set(tex["PAL"]): errs.append("texture ids in both Pack.PAL and Pack.LGT: %s" % sorted(lg & set(tex["PAL"]))[:5])
        miss = sorted(lit - lg)
        if miss: errs.append("Pack.LGT: %d lightmaps used by faces are missing (e.g. %s)" % (len(miss), miss[:5]))
        last = struct.unpack_from("<I", R("IXTP").maindata, 0)[0]
        top = max([max(l) for l in tex.values() if l] + list(lg) + [0])
        if last < top: errs.append("IXTP last texture id %d below the highest texture %d" % (last, top))
    # 9. sounds
    r = R("RDNS")
    if r is not None:
        sids = {struct.unpack("<I", r.multidata[i][:4])[0] for i in range(0, len(r.multidata) - 1, 2)}
        for o in lv.objects:
            bad = [s for s in _snds(o.dbl, []) if s not in sids]
            if bad: errs.append("%s: sound ids not in SNDR %s" % ("/".join(o.path[-2:] + [o.name]), bad[:5]))
    zf.close()
    return errs


def _keys(lv):
    """object -> (path, occurrence) and back."""
    seen = {}; key = {}
    for o in lv.objects:
        p = "/".join(o.path + [o.name]); seen[p] = seen.get(p, 0) + 1
        key[o.id] = (p, seen[p])
    return key


def compare(base_zip, edited_zip):
    a, b = S.Level(base_zip), S.Level(edited_zip)
    ka, kb = _keys(a), _keys(b)
    b_by = {v: i for i, v in kb.items()}
    errs = []
    for o in a.objects:
        k = ka[o.id]
        if k not in b_by: continue                   # deleted
        ob = b.byid[b_by[k]]
        ra = [ka.get(r) for r in _refs(o.dbl, [])]
        rb = [kb.get(r) for r in _refs(ob.dbl, [])]
        if len(ra) == len(rb):
            diff = [(x, y) for x, y in zip(ra, rb) if x != y and x in b_by]
        else:                                        # refs to deleted objects were nulled / dropped
            alive = [x for x in ra if x in b_by]
            diff = [] if alive == rb else [(alive[:3], rb[:3])]
        if diff: errs.append("%s#%d: a ref now points elsewhere: %s -> %s" % (k[0], k[1], diff[0][0], diff[0][1]))
    za, zb = zipfile.ZipFile(base_zip), zipfile.ZipFile(edited_zip)
    la, lb = _lgt_ids(za), _lgt_ids(zb)
    if la is not None:
        lost = sorted(set(la) - set(lb or []))
        if lost: errs.append("Pack.LGT: %d lightmap textures of the base are gone or renumbered (e.g. %s)" % (len(lost), lost[:5]))
    za.close(); zb.close()
    return errs


def main(argv):
    base = None
    if "--base" in argv:
        i = argv.index("--base"); base = argv[i + 1]; argv = argv[:i] + argv[i + 2:]
    files = [a for a in argv if not a.startswith("-")]
    if not files:
        print(__doc__); return 2
    bad = 0
    for f in files:
        gd = os.path.dirname(os.path.dirname(os.path.abspath(f)))
        errs = validate(f, game_dir=gd)
        if base:
            known = set(validate(base, game_dir=os.path.dirname(os.path.dirname(os.path.abspath(base)))))
            errs = [e for e in errs if e not in known]
            if not errs: errs = compare(base, f)
        print("%-50s %s" % (os.path.basename(f), "OK" if not errs else "%d problem(s)" % len(errs)))
        for e in errs[:20]: print("   ", e)
        bad += bool(errs)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
