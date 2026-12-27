"""Automated headless test (playtest 032 + 034): the jungle's distance fog follows the colour grade, and the grade goes
past 100 %.

Owner 032: "the draw distance fog: in the jungle levels the fog is a white color, but I think it should be green" and
"crank [the grade] up in game more than 100 %". Owner 034: "Distant fog might be a little too green, it might be nice if
as I adjust the color grade the fog color shifts too."

The fog colour is the level's ZDEF scene value CameraBackColor (tools/rr_fog_colour.py; build_mod switch fog_colours),
which the engine copies onto the gameplay camera (+0x18e) every frame; BeginView hands it to glFog per view. Since 034
c47gfx (post.rs fog_follow) writes stock + FOG_SHIFT[chapter] x GradeStrength/100 there just before BeginView reads it.
  1. static: the test install's levels carry the table's colours (C2_1 black) and every other level the clean install's
     (C4_1..C4_3 stock (36, 42, 28) since 034; 032 baked (46, 82, 40) in).
  2. C4_1 (1280x720 + widescreen fix, muted, lockstep, `god 1` + `invisible 1`), c47menu + c47gfx with [Post] Preset=1
     (the chapter's LUT, mod/assets/grades/c4.bmp), once the intro is over and 47 walks: c47menu fed chapter 4 to c47gfx;
     fog_follow saw the gameplay camera with the stock colour (c47gfx_post_count 14).
  3. Same frozen instant, GradeStrength 0 / 100 / 200 (c47gfx_post_param 0), each with FogFollowsGrade on and off
     (param 12): the colour fog_follow writes (count 15) is none (stock) at 0 % and with the switch off, stock + shift at
     100 %, + 2 x shift at 200 %; in the far-fog area of the frame (FOG_BOX: deep forest at the start spot) the median G - R with the fog
     following minus without it grows: > FOG_D100 at 100 %, and at 200 % > 1.5 x the 100 % gain (the fog alone, the grade
     is the same in both shots). The grade itself: the mean change from the 0 % frame at 200 % is over 1.6x the one at
     100 % (the shader extrapolates mix(c, lut(c), k)); c47menu's F8 (c47menu_grade 2) steps 100 -> 200 and no further.
  4. golden pictures (tools/re/golden.py): the first shot (grade 0 %) still shows the scene FOG_BOX was placed on - the
     whole frame and FOG_BOX itself, so a moved camera / FOV fails here with a diff picture instead of a box on a trunk
     (2026-12-21: the System.dll gate moved the frame and the old box quietly measured a near trunk) - and the 200 %
     frame with the fog following looks like its blessed golden. Bless once per machine: this test with --bless.
Shots: test-results/fog_grade/C4_1_grade{0,100,200}[_nofog].png.
`--stock`: FogFollowsGrade=0 in the ini and the strength capped at 100 as before (expected FAIL).
exit 0 = pass
"""
import os, shutil, struct, sys, time
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import gfx_common as G
import c47spk as S
import rr_fog_colour as R
from test_draw_distance import find_cam

RUN_ALONE = False
STOCK = "--stock" in sys.argv   # FogFollowsGrade=0 and the old 100 % cap; a const sabotage (expected FAIL). An ini
                                # FogFollowsGrade=0 alone is no sabotage: the test sets the switch at run time (post_param 12)
import golden
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)
OUT = os.path.join(TOOLS, "test-results", "fog_grade")
PLUG = os.path.join(OUT, "plugin")
FRESH = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")
LEVEL = "C4_ColombianRainForest/C4_1.zip"
GRADES = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "grades")
FOG_BOX = (950, 150, 1070, 350)      # x0, y0, x1, y1 in the 1280x720 frame: the misty deep forest between the two trunks right of 47
# (moved 2026-12-21, batch 4 audit: since the headless System.dll gate (376ec72) the start is deterministic and the frame
#  differs - the old box (1060, 230, 1200, 400) now lies on a near trunk: +2 / +2, FAIL on PC and laptop; with the
#  pre-gate headless.py it still gave +12 / +26. The new box: +10 / +17 at 100 / 200 %; the limits are unchanged)
FOG_D100 = 2                         # median G - R gain from the fog following the grade at 100 % (shift +18 G-R in the fog colour)

