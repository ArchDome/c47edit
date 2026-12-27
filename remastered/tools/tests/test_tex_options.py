"""Static test (no game): two texture options of mod/features.ini [levels], which tools/c47_tex_options.fill() / apply()
puts over a copy of the upscaled pack (mod/assets/textures) in the build's scripts/textures when hd_textures is on.
SKIP (exit 0, with the reason) when the pack or the clean originals are not on this machine.
smooth_signs is judged by test_sign_choices.py since signs-1224 (the owner's pick per texture: smooth, or the game's own
texture = no file); it is no longer judged here (a3-texopt 12-24). History: written by a3-gaps2, NOT RUN in a game slot
(none needed); sharp_theatre_walls never ran from a worktree, see below.
  fine_dirt            Soil_01 (the Hong Kong restaurant's dirt): the texture's own grain, finer
                       (c47_tex_self_detail): 1024x1024, at least SHARPER x the detail (mean |Laplacian|) of the pack's
                       Soil_01 scaled to the same size, mean colour within COLOUR levels of the clean original's.
  sharp_theatre_walls  the C5_1 operating theatre's 32 px walls / floor / ceiling (c47_tex_policy.BOOST: Wall_56,
                       Wall_57a, Ceiling_15, Floor_53; c47_tex_lowres_boost, Real-ESRGAN twice): each changed, at least
                       BOOST_MIN px wide, at least BOOST_SHARPER x the detail of the pack's file scaled to the same size, mean
                       colour within COLOUR levels of the clean original's.
Route: each option is applied on its own to a private copy of just its pack files (test-results/tex_options/<option>/)
and judged as above - whatever features.ini says, so a switched-off option is still checked. Then the release
(build/release, or --release DIR): with a texture pack in scripts/textures (hd_textures on), every file of a switched-ON
option differs from the pack and every file of a switched-OFF one is the pack's (byte for byte); without one, nothing
to judge (printed; with hd_textures on and no folder: FAIL).
`--options a,b` judges only those options (default both). PASS: every judged option's checks and the release.
`--stock` (and MUTATE const STOCK): apply() is not called (the copies stay the pack's files): FAIL.
Needs the pack (mod/assets/textures, tools/c47_textures.py) and the clean originals (c47_tex_upscale.SRC, the main
checkout's source-art). sharp_theatre_walls runs Real-ESRGAN (J:\\Tools\\realesrgan, a few seconds; it waits while the
main checkout's ship.lock exists and writes its temp files in the main checkout's source-art\\textures\\v2_work\\tmp):
that part was NOT run from the a3-gaps2 worktree (the helper rules forbid writing in the main checkout), so its numbers
(BOOST_MIN, BOOST_SHARPER) are unproven. About 30 s without it.
Not covered: how the textures look in the game (texrep loads whatever PNG is in the folder: test_texrep); the build's
own wiring beyond the release check (build_mod calls apply() inline in main()).
Paths: the pack and build/release of the checkout named by env C47_DATA_ROOT, else this checkout's, else the main
checkout's (c47_tex_upscale.ROOT), the first that has the pack (read only), as test_sign_choices.py.
Not RUN_ALONE: no game; Real-ESRGAN takes the shared GPU for seconds.
"""
import configparser, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import numpy as np
from PIL import Image
import c47_tex_options as O, c47_tex_upscale as U, c47_tex_policy as P

ROOTS = [r for r in (os.environ.get("C47_DATA_ROOT"), C47, U.ROOT) if r]
DATA = next((r for r in ROOTS if os.path.isdir(os.path.join(r, "mod", "assets", "textures"))), ROOTS[0])
PACK = os.path.join(DATA, "mod", "assets", "textures")
REL = os.path.join(DATA, "build", "release")
if "--release" in sys.argv: REL = sys.argv[sys.argv.index("--release") + 1]
STOCK = "--stock" in sys.argv          # apply() not called: a module switch for mutate.py
MUTATE = [("const", "STOCK", True)]
OPTIONS = ("fine_dirt", "sharp_theatre_walls")   # smooth_signs: test_sign_choices.py
if "--options" in sys.argv: OPTIONS = tuple(sys.argv[sys.argv.index("--options") + 1].split(","))
OUT = os.path.join(TOOLS, "test-results", "tex_options")
SHARPER = 3.0
BOOST_SHARPER = 1.5
COLOUR = 4.0
BOOST_MIN = 512

ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

