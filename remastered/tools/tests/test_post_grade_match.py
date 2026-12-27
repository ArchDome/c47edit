"""Automated headless test: the per-chapter colour grade in the game matches the offline preview the owner picked from
(post.rs LutFile0..LutFile5 + LevelGrade, export c47gfx_post_lut; tools/grade/grade_lib.apply_lut; tasks/notes/color-grade.md).

One lockstep game per chapter (C1_2, C2_2, C3_1, C4_1, C5_2; 1280x720 + widescreen fix, muted, `god 1` + `invisible 1`),
c47gfx with every effect off (env C47GFX_POST=0), the frame once 47 can walk (intro cutscenes over), frozen:
  raw   = grade off;
  black = grade on with an all-black LUT (LutFile): what is left is the HUD, drawn after the pass (grade_lib.hud_mask);
  game  = the per-chapter mode as the ini runs it: c47gfx_preset(1) (LevelGrade on) then mask 1 (grade only), LutFile
          cleared, LutFile<ch> = mod/assets/grades/c<ch>.bmp, c47gfx_post_level(ch).
  offline = grade_lib.apply_lut(raw, that bmp, GradeStrength 100, HUD left alone).
pass (every chapter): over the FLAT non-HUD pixels (5x5 neighbourhood within 6 levels in every channel: the stock camera
     sway advances per drawn frame even at dt 0, so edges shift by a fraction of a pixel between shots; a colour mapping
     is per pixel, flat areas test it without that; and STILL: within 1 level between a raw shot before and one after
     the graded shot - water (C2_2) and the sky (C3_1) animate per drawn frame even at dt 0), mean |game - offline| < 0.6 and 99.5th percentile <= 3 levels, at
     least 2 % of the frame is flat, and the grade visibly changes the frame (mean |game - raw| > 2 over all non-HUD
     pixels; < 1 for an identity LUT, the "none" pick; a chapter without a file keeps the built-in tones and is skipped) - so a missing / wrong LUT file, the built-in tones or other maths would fail. (2026-12-06, C1_2: mean 0.25,
     99.5 % = 2 over 7 % of the frame; over every pixel the edges give mean 0.75, max 212.)
Shots: test-results/grade_match/<level>_{raw,game,offline}.png. `--stock`: no plugin (expected to FAIL).
Env C47_GRADE_ONLY=1,3 limits the chapters.
"""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "grade"))
import headless, grade_lib
from gfx_common import GFX

RUN_ALONE = False
OUT = os.path.join(TOOLS, "test-results", "grade_match")
GRADES = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "grades")
CHAPTER_LUT = True              # hand the chapter's LutFile<ch> to c47gfx (the picked grade)
MUTATE = [("const", "CHAPTER_LUT", False)]   # tests/mutate.py (audit batch 9): no LUT file -> the built-in tones
LEVELS = {1: "C1_HongKong/C1_2.zip", 2: "C2_RotterdamHarbor/C2_2.zip", 3: "C3_BudapestHotel/C3_1.zip",
          4: "C4_ColombianRainForest/C4_1.zip", 5: "C5_Sanitarium/C5_2.zip"}

def load(p): return np.asarray(Image.open(p).convert("RGB"))

def spread(a, r=2):
    """max - min over the (2r+1)^2 neighbourhood of each pixel."""
    p = np.pad(a, r, mode="edge"); h, w = a.shape
    st = np.stack([p[dy:dy + h, dx:dx + w] for dy in range(2 * r + 1) for dx in range(2 * r + 1)])
    return st.max(0) - st.min(0)

def lut_arg(g, path): return g.remote.alloc(path.encode("mbcs") + b"\0") if path else 0

def wait_control(g):
    """Until 47 walks (an intro cutscene: C3_1 limo, C4_1 ~30 s), then back where he was facing."""
    for _ in range(40):
        g._hero = 0
        try: p0 = np.array(g.hero_pos()); g.hold("forward", 0.4); g.step(5); p1 = np.array(g.hero_pos())
        except Exception: p0 = p1 = np.zeros(3)
        if np.linalg.norm((p1 - p0)[[0, 2]]) > 5: return True
        g.advance(2.0)
    return False

