"""Automated headless test (playtest 032): the jungle's distance fog is green, and the colour grade goes past 100 %.

Owner: "I want the jungle levels to look more green ... the draw distance fog: in the jungle levels the fog is a white
color, but I think it should be green" and "crank [the grade] up in game more than 100 %".

The fog colour is the level's ZDEF scene value CameraBackColor (tools/rr_fog_colour.py; build_mod switch fog_colours).
  1. static: the test install's C4_1 / C4_2 / C4_3 carry rr_fog_colour.JUNGLE, C2_1 black, every other level the clean
     install's value (C1_2 unchanged etc.).
  2. C4_1 (1280x720 + widescreen fix, muted, lockstep, `god 1` + `invisible 1`), c47menu + c47gfx with [Post] Preset=1
     (the owner's preset: the chapter's LUT, mod/assets/grades/c4.bmp), once the intro is over and 47 walks: c47menu has fed
     chapter 4 to c47gfx (modern.rs; before 032 it never found C3 / C4 and the default tones ran), the gameplay camera (MouseConCam)
     holds the jungle colour at +0x18e, and the far-fog area of the frame (FOG_BOX: deep forest at the start spot, grade off)
     is green: median G - R and G - B over it above FOG_MIN. Stock (36, 42, 28) measured G-R 8, G-B 3 there.
  3. Same frozen instant, grade off / GradeStrength 100 / 200 (c47gfx_post_param 0): the mean change from the ungraded
     frame at 200 must be over 1.6x the one at 100 (the shader extrapolates mix(c, lut(c), k)); and c47menu's F8 action
     (c47menu_grade 2) steps the strength from 100 up to 200 and no further.
Shots: test-results/fog_grade/C4_1_{grade0,grade100,grade200}.png.
`--stock`: C4_1 swapped for one with the stock fog colour, and the strength capped at 100 as before (expected FAIL).
exit 0 = pass
"""
import os, shutil, struct, sys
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
OUT = os.path.join(TOOLS, "test-results", "fog_grade")
PLUG = os.path.join(OUT, "plugin")
FRESH = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")
LEVEL = "C4_ColombianRainForest/C4_1.zip"
GRADES = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "grades")
FOG_BOX = (1060, 230, 1200, 400)     # x0, y0, x1, y1 in the 1280x720 frame: the deep forest right of the start spot
FOG_MIN = 15                         # median G - R and G - B there (stock 8 / 3, jungle green ~25+)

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

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True)
    res = {}
    if not stock: res["built levels carry the table's fog colours"] = static_check()
    for n in ("c47menu.asi", "c47gfx.asi"): shutil.copy2(os.path.join(G.PLUGINS, n), os.path.join(PLUG, n))
    open(os.path.join(PLUG, "c47menu.ini"), "w").write("[Menu]\nGradeToggleKey=118\nGradeStrengthKey=119\n")
    # the chapter LUTs as build_mod ships them (scripts\grades\c<ch>.bmp + LutFile<ch>): without them the chapter mode
    # falls back to the built-in tones(ch), which darken this frame instead of tinting it
    gd = os.path.join(PLUG, "grades"); shutil.rmtree(gd, ignore_errors=True); shutil.copytree(GRADES, gd)
    luts = "".join("LutFile%d=grades\\c%d.bmp\n" % (c, c) for c in range(1, 6) if os.path.exists(os.path.join(gd, "c%d.bmp" % c)))
    open(os.path.join(PLUG, "c47gfx.ini"), "w").write("[Post]\nPreset=1\nVignette=0\nSharpen=0\nAntialias=0\n" + luts)
    asi, gfx = os.path.join(PLUG, "c47menu.asi"), os.path.join(PLUG, "c47gfx.asi")
    zp = os.path.join(headless.GAME, LEVEL); keep = zp + ".fogtest"
    if stock:                                                     # the same level with the clean install's fog colour
        shutil.copy2(zp, keep)
        lv = S.Level(keep); R.apply(lv, "C4_1", {"C4_1": R.get(S.Level(os.path.join(FRESH, LEVEL)))}); lv.save(zp)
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
        col = g.p.u32(cam + 0x18e) & 0xffffff if cam else 0
        want = R.JUNGLE[0] << 16 | R.JUNGLE[1] << 8 | R.JUNGLE[2]
        print("  C4_1 at %s: gameplay camera %x colour %06x (jungle %06x)" % (p1.round(), cam or 0, col, want))
        res["camera has the jungle fog colour"] = col == want

        lm, ch = g.plugin_call(gfx, "c47gfx_post_count", (10,)), g.plugin_call(gfx, "c47gfx_post_count", (11,))
        print("  c47gfx chapter grade mode %d, chapter %d (c47menu feeds it)" % (lm, ch))
        res["c47menu fed chapter 4 to the grade"] = lm == 1 and ch == 4
        def shot(k):
            if stock: k = min(k, 100)                             # the old cap
            g.plugin_call(gfx, "c47gfx_post_param", (0, k)); p = os.path.join(OUT, "C4_1_grade%d.png" % k)
            g.shot(p); return load(p)
        a0 = shot(0)
        x0, y0, x1, y1 = FOG_BOX; box = a0[y0:y1, x0:x1].reshape(-1, 3)
        gr, gb = float(np.median(box[:, 1] - box[:, 0])), float(np.median(box[:, 1] - box[:, 2]))
        print("  far fog area (grade off): mean RGB %s, median G-R %.1f, G-B %.1f (need > %d)" % (box.mean(0).round(1), gr, gb, FOG_MIN))
        res["distant fog is green"] = gr > FOG_MIN and gb > FOG_MIN
        a100, a200 = shot(100), shot(200)
        d100, d200 = float(np.abs(a100 - a0).mean()), float(np.abs(a200 - a0).mean())
        print("  grade change from off: 100 %% -> %.2f, 200 %% -> %.2f (x%.2f, need > 1.6)" % (d100, d200, d200 / max(d100, 1e-6)))
        res["200 % grades more than 100 %"] = d100 > 1.0 and d200 > 1.6 * d100
        g.plugin_call(gfx, "c47gfx_post_param", (0, 100))
        ks = [g.plugin_call(asi, "c47menu_grade", (2,)) >> 8 & 0xff for _ in range(12)]
        print("  F8 x12 from 100: %s" % ks)
        res["F8 steps up to 200"] = ks[9] == 200 and ks[-1] == 200 and ks[0] == 110
    finally:
        g.close()
        if stock and os.path.exists(keep): shutil.move(keep, zp)
    for k, v in res.items(): print("  %-45s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
