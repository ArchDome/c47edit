r"""Changes to the upscaled textures that the owner decides on, each behind its own switch in mod/features.ini (all "no" = the pack as it is):
  fine_dirt            Soil_01, the dirt at the Hong Kong restaurant: the texture's own grain, finer (tools/c47_tex_self_detail.py)
  smooth_signs         signs / posters / labels: the owner's choice per texture (table SIGNS below): smooth enlargement, or the game's own
                       texture (no file: the hook falls back to it). A sign that is not in the table keeps the pack's version (square pixels)
  sharp_theatre_walls  the C5_1 operating theatre's 32 px walls, floor and ceiling (tools/c47_tex_lowres_boost.py, runs Real-ESRGAN)
build_mod.py and make_playtest.py call fill(): the pack copied into the game folder's scripts\textures, then the changes put over the copy,
so mod/assets/textures is never changed.
  python tools/c47_tex_options.py FOLDER OPTION ...      the same on a folder of your own (a copy of the pack)"""
import os, shutil, sys, tempfile
import numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import c47_tex_upscale as U
import c47_tex_fringe as Q

# smooth_signs, texture by texture. The owner's picks of 2026-12-24 from signs_original_now_alternative.png (notes: tasks/notes/signs-1224.md).
# Not in the table on purpose: C3_HotelSign_01 (row 6, no answer yet) and every sign that was not on the sheet: they stay as the pack has them.
# "smooth" = exactly the picture he picked; "clean" = the same without its light and dark fringes (smooth()), for the next ones; "original" = the game's own.
# "redraw", "redraw_b", "redraw_c" = drawn new (tools/c47_tex_redraw.py; run it first, its pictures are not in git). None is chosen yet.
SIGNS = {
    "C3_AreaSign_01a": "smooth",        # Pool Area Women
    "C3_RoadSign_02": "smooth",         # street name (Budapest)
    "C3_Sign_01a": "smooth",            # EXIT
    "C1_Sign_01": "original",           # restaurant sign: one board of four squares, so all four together
    "C1_Sign_01a": "original",
    "C1_Sign_01b": "original",
    "C1_Sign_01c": "original",
    "Calligraphy_01": "original",       # restaurant banner
    "Sign_04": "original",              # street sign (Hong Kong)
    "Posters_01": "original",           # posters on the wall
    "Posters_02": "original",
    "C3_SignNotice_04": "original",     # door notice
    "C3_TrafficSign_03": "original",    # traffic sign (8 m lorry)
}

REDRAWN = os.path.join(os.path.dirname(HERE), "mod", "assets", "textures_redraw")

def source(name): return Image.open(os.path.join(U.SRC, name + ".png"))

def smooth(orig, clean=True):
    """Lanczos x8 (x4 above 128 px), then a wide mild sharpening; the alpha edge like the rest of the pack. Both steps overshoot at a hard edge (a white
    line round black letters, a dark one inside them: the owner, 2026-12-24), so the result is held between the lowest and the highest value the
    original has in the 3 x 3 texels around each pixel. clean=False: without that, as on the sheet the owner saw."""
    k = 8 if max(orig.size) <= 128 else 4; size = (orig.width * k, orig.height * k); im = orig.convert("RGBA")
    if im.getextrema()[3][0] < 128: im, _ = U.dilate_rgba(im)          # no background colour bleeding into the letters' edges
    rgb = im.convert("RGB").resize(size, Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=k * 0.9, percent=110, threshold=0))
    if clean:
        lo, hi = Q.envelope(im, size); rgb = Image.fromarray((np.clip(np.asarray(rgb), lo, hi) + 0.5).astype(np.uint8))
    if orig.mode != "RGBA": return rgb
    return Image.merge("RGBA", (*rgb.split(), U.alpha_up(orig.getchannel("A"), size)))

def signs(folder):
    for n, how in SIGNS.items():
        p = os.path.join(folder, n + ".png")
        if how in ("smooth", "clean"): smooth(source(n), clean=how == "clean").save(p)
        elif how == "original":
            if os.path.exists(p): os.remove(p)
        elif how in ("redraw", "redraw_b", "redraw_c"): shutil.copyfile(os.path.join(REDRAWN, n + how[6:] + ".png"), p)
        else: raise ValueError("SIGNS[%r] = %r" % (n, how))
    return list(SIGNS)

def dirt(folder):
    import c47_tex_self_detail as D
    D.build(np.asarray(source("Soil_01").convert("RGB"))).save(os.path.join(folder, "Soil_01.png")); return ["Soil_01"]

def theatre(folder):
    import c47_tex_lowres_boost as B
    tmp = tempfile.mkdtemp(prefix="c47_theatre_", dir=os.path.dirname(os.path.abspath(folder)))      # beside it: nothing on C:
    try:
        res = B.make(tmp); bad = {n: r for n, r in res.items() if r["status"] != "ok" or r.get("method") != "boost"}
        if bad or sorted(res) != B.DEFAULT: raise RuntimeError("sharp_theatre_walls: %s" % (bad or sorted(res)))
        for n in B.DEFAULT: shutil.copyfile(os.path.join(tmp, n + ".png"), os.path.join(folder, n + ".png"))
    finally: shutil.rmtree(tmp, ignore_errors=True)
    return B.DEFAULT

OPTIONS = {"fine_dirt": dirt, "smooth_signs": signs, "sharp_theatre_walls": theatre}

def files(option):
    """the textures (names without .png) that `option` changes, adds or takes away."""
    if option == "fine_dirt": return ["Soil_01"]
    if option == "smooth_signs": return list(SIGNS)
    import c47_tex_lowres_boost as B
    return list(B.DEFAULT)

def apply(folder, options):
    """put the chosen changes over the textures in `folder`; -> one log line per option. A change that can't be made stops the build."""
    lines = []
    for o in options:
        names = OPTIONS[o](folder)
        if not names: raise RuntimeError("%s changed no texture in %s" % (o, folder))
        lines.append("%s: %d textures (%s%s)" % (o, len(names), ", ".join(names[:4]), " ..." if len(names) > 4 else ""))
    return lines

def fill(src, dst, feats):
    """copy the pack `src` into `dst` and put the changes switched on in `feats` ({switch: True}) over the copy; -> log lines."""
    os.makedirs(dst, exist_ok=True); n = 0
    for fn in os.listdir(src):
        if fn.lower().endswith(".png"): shutil.copy2(os.path.join(src, fn), os.path.join(dst, fn)); n += 1
    return ["%d upscaled textures (hd_textures; the original textures stay as the fallback)" % n] + apply(dst, [o for o in OPTIONS if feats.get(o, False) is True])

if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2 or not os.path.isdir(a[0]) or set(a[1:]) - set(OPTIONS): print(__doc__); sys.exit(2)
    if os.path.normcase(os.path.abspath(a[0])).endswith(os.path.normcase(os.path.join("mod", "assets", "textures"))): sys.exit("work on a copy of the pack, not on mod/assets/textures")
    for line in apply(a[0], a[1:]): print(line)
