"""Build a level from FRESH GOG + selected groups of the hand-made c47edit changes (instead of the whole hand-made file).

Groups (switches in mod/features.ini [base]):
  hires_weapons        HiRes item / weapon meshes ("/Items/" objects; the Silverballer parts are left to
                       model_all_levels, which transplants them into every level)
  restored_crosswalks  RoadStripe meshes (C1_2, C1_3)
  no_invisible_walls   C1_1: NoWalk blockers removed (moved 5 km below the level - deleting objects would renumber
                       every reference) and the moved sign; C1_3: the Stop_NoHero exit boxes (mesh + position)
  hires_suit           47's suit texture (Hitman_Openjacket) at 512x512 instead of 256x256 (same texture id)
  level_edits          every other changed mesh / moved object (C1_3 broken pieces and pedestrian pose, C1_4 brothel
                       walls, C3_1 lamps, C4 terrain, range counters, ...)

Groups are computed by comparing fresh and hand-made levels object by object (same method as handmade_diff.py)
and cached in tools/handmade_groups.json. python c47_handmade_split.py [--refresh] lists them.
"""
import collections, json, os, shutil, struct, sys, tempfile, zipfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "re"))
import c47spk as S, c47mesh as M, c47_unrepeat, c47_transplant

FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
HANDMADE = os.path.join(C47, "mod", "handmade")
CACHE = os.path.join(getattr(sys, "_MEIPASS", HERE), "handmade_groups.json")
REPEAT_DIR = None        # folder holding Repeat.PAL / Repeat.DXT (default: FRESH)
GROUPS = ("hires_weapons", "hires_suit", "restored_crosswalks", "no_invisible_walls", "level_edits")
SILVERBALLER_ENDS = ("Items/GunHardBaller/Hardballer", "Items/GunHardBaller/Hardballer_Slide",
                     "Items/GunHardBaller/Hardballer_Slide_MatPos_Activate", "Items/GunBeretta92_Silenced/Beretta92Silenced",
                     "Items/GunBeretta92_Silenced/Beretta92Silenced_Slide", "Items/GunBeretta92_Silenced/Beretta92Silenced_SlideMatPos_Activate")

def _keyed(lv):
    seen = collections.Counter(); out = {}; total = collections.Counter()
    for o in lv.objects: total["/".join(o.path + [o.name])] += 1
    for o in lv.objects:
        full = "/".join(o.path + [o.name]); seen[full] += 1
        out[full if total[full] == 1 else "%s#%d" % (full, seen[full])] = o
    return out

def _world(lv):
    import testcopy
    return testcopy.world_positions(lv)

def compute(rel):
    """{group: {"meshes": [...], "moved": [...], "hide": [...]}} for one level (rel = 'C1_HongKong/C1_1.zip')."""
    a, b = S.Level(os.path.join(FRESH, rel)), S.Level(os.path.join(HANDMADE, rel))
    ka, kb = _keyed(a), _keyed(b)
    Wa, Wb = _world(a), _world(b)
    g = {k: {"meshes": [], "moved": [], "hide": [], "textures": []} for k in GROUPS}
    def group_of(key, kind):
        if "/Items/" in key: return "hires_weapons"
        last = key.rsplit("/", 1)[-1]
        if last.startswith("RoadStripe"): return "restored_crosswalks"
        if last.startswith(("NoWalk", "Stop_NoHero")) or (rel.endswith("C1_1.zip") and kind == "moved"): return "no_invisible_walls"
        return "level_edits"
    for k in ka.keys() & kb.keys():
        oa, ob = ka[k], kb[k]
        if M.has_mesh(a, oa) and M.has_mesh(b, ob):
            if _msig(M.mesh_raw(a, oa)) != _msig(M.mesh_raw(b, ob)):
                if k.endswith(SILVERBALLER_ENDS): pass
                elif k.startswith("Characters/") or "/Characters/" in k:
                    # skinned character meshes: grafting them crashes the level (C3_1 Terrorist_Guard_03) - skipped
                    g.setdefault("unsupported", {"meshes": []})["meshes"].append(k)
                else: g[group_of(k, "mesh")]["meshes"].append(k)
        if oa.id in Wa and ob.id in Wb and np.linalg.norm(Wa[oa.id][3, :3] - Wb[ob.id][3, :3]) > 1.0:
            g[group_of(k, "moved")]["moved"].append(k)
    for k in ka.keys() - kb.keys():
        g[group_of(k, "hide")]["hide"].append(k)
    for k in kb.keys() - ka.keys():
        raise ValueError("%s: hand-made level adds object %s (not supported)" % (rel, k))
    # textures changed in place (same id, other data): 47's HiRes suit
    zf, zh = zipfile.ZipFile(os.path.join(FRESH, rel)), zipfile.ZipFile(os.path.join(HANDMADE, rel))
    for kind in ("PAL", "DXT"):
        idx = [n for n in zf.namelist() if n.lower() == "packrepeat.%s" % kind.lower()]
        if not idx: continue
        fa = _tex(c47_unrepeat.expand(zf.read(idx[0]), open(os.path.join(FRESH, "Repeat." + kind), "rb").read()))
        fb = _tex(zh.read("Pack." + kind))
        for t in sorted(t for t in fa if t in fb and fa[t] != fb[t]):
            grp = "hires_suit" if b"Hitman_" in fb[t][:64] else "level_edits"
            if t not in g[grp]["textures"]: g[grp]["textures"].append(t)
    return {k: {kk: sorted(vv) for kk, vv in v.items()} for k, v in g.items()}   # (+ "unsupported" when any)

