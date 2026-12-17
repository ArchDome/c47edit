"""Remastered and Restored: Armory stage 4 - laptop (i) previews for the Derringer, the kitchen knife and the Chinese
sword (feature `armory`; tasks/notes/re-armory.md). No laptop has a hi-res group for them.

The (i) preview loads the hi-res clip group the item table row names (HitmanDlc 0x0feb63b0: GunDerringer ->
"Weapons\\Derringer_Hires", CloseCombatKnifeKitchen -> "Weapons\\KnifeKitchen_Hires"; the sword's row is the blank
slot 7, named by c47menu shop_rows.rs: "Weapons\\ChineseSword_Hires"). The groups are made ONCE in a copy of the
clean C1_3 laptop (it has the Hardballer and the cleaver hi-res groups):
- clone the stock group (Hardballer_Hires for the pistol, KnifeMeatCleaver_Hires for the blades) under the new name;
- transplant the in-game model from C1_4 (the only meshes there are: 22-38 vertices) into the clone's mesh, turned
  into the hi-res axes and fitted into the stock model's box (as rr_laptop_silverballer does):
  pistol: in-game x up, y thick, z long (muzzle +z) -> hi-res x long (muzzle -x), y thick, z up: X = -z, Y = y, Z = x;
  blades: the same axes in both (x long, blade +x, tall z; checked on the cleaver's own two models): unchanged.
Then every laptop that lacks a group gets it (c47lvl.import_subtree: the meshes + textures come along).

python rr_armory_previews.py LAPTOP.zip OUT.zip GAME_DIR
"""
import os, sys, shutil, tempfile, zipfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c47spk as S, c47mesh as M, c47lvl as L
from c47_transplant import transplant, find_by_suffix, path_key

# (new group, stock group to clone, the stock mesh under it, in-game mesh in C1_4, kind)
PREVIEWS = (
    ("Derringer_Hires", "Hardballer_Hires", "Hardballer_Hires", "Items/GunDerringer/Derringer", "pistol"),
    ("KnifeKitchen_Hires", "KnifeMeatCleaver_Hires", "KnifeMeatCleaver_Hires01/KnifeMeatCleaver_Hires",
     "Items/CloseCombatKnifeKitchen/KnifeKitchen", "blade"),
    ("ChineseSword_Hires", "KnifeMeatCleaver_Hires", "KnifeMeatCleaver_Hires01/KnifeMeatCleaver_Hires",
     "Items/CloseCombatChineseSword/ChineseSword", "blade"),
)
BASE_LAPTOP = os.path.join("C1_HongKong", "C1_3_Laptop.zip")
MODELS = os.path.join("C1_HongKong", "C1_4.zip")

def _verts(lv, o):
    return np.frombuffer(M.mesh_raw(lv, o)["verts"], "<f4").reshape(-1, 3).astype(np.float64)

def _xform(d, h, kind):
    """fn(vertex bytes) -> vertex bytes: in-game axes -> hi-res, fitted (long + up axes) into the stock box, centred."""
    if kind == "pistol": turn = lambda v: np.stack([-v[:, 2], v[:, 1], v[:, 0]], axis=1)
    else: turn = lambda v: v.copy()
    t = turn(d); long_ax, up_ax = 0, 2
    dmin, dmax, hmin, hmax = t.min(0), t.max(0), h.min(0), h.max(0)
    s = float(min((hmax - hmin)[long_ax] / (dmax - dmin)[long_ax], (hmax - hmin)[up_ax] / (dmax - dmin)[up_ax]))
    dc, hc = (dmin + dmax) / 2, (hmin + hmax) / 2
    def fn(b):
        v = np.frombuffer(b, "<f4").reshape(-1, 3).astype(np.float64)
        return ((turn(v) - dc) * s + hc).astype("<f4").tobytes()
    return fn

def weapons_folder(lv):
    w = [o for o in lv.objects if o.name == "Weapons" and o.path[-1:] and o.path[-1].endswith("Items_hires.zip")]
    return w[0] if len(w) == 1 else None

def build_donor(game_dir, out_zip, log=lambda m: None):
    """A copy of the clean C1_3 laptop with the three preview groups made; returns out_zip."""
    src = os.path.join(game_dir, BASE_LAPTOP); models = os.path.join(game_dir, MODELS)
    tmp = out_zip + ".a.zip"
    if "Pack.PAL" not in zipfile.ZipFile(src).namelist():       # (a laptop on the global Repeat packs: expand it)
        import c47_unrepeat
        c47_unrepeat.convert(src, tmp, game_dir)
    else: shutil.copy2(src, tmp)
    lv = S.Level(tmp)
    for new, stock, _, _, _ in PREVIEWS:
        g = [o for o in lv.objects if o.name == stock and o.classname == "ZGROUP" and o.path[-1:] == ["Weapons"]]
        if len(g) != 1: raise SystemExit("%s: no single %s" % (src, stock))
        lv.clone_subtree(g[0], new)
    lv.dirty.add(lv.objects[0]); tmp2 = out_zip + ".b.zip"; lv.save(tmp2); os.remove(tmp)
    if "Pack.PAL" not in zipfile.ZipFile(models).namelist():    # the mission too (transplant reads its packs)
        import c47_unrepeat
        m2 = out_zip + ".m.zip"; c47_unrepeat.convert(models, m2, game_dir); models = m2
    D = S.Level(models)
    for new, stock, mesh, model, kind in PREVIEWS:
        T = S.Level(tmp2)
        target = "%s/%s" % (new, mesh)
        fn = _xform(_verts(D, find_by_suffix(D, model)), _verts(T, find_by_suffix(T, target)), kind)
        tmp3 = out_zip + ".c.zip"
        transplant(models, tmp2, tmp3, [model], log=log, target_of={model: target}, vert_xform={model: fn})
        os.replace(tmp3, tmp2)
        log("  preview %s <- %s" % (new, model))
    os.replace(tmp2, out_zip)
    if models.endswith(".m.zip"): os.remove(models)
    return out_zip

def apply_zip(src_zip, out_zip, donor_zip, log=lambda m: None):
    """Import the preview groups the laptop lacks from donor_zip (build_donor); save to out_zip (a different path
    from src_zip). Returns the names added."""
    dst = L.open_level(src_zip); src = L.open_level(donor_zip)
    wd = weapons_folder(dst)
    if wd is None: return []
    added = []
    for new, _, _, _, _ in PREVIEWS:
        if any(o.name == new and o.classname == "ZGROUP" for o in dst.objects): continue
        so = [o for o in src.objects if o.name == new and o.classname == "ZGROUP"]
        if len(so) != 1: continue
        L.import_subtree(dst, src, so[0], weapons_folder(dst), missing="null")
        added.append(new)
    if added: L.save(dst, out_zip, base=src_zip)
    return added

def main():
    a = sys.argv[1:]
    if len(a) != 3: raise SystemExit(__doc__)
    d = os.path.join(tempfile.gettempdir(), "c47_armory_previews_%d.zip" % os.getpid())
    build_donor(a[2], d, log=print)
    print(apply_zip(a[0], a[1], d))
    os.remove(d)

if __name__ == "__main__":
    main()
