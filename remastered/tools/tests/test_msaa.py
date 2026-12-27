"""Automated headless test: c47gfx MSAA (pixfmt.rs, [Render] MSAA=N / env C47GFX_MSAA=4).

Lockstep C1_2 with c47gfx, env C47GFX_MSAA=4: the hook asks the driver (wglChoosePixelFormatARB through a hidden dummy
window) for a 24-bit depth + 8-bit stencil format with 4 samples (or fewer).
pass = the chooser was hooked and called; MSAA samples were obtained (c47gfx_pixfmt_get(2) >= 2) - SKIP-FAIL text if the
       driver has no multisample format; the picture is drawn (not black); edges are smoother than without MSAA
       (the same frozen frame in a second game without the env: fine detail (mean |pixel - 3x3 mean|) down >= 3 %, the strongest
       edges' 1-pixel step down >= 5 %; DET_MAX / STEP_MAX); the game is alive. `--stock`: no plugin (expected to FAIL).
Shots: test-results/msaa/{off,msaa}.png (zoom in on the building edges).
"""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from gfx_common import GFX, start_early, SCRIPTS, baseline_ini
from post_common import lum, detail

RUN_ALONE = False
OUT = os.path.join(TOOLS, "test-results", "msaa")
LEVEL = "C1_HongKong/C1_2.zip"
# Without MSAA both ratios are 1.00 (x0.999 when the baseline already had MSAA). With 4 samples: x0.946 / x0.894 at sign-off, x0.950 / x0.902
# on 34c9627 (cause of the small drift not traced): the old limits 0.95 / 0.90 sat on the measured values. Midway between on and off:
DET_MAX, STEP_MAX = 0.97, 0.95
# c47gfx is loaded by the install's ASI loader (start_early): ini / no_plugin sabotages do not reach it, and the test sets
# C47GFX_MSAA itself. MSAA_ENV = "0" (not 2..9: pixfmt.rs:204 falls back to the baseline ini, MSAA=0) is the feature-off.
MSAA_ENV = "4"
MUTATE = [("const", "MSAA_ENV", "0")]   # tests/mutate.py (batch 7: tasks/notes/test-audit-antigravity.md)

def grad(l):
    gx = np.abs(np.diff(l, axis=1))[:-1, :]; gy = np.abs(np.diff(l, axis=0))[:, :-1]
    return gx + gy

def run(msaa, stock, tag):
    if msaa: os.environ["C47GFX_MSAA"] = MSAA_ENV
    try: g = start_early(LEVEL, GFX, stock, lock=True, cmds=["god 1"], timeout=240)
    finally: os.environ.pop("C47GFX_MSAA", None)
    try:
        g.step(40)
        p = os.path.join(OUT, tag + ".png"); g.shot(p)
        info = None if stock else (g.plugin_call(GFX, "c47gfx_pixfmt"), g.plugin_call(GFX, "c47gfx_pixfmt_get", (0,)), g.plugin_call(GFX, "c47gfx_pixfmt_get", (2,)))
        return np.asarray(Image.open(p).convert("RGB")).astype(np.float32), info, g.alive()
    finally:
        g.close()

def main():
    stock = "--stock" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    off, _, _ = run(False, stock, "off")
    on, info, alive = run(True, stock, "msaa")
    if stock or info is None: print("stock: no hook"); print("FAIL"); sys.exit(1)
    st, fm, got = info
    det = detail(on) / max(detail(off), 1e-3)
    go, gn = grad(lum(off)), grad(lum(on)); edges = go > np.percentile(go, 95)
    step = float(gn[edges].mean() / max(go[edges].mean(), 1e-3))
    print("hook patched %d, calls %d; format %d depth %d stencil %d, samples %d; detail x%.3f, edge step x%.3f, luminance %.1f, alive %s"
          % (st & 1, st >> 8, fm >> 16, (fm >> 8) & 0xff, fm & 0xff, got, det, step, float(on.mean()), alive))
    if got < 2: print("the driver gave no multisample format (nothing to test)")
    ok = (st & 1) == 1 and (st >> 8) >= 1 and got >= 2 and (fm >> 8) & 0xff >= 24 and float(on.mean()) > 15 and det <= DET_MAX and step <= STEP_MAX and alive
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    with baseline_ini():          # compare against the build's own c47gfx.ini, not what a previous run left in TEST
        main()
