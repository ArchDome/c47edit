"""Automated headless test: the post-processing pass (c47gfx post.rs: colour grading LUT + film grain) changes the
picture when switched on, and leaves the game alone by default.

c47gfx points the `call [glFinish]` of RenderOpenGL's present function (0xfb74902, operand 0xfb74904) at its pass;
the harness's SwapBuffers capture runs after it, so screenshots show the effect. Lockstep C1_2 (640x480).
  Run A (c47gfx.ini absent = all defaults): nothing patched (c47gfx_post() bit 0 clear) - "Original graphics".
  Run B (env C47GFX_POST=0: patched, effects off), screenshots of one frozen scene (shot() runs frames at dt 0):
    off -> ColorGrade -> FilmGrain -> off again (effects toggled with the export c47gfx_post_set).
  pass = A unpatched; B patched with the shader program built; the two "off" shots agree (mean |diff| < 1);
         grade: mean |diff| vs off > 4 and saturation (max-min) down >= 5 %, brightness within 20 %;
         grain: fine detail (mean |pixel - 3x3 mean| of luminance) up >= 30 %, mean brightness within 3 %.
Shots are kept in test-results/post_fx/ for the eye.
`--stock`: no plugin (expected to FAIL: nothing to switch on).
"""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from gfx_common import GFX

RUN_ALONE = False
OUT = os.path.join(TOOLS, "test-results", "post_fx")
LEVEL = "C1_HongKong/C1_2.zip"
GRADE, GRAIN = 1, 2             # the effect bits the test switches on (c47gfx_post_set)
MUTATE = [("const", "GRADE", 0), ("const", "GRAIN", 0)]   # tests/mutate.py (audit batch 9): that effect never drawn

def load(p): return np.asarray(Image.open(p).convert("RGB")).astype(np.float32)
def sat(a): return float((a.max(axis=2) - a.min(axis=2)).mean())
def lum(a): return a @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
def detail(a):
    l = lum(a); p = np.pad(l, 1, mode="edge")
    m = sum(p[1 + dy:1 + dy + l.shape[0], 1 + dx:1 + dx + l.shape[1]] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9
    return float(np.abs(l - m).mean())

def run_default():
    g = headless.Game(LEVEL, lock=True, cmds=["god 1"], plugins=[GFX])
    try:
        g.step(15)
        st = g.plugin_call(GFX, "c47gfx_post")
        print("defaults: c47gfx_post = 0x%x (patched %d, frames graded %d)" % (st, st & 1, (st >> 8) & 0xffffff))
        return (st >> 8) & 0xffffff == 0    # no effect drawn (the hook itself may be on: console text size, 3503e48)
    finally:
        g.close()

def run_fx(stock):
    if not stock: os.environ["C47GFX_POST"] = "0"
    try: g = headless.Game(LEVEL, lock=True, cmds=["god 1"], plugins=[] if stock else [GFX])
    finally: os.environ.pop("C47GFX_POST", None)
    os.makedirs(OUT, exist_ok=True)
    tag = "stock_" if stock else ""
    shots = {}
    try:
        g.step(20)
        st = 0
        if not stock:
            st = g.plugin_call(GFX, "c47gfx_post")
        for name, mask in (("off", 0), ("grade", GRADE), ("grain", GRAIN), ("off2", 0), ("grade_at_present", 0x80 | GRADE)):
            if not stock: g.plugin_call(GFX, "c47gfx_post_set", (mask,))
            p = os.path.join(OUT, tag + name + ".png"); g.shot(p); shots[name] = load(p)
        if not stock:
            st = g.plugin_call(GFX, "c47gfx_post")
            st |= min(g.plugin_call(GFX, "c47gfx_post_count", (2,)), 0xff) << 32     # frames graded before the HUD
        print("c47gfx_post = 0x%x: patched %d, program %s, frames drawn %d" % (
            st, st & 1, "built" if st & 2 else ("FAILED" if st & 4 else "not built"), (st >> 8) & 0xffffff))
        return st, shots
    finally:
        g.close()

def main():
    stock = "--stock" in sys.argv
    ok_default = True if stock else run_default()
    st, s = run_fx(stock)
    off, off2, gr, gn = s["off"], s["off2"], s["grade"], s["grain"]
    base = float(np.abs(off - off2).mean())
    d_grade = float(np.abs(gr - off).mean())
    sat_r = sat(gr) / max(sat(off), 1e-3)
    br_grade = lum(gr).mean() / max(lum(off).mean(), 1e-3)
    det_r = detail(gn) / max(detail(off), 1e-3)
    br_grain = lum(gn).mean() / max(lum(off).mean(), 1e-3)
    print("off vs off again: mean |diff| %.2f" % base)
    print("grade: mean |diff| %.2f, saturation x%.3f, brightness x%.3f" % (d_grade, sat_r, br_grade))
    print("grain: fine detail x%.3f, brightness x%.3f" % (det_r, br_grain))
    ok = (ok_default and (st & 3) == 3 and (stock or st & 16) and base < 1.0
          and d_grade > 4 and sat_r <= 0.95 and 0.8 <= br_grade <= 1.2
          and det_r >= 1.3 and 0.97 <= br_grain <= 1.03)
    # the HUD (health panel top left, weapon panel top right) is drawn after the pass: graded before the HUD it
    # stays (nearly) as it was, graded at present (the prototype) it changes like the scene
    gp = s["grade_at_present"]
    # (the panels are see-through, so only their green "ink" - text, frames, icons - is measured)
    def region(a, rects): return np.concatenate([a[y0:y1, x0:x1].reshape(-1, 3) for x0, y0, x1, y1 in rects])
    hud = [(10, 10, 112, 54), (464, 8, 632, 44)]; scene = [(140, 120, 500, 300)]
    o = region(off, hud); ink = (o[:, 1] > 110) & (o[:, 1] > o[:, 0] + 30)
    hud_pre = float(np.abs(region(gr, hud) - o)[ink].mean()) if ink.any() else 99.0
    hud_present = float(np.abs(region(gp, hud) - o)[ink].mean()) if ink.any() else 0.0
    sc_pre = float(np.abs(region(gr, scene) - region(off, scene)).mean())
    sc_present = float(np.abs(region(gp, scene) - region(off, scene)).mean())
    pre_frames = st >> 32
    print("HUD ink pixels %d: mean |diff| graded before the HUD %.2f, at present %.2f; scene %.2f / %.2f; frames before the HUD %d"
          % (int(ink.sum()), hud_pre, hud_present, sc_pre, sc_present, pre_frames))
    ok = ok and pre_frames > 0 and hud_pre < 0.35 * hud_present and abs(sc_pre - sc_present) < 0.5
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