def _msig(m):
    """Mesh content by value: vertex floats with -0.0 == 0.0 (c47edit re-saves -0.0 as 0.0), faces, UVs."""
    v = tuple(x + 0.0 for x in struct.unpack("<%df" % (len(m["verts"]) // 4), m["verts"]))
    return (v, m["quads"], m["tris"], m["ftx"], m["uv1"])

def _tex(pack_bytes):
    return {struct.unpack_from("<I", c.maindata, 0)[0]: c.maindata for c in S.read_chunk(pack_bytes).subchunks if len(c.maindata) >= 4}

def groups(rel, refresh=False):
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    if refresh or rel not in cache:
        cache[rel] = compute(rel); json.dump(cache, open(CACHE, "w"), indent=1, sort_keys=True)
    return cache[rel]

SUNK = -500000.0         # y of everything the build hides under a level (rr_water_walls.py too). Never near -1,000,000: the game's death scene stands there

def _set_place(lv, obj, pos=None, mtx=None):
    """Give obj its own position (3 floats) and/or matrix (4 ints) entry, appended (entries can be shared)."""
    heads = bytearray(lv.phea.maindata)
    if pos is not None:
        sopp = lv.root.find("SOPP"); d = bytearray(sopp.maindata); off = len(d); d += struct.pack("<3f", *pos)
        sopp.maindata = bytes(d); struct.pack_into("<I", heads, obj.hoff + 16, off)
    if mtx is not None:
        xtmp = lv.root.find("XTMP"); d = bytearray(xtmp.maindata); idx = len(d) // 16; d += mtx
        xtmp.maindata = bytes(d); struct.pack_into("<I", heads, obj.hoff + 12, idx)
    lv.phea.maindata = bytes(heads); lv.dirty.add(lv.objects[0])

def apply(rel, enabled, src_zip, out_zip, log=print):
    """src_zip: the level to change (fresh, or fresh after other patches). Returns notes."""
    g = groups(rel); donor = os.path.join(HANDMADE, rel); notes = []
    tmpdir = tempfile.mkdtemp(prefix="c47split_")
    try:
        cur = os.path.join(tmpdir, "a.zip"); c47_unrepeat.convert(src_zip, cur, REPEAT_DIR or FRESH)
        meshes = [k for grp in enabled for k in g[grp]["meshes"]]
        if meshes:
            nxt = os.path.join(tmpdir, "b.zip"); q = []
            c47_transplant.transplant(donor, cur, nxt, meshes, log=q.append, reuse_textures=True, bake_slide=True); cur = nxt
        texs = sorted({t for grp in enabled for t in g[grp].get("textures", [])})
        if texs:
            zd, zc = zipfile.ZipFile(donor), zipfile.ZipFile(cur); new = {}
            for kind in ("PAL", "DXT"):
                dsub = {struct.unpack_from("<I", c.maindata, 0)[0]: c for c in S.read_chunk(zd.read("Pack." + kind)).subchunks}
                pack = S.read_chunk(zc.read("Pack." + kind))
                for c in pack.subchunks:
                    t = struct.unpack_from("<I", c.maindata, 0)[0]
                    if t in texs and t in dsub: c.tag = dsub[t].tag; c.maindata = dsub[t].maindata   # tag = pixel format
                new["Pack." + kind] = bytes(S.write_chunk(pack, bytearray()))
            nxt = os.path.join(tmpdir, "t.zip")
            with zipfile.ZipFile(nxt, "w") as zo:
                for i in zc.infolist():
                    z = zipfile.ZipInfo(i.filename, i.date_time); z.compress_type = i.compress_type
                    zo.writestr(z, new.get(i.filename) or zc.read(i))
            zc.close(); cur = nxt
        moved = [k for grp in enabled for k in g[grp]["moved"]]; hide = [k for grp in enabled for k in g[grp]["hide"]]
        if moved or hide:
            lv = S.Level(cur); kt = _keyed(lv); D = S.Level(donor); kd = _keyed(D)
            dpos, dmtx = D.root.find("SOPP").maindata, D.root.find("XTMP").maindata
            for k in moved:
                h = D.header(kd[k].hoff)
                _set_place(lv, kt[k], struct.unpack_from("<3f", dpos, h[4]), dmtx[h[3] * 16: h[3] * 16 + 16])
            for k in hide:
                _set_place(lv, kt[k], (0.0, SUNK, 0.0))
            nxt = os.path.join(tmpdir, "c.zip"); lv.save(nxt); cur = nxt
        for grp in enabled:
            n = sum(len(v) for v in g[grp].values())
            if n: notes.append("%s %d" % (grp.replace("_", " "), n))
        shutil.copy2(cur, out_zip)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
    return notes

if __name__ == "__main__":
    import glob
    rels = sorted(os.path.relpath(p, HANDMADE).replace("\\", "/") for p in glob.glob(os.path.join(HANDMADE, "C*", "C?_?.zip")))
    for rel in rels:
        g = groups(rel, "--refresh" in sys.argv)
        g = {k: v for k, v in g.items() if k in GROUPS or v.get("meshes")}
        print("%-32s " % rel + "  ".join("%s m%d/v%d/h%d/t%d" % (k, len(v["meshes"]), len(v.get("moved", [])), len(v.get("hide", [])), len(v.get("textures", []))) for k, v in g.items()))
