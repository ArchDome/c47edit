"""Automated headless test: the colour grade's in-game debug keys (owner, playtest 021: "colour grade debug toggle
on/off in game + in-game intensity adjust"; c47menu modern.rs grade_key -> c47gfx c47gfx_post_grade).

C1_2 loaded directly, c47menu + c47gfx with [Post] ColorGrade=1 GradeStrength=100 (no other effect). Posted keys:
  1. F7         -> grade off (state bit 0 = 0), the frame changes; F7 again -> on, the frame is back;
  2. Shift+F8 x3 -> strength 70; F8 -> 80 (each press shows the state text: c47menu_toast frame count grows);
  3. Ctrl+F7    -> LevelGrade on (state bit 16), Ctrl+F7 again -> off; the grade itself stays on.
  4. Ctrl+F8 x4 -> the CRT experiment: presets 1, 2, 3, then off (c47gfx_post_crt_cycle); the frame with
     preset 2 differs from the one with it off; the grade strength is unchanged by Ctrl+F8.
`--stock` = without the c47gfx export (c47menu only): the keys do nothing and go on (expected FAIL).   exit 0 = pass
"""
import os, sys, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G
from PIL import Image

MUTATE = [("ini", "c47menu", "Menu", "GradeToggleKey", "0"), ("ini", "c47gfx", "Post", "ColorGrade", "0")]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True
OUT = os.path.join(TOOLS, "test-results", "grade_keys")
PLUG = os.path.join(OUT, "plugin")
headless.Game.KEYS.update({"f7": (0x76, 0x41), "f8": (0x77, 0x42)})


def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True)
    for n in ("c47menu.asi", "c47gfx.asi"): shutil.copy2(os.path.join(G.PLUGINS, n), os.path.join(PLUG, n))
    open(os.path.join(PLUG, "c47menu.ini"), "w").write("[Menu]\nGradeToggleKey=118\nGradeStrengthKey=119\n")
    open(os.path.join(PLUG, "c47gfx.ini"), "w").write("[Post]\nColorGrade=1\nGradeStrength=100\n")
    asi, gfx = os.path.join(PLUG, "c47menu.asi"), os.path.join(PLUG, "c47gfx.asi")
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[asi] if stock else [asi, gfx])
    res = {}
    try:
        def state():
            return 0 if stock else g.plugin_call(gfx, "c47gfx_post_grade", (0,))
        def shot(tag):
            p = os.path.join(OUT, tag + ".png"); g.shot(p)
            return np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)
        def show(tag):
            s = state(); print("  %-14s grade %s, strength %d %%, LevelGrade %d" % (tag, "on" if s & 1 else "off", s >> 8 & 0xff, s >> 16 & 1))
            return s
        g.advance(4.0)
        s0 = show("start")
        t0 = g.plugin_call(asi, "c47menu_toast", (0,))
        g.press("f7"); g.advance(0.5); s1 = show("F7"); shot("off_text")
        g.press("f7"); g.advance(2.5); s2 = show("F7 again")
        res["F7 off / on"] = s0 & 1 == 1 and s1 & 1 == 0 and s2 & 1 == 1
        # the picture: the same game instant (shots run frames with dt = 0) with the grade on, off, on again
        vis = True
        if not stock:
            a0 = shot("on"); quiet = float(np.abs(shot("on2") - a0).mean())
            g.plugin_call(gfx, "c47gfx_post_grade", (1,)); a1 = shot("off")
            g.plugin_call(gfx, "c47gfx_post_grade", (1,)); a2 = shot("on_again")
            d_off, d_back = float(np.abs(a1 - a0).mean()), float(np.abs(a2 - a0).mean())
            print("  frame change: grade off %.2f, back on %.2f (idle %.2f)" % (d_off, d_back, quiet))
            vis = d_off > quiet + 1.0 and d_back < quiet + 0.5
        res["grade visible on / off"] = vis
        g.key_down("run"); g.step(2)
        for _ in range(3): g.press("f8"); g.advance(0.3)
        g.key_up("run"); g.step(2)
        s3 = show("Shift+F8 x3"); shot("strength70")
        g.press("f8"); g.advance(0.3); s4 = show("F8")
        res["strength -30 / +10"] = (s3 >> 8 & 0xff) == 70 and (s4 >> 8 & 0xff) == 80
        g.key_down("ctrl"); g.step(2); g.press("f7"); g.advance(0.3); g.key_up("ctrl"); g.step(2); s5 = show("Ctrl+F7")
        g.key_down("ctrl"); g.step(2); g.press("f7"); g.advance(0.3); g.key_up("ctrl"); g.step(2); s6 = show("Ctrl+F7 again")
        res["Ctrl+F7 LevelGrade"] = (s5 >> 16 & 1) == 1 and (s6 >> 16 & 1) == 0 and s5 & 1 == 1 and s6 & 1 == 1
        crts = []
        for k in range(4):
            g.key_down("ctrl"); g.step(2); g.press("f8"); g.advance(0.3); g.key_up("ctrl"); g.step(2)
            crts.append(0 if stock else g.plugin_call(gfx, "c47gfx_post_crt_cycle", (0,)))
            if k == 1 and not stock: c_on = shot("crt_arcade")
        s7 = show("Ctrl+F8 x4")
        crt_vis = False
        if not stock:
            c_off = shot("crt_off"); crt_vis = float(np.abs(c_on - c_off).mean()) > 2.0 if c_on.shape == c_off.shape else True
        print("  Ctrl+F8 presets: %s (CRT frame visible: %s)" % (crts, crt_vis))
        res["Ctrl+F8 CRT cycle"] = crts == [1, 2, 3, 0] and crt_vis and (s7 >> 8 & 0xff) == (s6 >> 8 & 0xff)
        t1 = g.plugin_call(asi, "c47menu_toast", (0,))
        print("  text frames drawn: %d -> %d" % (t0, t1))
        res["state text shown"] = t1 > t0
        res["alive"] = g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("%-22s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
