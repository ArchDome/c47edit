"""Automated headless test: c47gfx texture replacement hook (texrep.rs, [Render] TextureReplace=1 / env C47GFX_TEXREP=<folder>).

Lockstep C1_4 (the restaurant: most of the owner's upscaled textures are C1_4's) with a copy of c47gfx in a temp folder
(so c47gfx_textures.log lands there), env C47GFX_TEXREP = the upscaled folder (tools/c47_textures.py output, mod/assets/textures;
falls back to the owner's source folder) and C47GFX_TEXLOG=1.
pass = the upload hook is installed (c47gfx_texrep(0)) and saw textures (1), replaced some (2 >= 5) with no unusable file;
       the log has `replaced` and `original` lines (names printed: shows the engine's name format);
       the picture is drawn (not black) and differs from the game without the hook (mean |diff| > 1.5, same frozen warm-up);
       the game is alive. `--stock`: no plugin (expected to FAIL).
"""
import os, shutil, sys, tempfile
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from gfx_common import GFX, start_early, SCRIPTS, baseline_ini

RUN_ALONE = False
OUT = os.path.join(TOOLS, "test-results", "texrep")
LEVEL = "C1_HongKong/C1_4.zip"
TEX = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "textures")
if not os.path.isdir(TEX): TEX = r"J:\GameDev\C47\source-art\textures\upscaled\C1_4"
# tests/mutate.py: c47gfx comes in through the install's ASI loader (start_early) and the test sets C47GFX_TEXREP itself
# (lesson 34; baseline_ini keeps [Render] TextureReplace=0). REPLACE False = the "replaced" game without C47GFX_TEXREP
# (texrep.rs:610): nothing replaced. Its --stock exits FAIL before the checks (lesson 24).
REPLACE = True
MUTATE = [("const", "REPLACE", False)]

def run(tex, plug, stock):
    if tex:
        if REPLACE: os.environ["C47GFX_TEXREP"] = tex
        os.environ["C47GFX_TEXLOG"] = "1"
    try: g = start_early(LEVEL, plug, stock, lock=True, cmds=["god 1"], timeout=240)
    finally: os.environ.pop("C47GFX_TEXREP", None); os.environ.pop("C47GFX_TEXLOG", None)
    try:
        g.step(40)
        p = os.path.join(OUT, ("replaced" if tex else "plain") + ".png"); g.shot(p)
        info = [g.plugin_call(plug, "c47gfx_texrep", (i,)) for i in range(8)] if (tex and not stock) else None
        return np.asarray(Image.open(p).convert("RGB")).astype(np.float32), info, g.alive()
    finally:
        g.close()

def main():
    stock = "--stock" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    # plug is only a key for plugin_call (start_early maps it to the loader's copy); the folder was the C: temp folder and was never
    # removed (lesson 20): now under test-results, removed at the end
    tmp = tempfile.mkdtemp(prefix="c47_texrep_", dir=OUT); plug = os.path.join(tmp, "c47gfx.asi")
    shutil.copy2(GFX, plug)
    with open(os.path.join(tmp, "c47gfx.ini"), "w") as f: f.write("[Render]\nTextureReplace=0\n")
    try:
        plain, _, _ = run(None, plug, stock)
        rep, info, alive = run(TEX, plug, stock)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if stock or info is None: print("stock: no hook"); print("FAIL"); sys.exit(1)
    log = os.path.join(SCRIPTS, "c47gfx_textures.log")
    lines = open(log, errors="replace").read().splitlines() if os.path.exists(log) else []
    nrep = sum(l.startswith(("replaced", "wreplaced")) for l in lines); norig = sum(l.startswith(("original", "woriginal")) for l in lines)
    diff = float(np.abs(rep - plain).mean()); lum = float(rep.mean())
    print("hooked %d, names seen %d, replaced %d, unusable %d; log: %d replaced / %d original lines; mean |diff| %.2f, luminance %.1f, alive %s"
          % (info[0], info[1], info[2], info[3], nrep, norig, diff, lum, alive))
    for l in [x for x in lines if x.startswith(("replaced", "wreplaced"))][:6] + [x for x in lines if x.startswith("original")][:6]: print("  " + l)
    print("filtered %d, max anisotropy %d" % (info[6], info[7]))
    ok = info[6] >= info[2] and info[0] == 1 and info[1] > 0 and info[2] >= 5 and info[3] == 0 and nrep > 0 and norig > 0 and lum > 15 and diff > 1.5 and alive
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    with baseline_ini():          # compare against the build's own c47gfx.ini, not what a previous run left in TEST
        main()
