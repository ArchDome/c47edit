"""Laptop shop: give every buyable weapon its hi-res preview model (the (i) button).

The (i) screen (StateWeapon, HitmanDlc 0xfd408a0) loads the model named by the engine's item table (HitmanDlc
0x0feb63b0, 24-byte rows: flags, item name, hi-res name, ...; e.g. GunBeretta92 -> "Weapons\\Beretta92_Hires") from the
laptop's clip group "AllLevels/LapTopMain.zip/AllLevels/Items_hires.zip". Four stock laptops (C1_4, C2_2, C3_1, C4_3)
have no "Weapons" group there at all, so every weapon's preview stays empty (found by tools/scratch/
probe_weapon_preview.py + a scan of every laptop's Items_hires tree). This copies each missing weapon model from a
stock laptop that has it: the object subtree with c47spk.insert_object (ids renumbered), then the meshes and their
textures with c47_transplant.

python rr_laptop_hires.py TARGET_LAPTOP.zip OUT.zip [GAME_DIR]   (GAME_DIR = the clean install: donor laptops, HitmanDlc,
                                                                  Repeat.PAL/.DXT; default: Hitman Codename 47 GOG FRESH)
"""
import copy, glob, os, shutil, struct, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c47spk as S
from c47_transplant import transplant
import c47mesh as M, c47_unrepeat

ITEM_TABLE = 0x0feb63b0          # HitmanDlc (preferred base 0x0fcc0000): first row (CloseCombatKnifePentagon)
HIRES_GROUP = "items_hires.zip"


def item_table(dlc_path):
    """{item name: hi-res path under Items_hires.zip, '/'-separated} from the engine's table."""
    d = open(dlc_path, "rb").read()
    pe = struct.unpack_from("<I", d, 0x3c)[0]; n = struct.unpack_from("<H", d, pe + 6)[0]
    so = struct.unpack_from("<H", d, pe + 20)[0]; base = struct.unpack_from("<I", d, pe + 52)[0]
    secs = [struct.unpack_from("<8sIIII", d, pe + 24 + so + 40 * i) for i in range(n)]
    def off(va):
        rva = va - base
        for _, vs, va0, rs, ro in secs:
            if va0 <= rva < va0 + max(vs, rs): return ro + rva - va0
        return None
    def cstr(va):
        o = off(va)
        return d[o: d.index(b"\0", o)].decode("latin-1") if o is not None else ""
    out, row = {}, ITEM_TABLE - 0x0fcc0000 + base
    for _ in range(200):
        flags, item, hires = struct.unpack_from("<3I", d, off(row))
        if off(item) is None or off(hires) is None: break           # past the table (rows: weapons, then items)
        a, b = cstr(item), cstr(hires)
        if a and b: out[a] = b.replace("\\", "/")
        row += 24
    return out


def hires_root(lv):
    """The laptop's Items_hires.zip clip group."""
    hits = [o for o in lv.objects if o.path[:1] == ["<clip>"] and o.name.lower().endswith(HIRES_GROUP)]
    return hits[0] if len(hits) == 1 else None


def rel_path(o, root):
    """Path of o below `root` ('Weapons/Beretta92_Hires/...'), or None."""
    full = o.path + [o.name]; rp = root.path + [root.name]
    return "/".join(full[len(rp):]) if full[:len(rp)] == rp and len(full) > len(rp) else None


def subtree(lv, top):
    """top and its descendants, depth-first in tree order."""
    out = [top]
    by_chunk = {id(o.chunk): o for o in lv.objects}
    for sc in top.chunk.subchunks: out += subtree(lv, by_chunk[id(sc)])
    return out