def load(p): return np.asarray(Image.open(p).convert("RGB")).astype(np.int16)

def static_check():
    ok = True
    for d in sorted(os.listdir(headless.GAME)):
        p = os.path.join(headless.GAME, d)
        if not (os.path.isdir(p) and d[:1] == "C" and d[1:2].isdigit()): continue
        for f in sorted(os.listdir(p)):
            if len(f) != 8 or not f.endswith(".zip"): continue          # C4_1.zip, not the _Pre / _Laptop scenes
            tag = f[:4]
            built = R.get(S.Level(os.path.join(p, f)))
            stock = R.get(S.Level(os.path.join(FRESH, d, f)))
            want = R.COLOURS.get(tag, stock)
            good = built == (tuple(want) if want else None)
            if tag in R.COLOURS or not good: print("  %s fog colour %s (clean install %s): %s" % (tag, built, stock, "ok" if good else "BAD"))
            ok &= good
    return ok

def packed(c): return c[0] << 16 | c[1] << 8 | c[2]

def shifted(k):
    return packed(tuple(max(0, min(255, int(st + sh * k / 100.0 + 0.5))) for st, sh in zip(R.JUNGLE_STOCK, R.JUNGLE_SHIFT)))

def main():
    stock = STOCK
    os.makedirs(PLUG, exist_ok=True)
    res = {"built levels carry the table's fog colours": static_check()}
    for n in ("c47menu.asi", "c47gfx.asi"): shutil.copy2(os.path.join(G.PLUGINS, n), os.path.join(PLUG, n))
    open(os.path.join(PLUG, "c47menu.ini"), "w").write("[Menu]\nGradeToggleKey=118\nGradeStrengthKey=119\n")
    # the chapter LUTs as build_mod ships them (scripts\grades\c<ch>.bmp + LutFile<ch>): without them the chapter mode
    # falls back to the built-in tones(ch), which darken this frame instead of tinting it
    gd = os.path.join(PLUG, "grades"); shutil.rmtree(gd, ignore_errors=True); shutil.copytree(GRADES, gd)
    luts = "".join("LutFile%d=grades\\c%d.bmp\n" % (c, c) for c in range(1, 6) if os.path.exists(os.path.join(gd, "c%d.bmp" % c)))
    open(os.path.join(PLUG, "c47gfx.ini"), "w").write("[Post]\nPreset=1\nVignette=0\nSharpen=0\nAntialias=0\nFogFollowsGrade=%d\n"
                                                       % (0 if stock else 1) + luts)
    asi, gfx = os.path.join(PLUG, "c47menu.asi"), os.path.join(PLUG, "c47gfx.asi")
    os.environ["C47_WIDE"] = "1"
    g = headless.Game(LEVEL, lock=True, cmds=["god 1", "invisible 1"], plugins=[asi, gfx], timeout=240)
    try:
        g.step(60)
        for _ in range(40):                                       # C4_1's intro (~30 s): until 47 walks
            g._hero = 0
            try: p0 = np.array(g.hero_pos()); g.hold("forward", 0.6); g.step(5); p1 = np.array(g.hero_pos())
            except Exception: p0 = p1 = np.zeros(3)
            if np.linalg.norm((p1 - p0)[[0, 2]]) > 5: break
            g.advance(2.0)
        g.advance(1.0)
        cam = find_cam(g)
        call = lambda *a: g.plugin_call(gfx, a[0], a[1:])
        # c47menu feeds the chapter from its worker thread on a REAL-time tick and a lockstep advance runs faster than
        # that: wait (<= 3 s wall) until it arrived. Without this 3 of 7 runs on 2026-12-21 read chapter 0 (alone and
        # under load) and the 0 % frame was the un-graded one (golden "scene": 61.7 % changed). Wall clock only, no
        # frames: stepping while waiting moved the scene by a run-dependent number of frames (golden 20-39 % changed)
        t_end = time.time() + 3.0
        while call("c47gfx_post_count", 11) != 4 and time.time() < t_end:
            time.sleep(0.05)
        lm, ch = call("c47gfx_post_count", 10), call("c47gfx_post_count", 11)
        print("  c47gfx chapter grade mode %d, chapter %d (c47menu feeds it)" % (lm, ch))
        res["c47menu fed chapter 4 to the grade"] = lm == 1 and ch == 4
        st, seen = call("c47gfx_post_count", 14), call("c47gfx_post_count", 16)
        print("  fog_follow: %d 3D views seen, camera's own colour %06x (stock %06x); gameplay camera %x"
              % (seen, st, packed(R.JUNGLE_STOCK), cam or 0))
        res["fog_follow sees the camera's stock fog colour"] = seen > 0 and st == packed(R.JUNGLE_STOCK)
        imgs, cols = {}, {}
        for k in (0, 100, 200):
            for fol in (1, 0):
                kk = min(k, 100) if stock else k                  # the old cap
                call("c47gfx_post_param", 0, kk); call("c47gfx_post_param", 12, 0 if stock else fol)
                p = os.path.join(OUT, "C4_1_grade%d%s.png" % (k, "" if fol else "_nofog"))
                g.shot(p); imgs[(k, fol)] = load(p)
                wrote = call("c47gfx_post_count", 15)
                # (the camera's +0x18e itself is no witness: between frames the engine has copied its stock colour back)
                cols[(k, fol)] = (wrote if wrote != 0xffffffff else None, 0)
        x0, y0, x1, y1 = FOG_BOX
        h, w = imgs[(0, 1)].shape[:2]
        box = (x0 / w, y0 / h, x1 / w, y1 / h)
        res["frame matches its golden (FOG_BOX still on the far fog)"] = all([
            golden.check("fog_grade", "scene", imgs[(0, 1)]),
            golden.check("fog_grade", "fog_box", imgs[(0, 1)], region=box, tile=20)])
        res["200 % + fog follow matches its golden"] = bool(golden.check("fog_grade", "grade200", imgs[(200, 1)]))
        def gr(a):
            b = a[y0:y1, x0:x1].reshape(-1, 3); return float(np.median(b[:, 1] - b[:, 0]))
        ok_cols = True
        for k in (0, 100, 200):
            want = shifted(k) if k else packed(R.JUNGLE_STOCK)
            w, c = cols[(k, 1)]; wn, cn = cols[(k, 0)]
            good = (w == want or (w is None and want == packed(R.JUNGLE_STOCK))) and wn is None
            print("  grade %3d %%: fog colour written %s (want %06x); fog-follow off: %s  %s"
                  % (k, "%06x" % w if w is not None else "none", want, "%06x" % wn if wn is not None else "none",
                     "ok" if good else "BAD"))
            ok_cols &= good
        res["fog colour = stock + shift x strength"] = ok_cols
        g1, g2 = gr(imgs[(100, 1)]) - gr(imgs[(100, 0)]), gr(imgs[(200, 1)]) - gr(imgs[(200, 0)])
        print("  far fog area median G-R, follow minus off: 100 %% %+.1f, 200 %% %+.1f (need > %d and > 1.5x)"
              % (g1, g2, FOG_D100))
        res["far fog greener with the grade"] = g1 > FOG_D100 and g2 > 1.5 * g1
        a0, a100, a200 = imgs[(0, 0)], imgs[(100, 0)], imgs[(200, 0)]
        d100, d200 = float(np.abs(a100 - a0).mean()), float(np.abs(a200 - a0).mean())
        print("  grade change from off: 100 %% -> %.2f, 200 %% -> %.2f (x%.2f, need > 1.6)" % (d100, d200, d200 / max(d100, 1e-6)))
        res["200 % grades more than 100 %"] = d100 > 1.0 and d200 > 1.6 * d100
        call("c47gfx_post_param", 0, 100)
        ks = [g.plugin_call(asi, "c47menu_grade", (2,)) >> 8 & 0xff for _ in range(12)]
        print("  F8 x12 from 100: %s" % ks)
        res["F8 steps up to 200"] = ks[9] == 200 and ks[-1] == 200 and ks[0] == 110
    finally:
        g.close()
    for k, v in res.items(): print("  %-45s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
