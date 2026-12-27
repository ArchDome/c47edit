"""Static test (no game): C1_4 Tzun's golden Desert Eagle (switches tzun_deagle + tzun_golden_deagle) in a built level.

  - Tzun's Weapon is the Deagle item group (tzun_deagle)
  - the Deagle item's base, slide and slide-MatPos meshes are the golden model (Golden Deagle*.glb vertex counts,
    the golden textures in Pack.PAL), not the stock 31 / 12-vertex meshes
  - the poison cut sequence's own copies (MatPos_DesertEagle / _Slide: the gun Tzun draws on 47) are the same meshes
  - the golden model stays in the stock Deagle's frame (its extent within 1.5 cm of the stock one), so grip,
    muzzle flash and cartridge eject boxes still line up

  - in the game (not with --no-game): that C1_4 loads, 47 takes the Deagle (giveall + item menu) and fires 3 shots;
    screenshots in test-results/golden_deagle/
usage: test_tzun_golden_deagle.py [--level PATH_TO_BUILT_C1_4.zip] [--no-game]   (default build/release/C1_HongKong/C1_4.zip)
Skipped (not failed) when tzun_golden_deagle is off in mod/features.ini and no --level is given.
"""
import os, sys, zipfile, configparser
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import c47spk as S, c47_glb as G, rr_detonator_grip as D
from c47_transplant import find_by_suffix

STOCK = "--stock" in sys.argv   # the clean install's C1_4 (tzun_deagle / tzun_golden_deagle off): expected FAIL
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)
LEVEL = os.path.join(C47, "Hitman Codename 47 GOG FRESH" if STOCK else os.path.join("build", "release"), "C1_HongKong", "C1_4.zip")
forced = "--level" in sys.argv
if forced: LEVEL = sys.argv[sys.argv.index("--level") + 1]
cp = configparser.ConfigParser(inline_comment_prefixes=(";",)); cp.read(os.path.join(C47, "mod", "features.ini"))
if not forced and not cp.getboolean("levels", "tzun_golden_deagle", fallback=False):
    print("skip (tzun_golden_deagle off)"); sys.exit(0)

MODELS = os.path.join(C47, "mod", "assets", "models")
def glb_verts(name):
    m = G.build_mesh(G.load_parts(os.path.join(MODELS, name)), lambda p: None)
    return len(m["verts"]) // 12
NV_BASE, NV_SLIDE = glb_verts("Golden Deagle.glb"), glb_verts("Golden Deagle Slide.glb")

ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

lv = S.Level(LEVEL)
deagle = [o for o in lv.objects if o.classname == "ZITEMGROUPWEAPON" and o.name == "GunDeserteagle"]
tzun = [o for o in lv.objects if o.name == "Ground" and o.path[:1] == ["Characters"] and o.path[-1:] == ["ZunTheBodyguard"]]
check("Tzun carries the Deagle", deagle and tzun and tzun[0].get("Weapon") == deagle[0].id)

def cp_section(key):
    return next((sec for sec in cp.sections() if cp.has_option(sec, key)), "DEFAULT")
def nv(suffix): return lv.header(find_by_suffix(lv, suffix).hoff)[10]
# bake_pistol_slides (build_mod.py, c47_transplant.bake_all_slides) puts the slide's vertices into the pistol frame too
BAKED = cp.getboolean(cp_section("bake_pistol_slides"), "bake_pistol_slides", fallback=False)
NV_FRAME = NV_BASE + NV_SLIDE if BAKED else NV_BASE
for suf, want in (("Items/GunDeserteagle/DesertEagle", NV_FRAME), ("Items/GunDeserteagle/DesertEagle_Slide", NV_SLIDE),
                  ("Items/GunDeserteagle/DesertEagle_SlideMatPos", NV_SLIDE),
                  ("C1_4_Poison_Zun/MatPos_DesertEagle", NV_BASE), ("C1_4_Poison_Zun/MatPos_DesertEagle_Slide", NV_SLIDE)):
    got = nv(suf); check("golden mesh on " + suf, got == want, "(%d verts, want %d)" % (got, want))

pal = S.read_chunk(zipfile.ZipFile(LEVEL).read("Pack.PAL"))
names = {c.maindata[20:c.maindata.index(b"\0", 20)].decode("latin-1") for c in pal.subchunks if len(c.maindata) > 20}
check("golden textures in Pack.PAL", {"Golden DesertEagle_01.001", "Golden DesertEagle_02"} <= names)

o = find_by_suffix(lv, "Items/GunDeserteagle/DesertEagle"); v = D._verts(lv, lv.header(o.hoff))
STOCK_LO, STOCK_HI = np.array([-5.9, 0.4, 2.6]), np.array([8.9, 3.6, 29.6])   # stock DesertEagle mesh extent
d = max(np.abs(v.min(0) - STOCK_LO).max(), np.abs(v.max(0) - STOCK_HI).max())
check("golden model in the stock Deagle frame", d <= 1.5, "(off by %.2f)" % d)
if "--no-game" not in sys.argv and ok:
    # in the game: this C1_4 loads, 47 takes the Deagle from the item menu (giveall), fires 3 shots;
    # screenshots in test-results/golden_deagle/ (third_person.png, fire_*.png) to look at the model
    sys.path.insert(0, HERE)
    import test_glb_import as T
    check("in game: the level loads, 47 draws and fires the golden Deagle",
          T.part3(LEVEL, key="golden_deagle", out=os.path.join(TOOLS, "test-results", "golden_deagle"), item="deserteagle",
                  fp_keys=("f1",)))                       # F1 = first person (c47menu), to see the gun
print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