def add_hires(target_zip, out_zip, game_dir, log=print, extra=()):
    """Copy the missing hi-res weapon models into target_zip -> out_zip. Returns the item names fixed ([] = nothing to do:
    out_zip is not written). extra: items the build puts in this laptop's shop later (the syringe, which only C5_1's stock
    laptop sells and has a model for), so the laptop needs their models too."""
    table = item_table(os.path.join(game_dir, "HitmanDlc.dlc"))
    T = S.Level(target_zip)
    troot = hires_root(T)
    if troot is None: return []
    have = {rel_path(o, troot).lower() for o in T.objects if rel_path(o, troot)}
    want = sorted({o.name for o in T.objects if o.classname == "ZITEMGROUPWEAPON" and o.name in table
                   and table[o.name].lower() not in have})
    sold = [i for i in extra if i in table and i not in want and table[i].lower() not in have]
    if not want and not sold: return []
    donors = []                                       # (zip, Level, Items_hires root, {lower rel path: obj})
    for z in sorted(glob.glob(os.path.join(game_dir, "C*", "*_Lap[tT]op.zip"))):
        if os.path.abspath(z) == os.path.abspath(target_zip): continue
        D = S.Level(z); r = hires_root(D)
        if r is None: continue
        donors.append((z, D, r, {rel_path(o, r).lower(): o for o in D.objects if rel_path(o, r)}))
    # donors: the laptop holding the most of the missing models first (fewest donors). Playtest 003: C1_4 / C2_2 /
    # C3_1 took the Hardballer from C1_1 (first by name) and its (i) preview showed the slide texture on the grip,
    # although mesh, UVs, faces, textures and transform were byte-identical to C1_1's own (which renders fine).
    # Taken from C2_1 together with the other pistols it renders like stock (tasks/FIXES.md).
    paths = {table[i].lower() for i in want}          # (not `extra`: it must not change where the stock weapons' models come from)
    donors.sort(key=lambda d: (-len(paths & set(d[3])), d[0]))
    plan, fixed = {}, []                              # donor zip -> mesh suffixes to transplant
    done = set()
    for item in want + sold:
        hp = table[item]
        if hp.lower() in done: fixed.append(item); continue            # two items, one model (e.g. the envelopes)
        done.add(hp.lower())
        src = next(((z, D, r, objs[hp.lower()]) for z, D, r, objs in donors if hp.lower() in objs), None)
        if src is None: log("  %s: no stock laptop has %s" % (item, hp)); continue
        z, D, r, top = src
        # parent groups ("Weapons") first: copy the donor's group object when the target lacks it
        parent = troot
        for part in hp.split("/")[:-1]:
            nxt = [o for o in T.objects if o.path == parent.path + [parent.name] and o.name.lower() == part.lower()]
            if nxt: parent = nxt[0]; continue
            dg = [o for o in D.objects if o.path == (r.path + [r.name] + hp.split("/")[:hp.split("/").index(part)])
                  and o.name.lower() == part.lower()][0]
            parent = copy_one(T, D, dg, parent)
        nodes = {id(top.chunk): parent}
        for o in subtree(D, top):
            par = nodes[id(o.chunk)] if o is top else None
            if par is None: par = nodes[id(o.chunk)]
            new = copy_one(T, D, o, par)
            for sc in o.chunk.subchunks: nodes[id(sc)] = new
            if M.has_mesh(D, o): plan.setdefault(z, []).append(rel_path(o, r))
        fixed.append(item)
    if not fixed: return []
    # work next to out_zip (never on C:); fresh laptops keep a texture index (PackRepeat.*): the mesh transplant needs
    # full Pack.PAL / Pack.DXT on both sides (c47_unrepeat, like c47edit's save)
    work = tempfile.mkdtemp(prefix="c47_hires_", dir=os.path.dirname(os.path.abspath(out_zip)))
    try:
        cur = os.path.join(work, "t0.zip")
        T.dirty.add(T.objects[0]); T.save(cur)
        if "Pack.PAL" not in zipfile.ZipFile(cur).namelist():
            c47_unrepeat.convert(cur, os.path.join(work, "t1.zip"), game_dir); cur = os.path.join(work, "t1.zip")
        for i, (z, sufs) in enumerate(sorted(plan.items())):
            dz = os.path.join(work, "d%d.zip" % i)
            if "Pack.PAL" in zipfile.ZipFile(z).namelist(): shutil.copy2(z, dz)
            else: c47_unrepeat.convert(z, dz, game_dir)
            nxt = os.path.join(work, "t%d.zip" % (i + 2))
            transplant(dz, cur, nxt, sufs, log=lambda m: None, reuse_textures=True, drop_lightmaps=True)
            cur = nxt
        shutil.move(cur, out_zip)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    log("  hi-res previews added: " + ", ".join(fixed))
    return fixed


def copy_one(T, D, o, parent):
    """Insert a copy of donor object o (header, properties, position, matrix) as the last child of `parent` in T.
    Mesh fields still point into the donor's buffers until c47_transplant moves the mesh over."""
    h = list(D.header(o.hoff))
    pos = struct.unpack_from("<3f", D.root.find("SOPP").maindata, h[4])
    mtx = D.root.find("XTMP").maindata[h[3] * 16: h[3] * 16 + 16]
    dbl = copy.deepcopy(o.dbl)
    for e in dbl.entries:                             # no references out of a hi-res model (none in the stock ones)
        if e[0] == S.T_REF: e[2] = 0
        elif e[0] == S.T_REFTAB: e[2] = []
    if M.has_mesh(D, o): h[6] = h[7] = h[8] = h[9] = 0
    return T.insert_object(parent, o.name, h, dbl, pos, mtx)


if __name__ == "__main__":
    game = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                              "Hitman Codename 47 GOG FRESH")
    print(add_hires(sys.argv[1], sys.argv[2], game) or "nothing to add")
