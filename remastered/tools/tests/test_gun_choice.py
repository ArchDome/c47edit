"""Automated test: the gun choice (mod/features.ini [silverballer] silverballer = no / yes; installer checkbox).

The build's own steps (build_mod.split_base + patch_level on C1_4, patch_locale on the hand-made locale), run for
both choices into test-results/gun_choice/:
  original (silverballer = no, the default): C1_4's pistols are the hand-made hi-res Hardballer (frame + slide + its
    _MatPos_Activate twin) and Beretta 92SD (mod/handmade/C1_HongKong/C1_4.zip's item meshes, byte-identical), no
    Silverballer icon / SD stats; the locale names them as the game does in both of its folders ("AMT 1911 'Hardballer'" / "Hardballer",
    "Beretta 92, silenced" / "Beretta 92SD").
  silverballer = yes: the final Silverballer model (tools/c47_glb.py from mod/assets/models: base 540 verts without
    the slide, slide 347), the Silverballer SD from the C1_3 import, both icons; names "Silverballer", "Silverballer SD".
Then the original C1_4 in the game (headless): 47 takes GunHardBaller from the item menu, fires 3 shots in first
person, the game keeps running (screens test-results/gun_choice/original/).
`--no-game`: the build checks only.   exit 0 = pass
"""
import os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import c47spk as S, c47mesh as M
from c47_transplant import find_by_suffix
import build_mod as B

RUN_ALONE = True
YES = True   # the choice the "silverballer = yes" build gets; tests/mutate.py: False = the build ignoring the choice
MUTATE = [("const", "YES", False)]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)
OUT = os.path.join(TOOLS, "test-results", "gun_choice")
FRAME, SLIDE, SLIDE2 = B.SILVERBALLER_PARTS[:3]
SD = B.SILVERBALLER_PARTS[3]

def mesh(lv, suf): return M.mesh_raw(lv, find_by_suffix(lv, suf))["verts"]

def names(zp):
    x = zipfile.ZipFile(zp).read("resources.xml").decode("latin-1")
    get = lambda k: re.findall(r'<resource id="%s">\s*<string>(.*?)</string>' % k, x, re.S)
    return get("GunHardBaller"), get("GunBeretta92_Silenced")      # every folder's (item names, short names)

def build(choice):
    B.F = B.load_features(B.FEATURES); B.F["silverballer"] = choice; B._PREVIEW[:] = []
    rel = "C1_HongKong/C1_4.zip"
    src, _ = B.split_base(rel, os.path.join(B.FRESH, rel), ())
    out = os.path.join(OUT, "C1_4_%s.zip" % ("silverballer" if choice else "original"))
    notes = B.patch_level(src, out, "C1_4", False); os.remove(src)
    loc = os.path.join(OUT, "locale_%s.zip" % ("silverballer" if choice else "original"))
    B.patch_locale(os.path.join(B.HANDMADE, "Setup", "locale.zip"), loc)
    return out, notes, names(loc)

def shop_pistols():
    """C1_2's hand-made laptop has a Silverballer in both pistol previews; with the original guns its shop must show the
    game's own Hardballer and Beretta 92SD (2026-12-24). build_mod's step on a copy, compared with the clean laptop."""
    import shutil
    import rr_laptop_silverballer as R
    rel = os.path.join("C1_HongKong", "C1_2_Laptop.zip"); clean = os.path.join(B.FRESH, rel); z = os.path.join(OUT, "C1_2_Laptop.zip")
    shutil.copy2(os.path.join(B.HANDMADE, rel), z); same = lambda: [mesh(S.Level(z), s) == mesh(S.Level(clean), s) for s in (R.HIRES, R.SD_HIRES)]
    before = same(); R.stock_pistols(z, clean, B.FRESH); after = same()
    built = os.path.join(B.RELEASE, rel); note = ""
    if os.path.exists(built) and not B.load_features(B.FEATURES).get("silverballer"):
        z = built; b = same(); note = "; build/release %s" % b; after += b
    print("original guns, C1_2 shop previews = the game's own: hand-made file %s, after the build's step %s%s" % (before, after[:2], note))
    return all(after)

def main():
    os.makedirs(OUT, exist_ok=True)
    hm = S.Level(B.HARDBALLER_DONOR); sbd = S.Level(B.SILVERBALLER_DONOR)
    global FRESH_NAMES; FRESH_NAMES = names(os.path.join(B.FRESH, "Setup", "locale.zip"))
    ok = True
    o_zip, o_notes, o_names = build(False)
    lv = S.Level(o_zip)
    same = {s.split("/")[-1]: mesh(lv, s) == mesh(hm, s) for s in (SLIDE, SLIDE2)}
    # bake_pistol_slides: every frame carries its slide (off since playtest 035: pistol_slide_at_rest draws the slide
    # object from the start and the frame stays as modelled - test_pistol_slides)
    baked = B.on("bake_pistol_slides")
    same["Hardballer"] = mesh(lv, FRAME) == mesh(hm, FRAME) + (mesh(hm, SLIDE) if baked else b"")
    same["Beretta92Silenced"] = mesh(lv, SD) == mesh(hm, SD) + (mesh(hm, SD + "_Slide") if baked else b"")
    good = all(same.values()) and o_names == FRESH_NAMES and not any("icon" in n for n in o_notes)
    print("original: hand-made hi-res parts %s; names %s; notes %s" % (same, o_names, [n for n in o_notes if "model" in n or "icon" in n or "SD" in n]))
    ok = ok and good
    s_zip, s_notes, s_names = build(YES)
    lv = S.Level(s_zip)
    nframe = len(mesh(lv, FRAME)) // 12; nslide = len(mesh(lv, SLIDE)) // 12
    sd_same = mesh(lv, SD) == mesh(sbd, SD) + (mesh(sbd, SD + "_Slide") if baked else b"")
    good = (nframe == 540 + (347 if baked else 0) and nslide == 347 and sd_same and s_names == (["Silverballer"] * 2, ["Silverballer SD"] * 2)
            and "loud icon" in s_notes and "SD icon" in s_notes)
    print("silverballer: frame %d verts, slide %d (final model 540, + 347 when baked / 347), SD from C1_3 %s; names %s; notes %s"
          % (nframe, nslide, sd_same, s_names, [n for n in s_notes if "model" in n or "icon" in n or "SD" in n]))
    ok = ok and good
    good = shop_pistols(); ok = ok and good
    if "--no-game" not in sys.argv:
        import test_glb_import as T
        ok = T.part3(o_zip, key="gun_choice_original", out=os.path.join(OUT, "original")) and ok
    B.F = {}
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
