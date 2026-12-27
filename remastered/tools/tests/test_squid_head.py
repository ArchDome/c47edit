"""Automated test: mod/features.ini [levels] squid_head (default no; a JOKE for a video, not for release) - 47's skin
light blue. tools/c47_squid_head.py decodes 47's head texture Hitman_Head_01 (256x256, face + scalp + ears + hands)
from the clean C1_1, recolours the skin (warm pixels: red > green > blue, red - blue > 25) light blue with the same
shading, leaves the rest (eyes, teeth, barcode) and scales it 4x; build_mod writes it as
scripts/textures/Hitman_Head_01.png and sets c47gfx.ini [Render] TextureReplace=1 (c47gfx texrep.rs, OpenGL only).

Static (always; alone with `--static`):
  picture  c47_squid_head.write() into test-results/squid_head/tex/ (--stock: the clean texture, only scaled 4x):
           1024x1024; compared with the clean 256x256 texture (the picture box-scaled back to 256): the skin is at
           least MIN_SKIN of the texture, at least BLUE_SHARE of the skin pixels are blue (blue > red + 20), the blue
           follows the skin's own shading (correlation of blue with the clean luminance >= MIN_SHADE over the skin),
           and the other pixels stay (median |difference| <= KEEP_DIFF levels).
  release  build/release (or --release DIR) as this checkout's features.ini says: squid_head yes -> the built
           scripts/textures/Hitman_Head_01.png is this picture and c47gfx.ini TextureReplace=1; no -> no blue head
           picture there (missing, or not blue) and TextureReplace = hd_textures (the switch adds nothing).
Live (headless C1_1 of the test install; c47gfx loaded early by the install's ASI loader as test_texrep does, muted,
god 1): env C47GFX_TEXREP = a folder holding ONLY the squid picture, C47GFX_TEXLOG=1; after 40 frames c47gfx_texrep(2)
(textures replaced) >= 1 and c47gfx_textures.log has a "replaced" / "wreplaced" line for Hitman_Head_01: the engine
loads 47's head under that name and the hook swaps it. `--stock`: no C47GFX_TEXREP (nothing replaced).
PASS: every check. `--stock` (and MUTATE const STOCK): the clean texture as "the picture", the clean install as the
release (no c47gfx.ini) and no replacement folder in the game: FAIL.
Not covered: build_mod's squid_head = yes steps themselves (inline in build_mod.main, not callable alone) unless
the release was built with squid_head = yes; how it looks on screen (no screenshot is judged; the joke is for a video, the owner judges it); Direct3D
(texrep is OpenGL only); the smooth_head geometry (test_smooth_head).
About 5 s static, about 1-2 minutes live (one C1_1 load). Not RUN_ALONE (as test_texrep): it writes c47gfx_textures.log
in the test install's scripts folder and sets TEST's c47gfx.ini to the build's values for the run (gfx_common.baseline_ini).
Paths: FRESH and build/release of this checkout, or of the checkout named by env C47_DATA_ROOT (read only).
"""
import configparser, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import numpy as np
from PIL import Image

DATA = os.environ.get("C47_DATA_ROOT") or C47
FRESH = os.path.join(DATA, "Hitman Codename 47 GOG FRESH")
REL = os.path.join(DATA, "build", "release")
if "--release" in sys.argv: REL = sys.argv[sys.argv.index("--release") + 1]
STOCK = "--stock" in sys.argv          # the clean texture / install, no replacement in the game: a module switch for mutate.py
STATIC_ONLY = "--static" in sys.argv
MUTATE = [("const", "STOCK", True)]
if STOCK: REL = FRESH
OUT = os.path.join(TOOLS, "test-results", "squid_head")
TEX = os.path.join(OUT, "tex")
NAME = "Hitman_Head_01"
MIN_SKIN = 0.30
BLUE_SHARE = 0.90
MIN_SHADE = 0.90
KEEP_DIFF = 6
LEVEL = "C1_HongKong/C1_1.zip"

ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

cp = configparser.ConfigParser(inline_comment_prefixes=(";",)); cp.read(os.path.join(C47, "mod", "features.ini"))
def on(k, default=True):
    for s in cp.sections():
        if cp.has_option(s, k): return cp.get(s, k).strip().lower() in ("yes", "true", "1", "on")
    return default

def squid_module():
    import c47skin, c47_head_textures as HT, c47_squid_head as Q
    c47skin.FRESH = FRESH; HT.DEFAULT_LEVEL = os.path.join(FRESH, "C1_HongKong", "C1_1.zip")
    return Q

def make():
    """-> (the picture's path, the clean 256x256 texture as an RGBA array)."""
    Q = squid_module(); clean = Q.head_texture()
    if STOCK:
        os.makedirs(TEX, exist_ok=True); p = os.path.join(TEX, NAME + ".png")
        clean.convert("RGBA").resize((clean.width * 4, clean.height * 4), Image.BICUBIC).save(p)
    else: p = Q.write(TEX)
    return p, np.asarray(clean.convert("RGBA")).astype(np.float32)

