r"""Static test (no game): the texture pack a build ships holds, for every sign the owner judged on 2026-12-24, the version he picked.

The pack is made by the code build_mod.py and make_playtest.py use (c47_tex_options.fill) with the switches of mod/features.ini, from the real upscaled
pack (the files that matter only). Per texture:
  alternative  the file is there, a power-of-two enlargement, neither the pack's square pixels nor blurrier than the original, and it shrinks back to the original
  original     no file (c47gfx texrep.rs then leaves the game's own texture alone)
  untouched    byte-identical to the pack (the hotel sign, which he did not judge, the sibling signs and a wall)
  fringe       c47_tex_options.smooth() adds no light or dark line beside a hard edge (tools/c47_tex_fringe.py), and that measure does see the
               line in the version without the fix
  dirt         Soil_01 is the fine 1024 px one, the mean colour of the original
Then: with the switches off the copy equals the pack, the pack itself is never changed, and both builders call fill().
--stock: the pack without the switches: expected FAIL.   exit 0 = pass"""
import hashlib, os, re, shutil, sys, tempfile
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS); sys.path.insert(0, TOOLS)
import build_mod, c47_tex_fringe as Q, c47_tex_options as O, c47_tex_upscale as U
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]
PACK = next((d for d in (os.path.join(r, "mod", "assets", "textures") for r in (C47, U.ROOT)) if os.path.isdir(d)), None)
# the owner's words, typed here a second time on purpose: a change of the table in the tool alone must fail
ALTERNATIVE = ["C3_AreaSign_01a", "C3_RoadSign_02", "C3_Sign_01a"]                                    # pool women, street name, EXIT
ORIGINAL = ["C1_Sign_01", "C1_Sign_01a", "C1_Sign_01b", "C1_Sign_01c", "Calligraphy_01", "Sign_04",   # restaurant sign (4 squares), banner, street sign
            "Posters_01", "Posters_02", "C3_SignNotice_04", "C3_TrafficSign_03"]                      # wall posters, door notice, traffic sign
UNTOUCHED = ["C3_HotelSign_01", "C3_AreaSign_01b", "C3_TrafficSign_03a", "Calligraphy_02a", "Wall_56"]
ok = True
def check(name, good, note=""):
    global ok; ok &= bool(good); print("ok  " if good else "FAIL", name, note)
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def rgb(im, size=None, how=Image.BOX): return np.asarray(im.convert("RGB").resize(size or im.size, how)).astype(float)

def main():
    if not PACK or not os.path.isdir(U.SRC): print("SKIP: the upscaled pack or the extracted originals are not on this machine"); return
    feats = build_mod.load_features(os.path.join(C47, "mod", "features.ini"))
    if STOCK: feats = {}
    check("fine_dirt and smooth_signs are on in mod/features.ini", feats.get("fine_dirt") is True and feats.get("smooth_signs") is True)
    tmp = tempfile.mkdtemp(prefix="signs_", dir=os.path.join(TOOLS, "test-results") if os.path.isdir(os.path.join(TOOLS, "test-results")) else None)
    try:
        src, dst, off = (os.path.join(tmp, d) for d in ("pack", "built", "off")); os.makedirs(src)
        names = ALTERNATIVE + ORIGINAL + UNTOUCHED + ["Soil_01"]
        missing = [n for n in names if not os.path.exists(os.path.join(PACK, n + ".png"))]
        check("the pack has every texture this test knows", not missing, missing or "")
        if missing: return
        for n in names: shutil.copyfile(os.path.join(PACK, n + ".png"), os.path.join(src, n + ".png"))
        before = {n: sha(os.path.join(src, n + ".png")) for n in names}
        O.fill(src, dst, {k: v for k, v in feats.items() if k != "sharp_theatre_walls"})      # that one needs the whole pack and the GPU
        has = lambda n: os.path.exists(os.path.join(dst, n + ".png"))
        for n in ORIGINAL: check("%s: the game's own texture (no file)" % n, not has(n))
        for n in UNTOUCHED: check("%s: as in the pack" % n, has(n) and sha(os.path.join(dst, n + ".png")) == before[n])
        for n in ALTERNATIVE:
            if not has(n): check(n + ": alternative", False, "no file"); continue
            o = O.source(n); p = Image.open(os.path.join(dst, n + ".png")); k = p.width // o.width
            a = rgb(p); near = np.abs(a - rgb(o, p.size, Image.NEAREST)).mean(); back = np.abs(rgb(p, o.size) - rgb(o)).mean()
            grad = lambda x: np.abs(np.diff(x, axis=1)).max(2).mean()
            sharp = grad(a) / grad(rgb(o, p.size, Image.BILINEAR))
            check("%s: alternative" % n, k in (4, 8) and p.height == o.height * k and near > 1.5 and back < 12 and sharp > 1.05,
                  "x%d, %.1f from square pixels, %.1f from the original when shrunk, edges %.2f x a plain stretch" % (k, near, back, sharp))
        for n in ("C3_TrafficSign_03", "Sign_04", "C1_Sign_02", "C3_SignNotice_04"):
            o = O.source(n); a, b = Q.measure(o, O.smooth(o, clean=False)), Q.measure(o, O.smooth(o))
            check("%s: no fringe from smooth()" % n, a["light"] > 3 and b["light"] < 0.5 and b["dark"] < 0.5,
                  "light %.1f %% -> %.1f %%, dark %.1f %% -> %.1f %% of the edge pixels" % (a["light"], b["light"], a["dark"], b["dark"]))
        o = O.source("Soil_01"); p = Image.open(os.path.join(dst, "Soil_01.png")); d = np.abs(rgb(p).mean((0, 1)) - rgb(o).mean((0, 1))).max()
        check("Soil_01: the fine dirt", p.size == (1024, 1024) and d < 3, "%s, mean colour off by %.1f" % (p.size, d))
        O.fill(src, off, {}); check("switches off: the copy is the pack", all(sha(os.path.join(off, n + ".png")) == before[n] for n in names))
        check("the pack itself is unchanged", all(sha(os.path.join(src, n + ".png")) == before[n] for n in names))
        # make_playtest.py goes through playtest_preset.own_textures, which fills the folder (12-26)
        for f, how in (("build_mod.py", r"c47_tex_options\.fill\("), ("make_playtest.py", r"PP\.own_textures\("), ("playtest_preset.py", r"T\.fill\(")):
            check("%s fills scripts/textures with c47_tex_options.fill" % f, re.search(how, open(os.path.join(TOOLS, f), encoding="utf-8").read()))
        keep = O.SIGNS, O.REDRAWN                                                             # a redrawn sign: only when the table says so, and then that picture
        try:
            check("no sign is a redrawn one by itself", not [n for n, how in O.SIGNS.items() if how.startswith("redraw")])
            O.REDRAWN = os.path.join(tmp, "redrawn"); os.makedirs(O.REDRAWN)
            for t, c in (("", 10), ("_b", 20)): Image.new("RGB", (8, 8), (c, c, c)).save(os.path.join(O.REDRAWN, "Sign_04%s.png" % t))
            for how, c in (("redraw", 10), ("redraw_b", 20)):
                O.SIGNS = {"Sign_04": how}; O.signs(off); check("SIGNS %s takes that picture" % how, Image.open(os.path.join(off, "Sign_04.png")).getpixel((0, 0))[0] == c)
        finally: O.SIGNS, O.REDRAWN = keep
    finally: shutil.rmtree(tmp, ignore_errors=True)

if __name__ == "__main__":
    main(); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