cp = configparser.ConfigParser(inline_comment_prefixes=(";",)); cp.read(os.path.join(C47, "mod", "features.ini"))
def on(k, default=False):
    for s in cp.sections():
        if cp.has_option(s, k): return cp.get(s, k).strip().lower() in ("yes", "true", "1", "on")
    return default

def names(option):
    if option == "fine_dirt": return ["Soil_01"]
    if option == "sharp_theatre_walls": return sorted(P.BOOST)
    raise ValueError("option %r is not judged here (smooth_signs: test_sign_choices.py)" % option)

def rgb(p): return np.asarray(Image.open(p).convert("RGB")).astype(np.float32)
def detail(a):
    g = a.mean(axis=2)
    return float(np.abs(4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]).mean())
def same_file(a, b): return os.path.exists(a) and os.path.exists(b) and open(a, "rb").read() == open(b, "rb").read()

def copy_and_apply(option):
    d = os.path.join(OUT, option); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    for n in names(option): shutil.copy2(os.path.join(PACK, n + ".png"), d)
    lines = [] if STOCK else O.apply(d, [option])
    print("     %s: %s" % (option, lines or "not applied (--stock)"))
    return d

def judge_sharp(option, d, n, min_w, sharper):
    new, pk, og = os.path.join(d, n + ".png"), os.path.join(PACK, n + ".png"), os.path.join(U.SRC, n + ".png")
    a = rgb(new); w = a.shape[1]
    up = np.asarray(Image.open(pk).convert("RGB").resize((a.shape[1], a.shape[0]), Image.BICUBIC)).astype(np.float32)
    dn, dp = detail(a), detail(up)
    col = float(np.abs(a.reshape(-1, 3).mean(0) - rgb(og).reshape(-1, 3).mean(0)).max())
    check("%s %s: changed, %d px wide (>= %d), detail %.2f vs the pack's %.2f (>= x%.1f), mean colour off by %.1f (<= %.0f)"
          % (option, n, w, min_w, dn, dp, sharper, col, COLOUR),
          not same_file(new, pk) and w >= min_w and dn >= sharper * dp and col <= COLOUR)

def release():
    tex = os.path.join(REL, "scripts", "textures")
    if not os.path.isdir(tex) or not any(os.path.exists(os.path.join(tex, n + ".png")) for n in names("fine_dirt")):
        check("release: no texture pack in scripts/textures - the options do nothing there (hd_textures %s)" % ("on" if on("hd_textures") else "off"),
              not on("hd_textures"))
        return
    for o in OPTIONS:
        ns = names(o); diff = [n for n in ns if not same_file(os.path.join(tex, n + ".png"), os.path.join(PACK, n + ".png"))]
        if on(o): check("release %s (on): its textures differ from the pack" % o, diff, "(%d of %d)" % (len(diff), len(ns)))
        else: check("release %s (off): its textures are the pack's" % o, not diff, str(diff[:4]))

def main():
    if not os.path.isdir(PACK) or not os.path.isdir(U.SRC):
        print("SKIP: the upscaled pack (%s) or the extracted originals (%s) are not on this machine" % (PACK, U.SRC)); return 0
    bad = [o for o in OPTIONS if o not in ("fine_dirt", "sharp_theatre_walls")]
    if bad: print("unknown option(s) %s (smooth_signs: test_sign_choices.py)" % bad); return 2
    print("pack: %s; originals: %s; release: %s%s; options judged: %s" % (PACK, U.SRC, REL, "  (--stock: apply() not called)" if STOCK else "", ", ".join(OPTIONS)))
    for o in OPTIONS:
        d = copy_and_apply(o)
        if o == "fine_dirt": judge_sharp(o, d, "Soil_01", 1024, SHARPER)
        elif o == "sharp_theatre_walls":
            for n in names(o): judge_sharp(o, d, n, BOOST_MIN, BOOST_SHARPER)
        else: check("option %s" % o, False, "(not judged here)")
    release()
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