def chapter(ch, stock, black):
    lut_path = os.path.join(GRADES, "c%d.bmp" % ch)
    name = os.path.basename(LEVELS[ch])[:-4]
    if not stock: os.environ["C47GFX_POST"] = "0"
    os.environ["C47_WIDE"] = "1"
    try: g = headless.Game(LEVELS[ch], lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [GFX], timeout=240)
    finally: os.environ.pop("C47GFX_POST", None)     # C47_WIDE stays: shot() crops to the render size with it
    try:
        g.step(60)
        if not wait_control(g): print("  %s: 47 never got control" % name)
        g.step(20)
        p = lambda k: os.path.join(OUT, "%s%s_%s.png" % ("stock_" if stock else "", name, k))
        call = (lambda fn, *a: g.plugin_call(GFX, fn, a)) if not stock else (lambda fn, *a: 0)
        call("c47gfx_post_param", 12, 0)                # fog follows grade off: the offline LUT does not model the fog shift (035)
        call("c47gfx_post_set", 0); g.shot(p("raw"))
        call("c47gfx_post_lut", 6, lut_arg(g, black)); call("c47gfx_post_set", 1); g.shot(p("black"))
        call("c47gfx_preset", 1); call("c47gfx_post_set", 1); call("c47gfx_post_lut", 6, 0)
        if CHAPTER_LUT: call("c47gfx_post_lut", ch, lut_arg(g, lut_path))
        call("c47gfx_post_level", ch)
        g.shot(p("game"))                                # no step: shot() runs frames at dt 0 (game time stands still)
        call("c47gfx_post_set", 0); g.shot(p("raw2"))   # the raw frame again: what animated meanwhile (water, sky)
        lvl = call("c47gfx_post_count", 10); built = call("c47gfx_post_count", 12); flags = call("c47gfx_post")
    finally:
        g.close(); os.environ.pop("C47_WIDE", None)
    raw, game, raw2 = load(p("raw")), load(p("game")), load(p("raw2"))
    hud = grade_lib.hud_mask(raw, load(p("black")))
    off = grade_lib.apply_lut(raw, grade_lib.read_bmp(lut_path), 1.0, hud)
    Image.fromarray(off).save(p("offline"))
    r = raw.astype(int)
    still = np.abs(r - raw2.astype(int)).max(axis=-1) <= 1      # not animated between the shots
    flat = (spread(r.max(axis=-1)) <= 6) & (spread(r.min(axis=-1)) <= 6) & ~hud & still
    d = np.abs(game.astype(int) - off.astype(int)).max(axis=-1)[flat]
    ch_raw = float(np.abs(game.astype(int) - r)[~hud].mean())
    mean, p995 = (float(d.mean()), float(np.percentile(d, 99.5))) if d.size else (99.0, 99.0)
    ident = bool((grade_lib.read_bmp(lut_path) == grade_lib.lut_from_grade(None)).all())   # the "none" pick
    ok = flat.mean() >= 0.02 and mean < 0.6 and p995 <= 3   # mean cap 0.6: C5_2 sits at 0.50-0.52 with every pixel within 2 levels (rounding)
    ok = ok and (ch_raw < 1 if ident else ch_raw > 2)
    print("  chapter %d %-5s: flat + still %.1f %%, game vs offline mean %.3f, 99.5%% %.0f, max %d; grade vs raw %.2f; LevelGrade %d, LUT built for %d, "
          "LutFile loaded %d, HUD px %d -> %s" % (ch, name, 100 * flat.mean(), mean, p995, d.max() if d.size else -1, ch_raw, lvl, built, (flags >> 3) & 1,
                                                 int(hud.sum()), "ok" if ok else "FAIL"), flush=True)
    return ok

def main():
    stock = "--stock" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    black = os.path.join(OUT, "black_lut.bmp")
    grade_lib.write_bmp(black, np.zeros((grade_lib.N, grade_lib.N * grade_lib.N, 3), np.uint8))
    only = [int(x) for x in os.environ.get("C47_GRADE_ONLY", "").split(",") if x]
    res = []
    for ch in sorted(LEVELS):
        if only and ch not in only: continue
        if not os.path.exists(os.path.join(GRADES, "c%d.bmp" % ch)):         # "redo" / no pick: the built-in tones stay
            print("  chapter %d: no mod/assets/grades/c%d.bmp (built-in tones) - skipped" % (ch, ch)); continue
        try: res.append(chapter(ch, stock, black))
        except Exception as e: print("  chapter %d: %r" % (ch, e)); res.append(False)
    ok = bool(res) and all(res)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