def judge(p, c):
    """[(name, ok, extra)] for the picture at p against the clean texture array c."""
    im = Image.open(p).convert("RGBA")
    out = [("picture is 4x the clean texture (%dx%d)" % (c.shape[1] * 4, c.shape[0] * 4), im.size == (c.shape[1] * 4, c.shape[0] * 4), "(%dx%d)" % im.size)]
    a = np.asarray(im.resize((c.shape[1], c.shape[0]), Image.BOX)).astype(np.float32)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    skin = (r > g) & (g > b) & (r - b > 25)
    share = float(skin.mean())
    blue = float(((a[..., 2] > a[..., 0] + 20) & skin).sum() / max(1, skin.sum()))
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    shade = float(np.corrcoef(lum[skin], a[..., 2][skin])[0, 1]) if skin.sum() > 10 and a[..., 2][skin].std() > 0 else 0.0
    keep = float(np.median(np.abs(a[..., :3] - c[..., :3]).max(axis=2)[~skin])) if (~skin).any() else 99.0
    out += [("skin is >= %.0f %% of the texture" % (MIN_SKIN * 100), share >= MIN_SKIN, "(%.1f %%)" % (share * 100)),
            ("skin is blue (>= %.0f %% of its pixels)" % (BLUE_SHARE * 100), blue >= BLUE_SHARE, "(%.1f %%)" % (blue * 100)),
            ("the blue keeps the skin's shading (corr >= %.2f)" % MIN_SHADE, shade >= MIN_SHADE, "(%.3f)" % shade),
            ("the rest is kept (median |diff| <= %d)" % KEEP_DIFF, keep <= KEEP_DIFF, "(%.1f)" % keep)]
    return out

def is_blue_head(p, c):
    return os.path.exists(p) and all(good for name, good, _ in judge(p, c)[2:3])

def gfx_ini_value(key):
    p = os.path.join(REL, "scripts", "c47gfx.ini")
    if not os.path.exists(p): return None
    for line in open(p, encoding="latin-1").read().splitlines():
        if "=" in line and not line.lstrip().startswith(";") and line.split("=", 1)[0].strip() == key: return line.split("=", 1)[1].strip()
    return None

def static():
    shutil.rmtree(TEX, ignore_errors=True)
    p, c = make()
    for name, good, extra in judge(p, c): check(name, good, extra)
    built = os.path.join(REL, "scripts", "textures", NAME + ".png")
    tr = gfx_ini_value("TextureReplace")
    if on("squid_head", False):
        same = os.path.exists(built) and np.array_equal(np.asarray(Image.open(built).convert("RGBA")), np.asarray(Image.open(p).convert("RGBA")))
        check("release (squid_head = yes): scripts/textures/%s.png is the picture" % NAME, same, "(%s)" % built)
        check("release: c47gfx.ini TextureReplace=1", tr == "1", "(%s)" % tr)
    else:
        check("release (squid_head = no): no blue head in scripts/textures", not is_blue_head(built, c), "(%s)" % ("present" if os.path.exists(built) else "missing"))
        want = "1" if on("hd_textures", False) else "0"
        check("release: c47gfx.ini TextureReplace = hd_textures (%s)" % want, tr == want, "(%s)" % tr)

def live():
    import headless
    from gfx_common import start_early, SCRIPTS, baseline_ini
    plug = os.path.join(OUT, "c47gfx.asi")            # only a key for plugin_call (start_early maps it to the install's copy)
    log = os.path.join(SCRIPTS, "c47gfx_textures.log")
    with baseline_ini():
        if os.path.exists(log): os.remove(log)
        if not STOCK: os.environ["C47GFX_TEXREP"] = TEX
        os.environ["C47GFX_TEXLOG"] = "1"
        try: g = start_early(LEVEL, plug, False, lock=True, cmds=["god 1"], timeout=240)
        finally: os.environ.pop("C47GFX_TEXREP", None); os.environ.pop("C47GFX_TEXLOG", None)
        try:
            g.step(40)
            info = [g.plugin_call(plug, "c47gfx_texrep", (i,)) for i in range(4)]
            alive = g.alive()
        finally:
            g.close()
    lines = open(log, errors="replace").read().splitlines() if os.path.exists(log) else []
    head = [l for l in lines if l.startswith(("replaced", "wreplaced")) and NAME.lower() in l.lower()]
    seen = [l for l in lines if NAME.lower() in l.lower()]
    print("texrep: hooked %d, names seen %d, replaced %d, unusable %d; log lines naming %s: %s" % (info[0], info[1], info[2], info[3], NAME, seen[:4]))
    check("the hook replaced a texture", info[0] == 1 and info[2] >= 1 and info[3] == 0)
    check("the log says %s was replaced" % NAME, head, "(%d lines)" % len(head))
    check("game alive", alive)
    shutil.rmtree(os.path.join(TEX, "cache"), ignore_errors=True)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    static()
    if not STATIC_ONLY: live()
    print("%s%s" % ("PASS" if ok else "FAIL", " (static only)" if STATIC_ONLY else ""))
    sys.exit(0 if ok else 1)
