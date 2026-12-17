"""Automated headless test: the hand-made Beretta's slide is there before the first shot (owner playtest 017: "The
Beretta first drawn in first person has no slide until the first shot").

Cause (tasks/notes/fp-re.md, "Beretta slide"): the engine draws the separate <gun>_Slide object only once the gun has
fired; at rest the slide is part of the FRAME mesh (the stock frame carries it). The hand-made hi-res frame has none,
so nothing showed a slide until the first shot. Fix: c47_transplant(bake_slide=True) merges the donor's slide mesh into
the Beretta92 / Beretta92Silenced frames (c47_handmade_split and build_mod's pistol set).

1. data: in the built C1_2 (build\\Hitman Codename 47 TEST) every Items/Gun* Beretta frame mesh holds ALL its slide's
   vertices (same positions) and has frame + slide triangles;
2. game: C1_2, giveall, the Beretta 92SD drawn (3 x pagedown + click), F1 first person, a screenshot before any shot
   (test-results/fp_slide/before.png) and one after the first shot (after.png): the game runs and both are written.
   (A pixel comparison of the two is not reliable - the pose settles after a shot - so look at the pictures.)
"""
import ctypes, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import numpy as np
import c47spk as S, c47mesh as M, c47_transplant as TP

ROOT = os.path.dirname(TOOLS)
ASI = os.path.join(ROOT, "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results", "fp_slide")
RUN_ALONE = True        # mouse messages to the game window


def data_check():
    import headless
    lv = S.Level(os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip"))
    ok = True; n = 0
    for o in lv.objects:
        path = "/".join(o.path + [o.name])
        if o.name not in TP.BAKE_FRAMES or "Items/Gun" not in path or not M.has_mesh(lv, o): continue
        sl = [x for x in lv.objects if "/".join(x.path + [x.name]) == path + "_Slide"]
        if not sl: continue
        f, s = M.mesh_raw(lv, o), M.mesh_raw(lv, sl[0])
        fv = np.frombuffer(f["verts"], "<f4").reshape(-1, 3); sv = np.frombuffer(s["verts"], "<f4").reshape(-1, 3)
        have = {tuple(v) for v in fv.round(4)}
        missing = sum(1 for v in sv.round(4) if tuple(v) not in have)
        enough = f["p"][12] > s["p"][12] and f["p"][10] > s["p"][10]
        print("%s: frame %d verts / %d tris, slide %d / %d, slide verts missing from the frame: %d"
              % (o.name, f["p"][10], f["p"][12], s["p"][10], s["p"][12], missing))
        ok &= missing == 0 and enough; n += 1
    return ok and n >= 1


def game_check():
    import headless
    from headless import u32, wintypes
    os.makedirs(OUT, exist_ok=True)
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
    try:
        g.advance(2)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
        for _ in range(3): g.press("pagedown"); g.step(3)                 # giveall list: Beretta 92SD
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
        g.press("f1"); g.advance(2)
        g.shot(os.path.join(OUT, "before.png"))
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c)
        for _ in range(6): g.step(2)
        u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1.5)
        g.shot(os.path.join(OUT, "after.png"))
    finally:
        g.close()
    return os.path.exists(os.path.join(OUT, "before.png")) and os.path.exists(os.path.join(OUT, "after.png"))


def main():
    a = data_check(); b = game_check()
    print("data %s, game %s" % (a, b))
    ok = a and b
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
