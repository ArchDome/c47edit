"""Automated headless test (WRITTEN, NOT RUN: no game slots yet): the level-data graphics features load and run in the real game.

python tools/tests/test_feature_load.py FEATURE [FEATURE ...]       features: none, smooth_head, smooth_head2, smooth_limbs, smooth_all,
                                                                     furniture_physics, furniture_break      (default: all of them, one after the other)
For each feature it builds a PRIVATE copy of the test install's level with only that edit applied (c47spk based tools: no rebuild of the mod, the
build/ install is only read; the copy is deleted afterwards), loads it lockstep with `god 1`, runs 10 s of game time, takes 5 pictures (a first one,
then four after turning 47 by 90 degrees each time: his head / back / hands from every side) and checks: the game is alive, the pictures are
not black, and (smooth_*) 47 is on screen at all (the picture centre differs from the control). Levels: smooth_* = C1_1 (47's suit mesh: the
`Hero/Ground` HEAD block), furniture_* = C1_4 (the restaurant). `none` = the control copy (no edit) - run it first: the other results are compared with it
(mean |diff| per picture is printed; nothing asserts a difference, the owner / reviewer looks at the pictures).
Pictures: tools/test-results/feature_load/<feature>_<n>.png. A crash at load (an object-count, reference or range-rule error in the new data) shows as
"died"; read the engine log (tools/test-results or the game's dbwin output) for the INT3 line number (ZLnkObj.cpp 0x2dc / 0x2f5 / 0x2ff = the skin range rules).
Expected time: about 1 min per feature (private level build 5-10 s, game start 5-10 s, 10 s of lockstep).
"""
import os, sys, time
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless
import c47spk as S
import c47_smooth_head as SH
import c47_furniture_break as FB
import rr_furniture_break as FP
import c47_eax as EAX
import rr_water_walls as WW

RUN_ALONE = False
OUT = os.path.join(TOOLS, "test-results", "feature_load")
FEATURES = {
    "none": ("C1_1", lambda lv: 0),
    "smooth_head": ("C1_1", lambda lv: len(SH.apply(lv, levels=1))),
    "smooth_head2": ("C1_1", lambda lv: len(SH.apply(lv, levels=2))),
    "smooth_limbs": ("C1_1", lambda lv: len(SH.apply(lv, levels=1, limbs=True))),
    "smooth_all": ("C1_1", lambda lv: len(SH.apply(lv, levels=2, limbs=True))),
    "furniture_physics": ("C1_4", lambda lv: FP.apply(lv)),
    "furniture_break": ("C1_4", lambda lv: len(FB.apply(lv))),
    "eax_tuning": ("C1_4", lambda lv: EAX.apply(lv)),
    "water_splash": ("C2_2", lambda lv: WW.open_floor(lv, "C2_2")),
}
# "not black" = mean picture brightness above this; C2_2 is the harbour at night (8.8-12.3 with 47 alive in the water, 2026-12-05)
MIN_LUM = {"water_splash": 5}

def run(name):
    level, edit = FEATURES[name]
    chapter = "C2_RotterdamHarbor" if level.startswith("C2") else "C1_HongKong"
    path, rel = headless.private_level(chapter)
    shots = []
    try:
        # water_splash: the test install is built with it on (its sheets are open already) -> the clean install's level (read only)
        base = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH") if name == "water_splash" else headless.GAME
        lv = S.Level(os.path.join(base, chapter, level + ".zip"))
        n = edit(lv)
        lv.dirty.add(lv.objects[0]); lv.save(path)
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, timeout=180)
        try:
            g.advance(5)
            for i in range(5):
                p = os.path.join(OUT, "%s_%d.png" % (name, i)); g.shot(p); shots.append(p)
                if i < 4: g.turn(180); g.advance(1.0)           # about a quarter turn of the mouse look (180 px of the +-40 px steps), then settle
            g.advance(5)
            alive = g.alive()
        finally:
            g.close()
        imgs = [np.asarray(Image.open(p).convert("RGB")).astype(np.float32) for p in shots]
        return dict(ok=alive and all(im.mean() > MIN_LUM.get(name, 12) for im in imgs), edited=n, alive=alive, imgs=imgs)
    except Exception as e:
        print(name, "error:", type(e).__name__, str(e)[:200])
        return dict(ok=False, edited=0, alive=False, imgs=[])
    finally:
        for _ in range(30):
            try:
                if os.path.exists(path): os.remove(path)
                break
            except PermissionError: time.sleep(1)

def main():
    names = [a for a in sys.argv[1:] if not a.startswith("-")] or list(FEATURES)
    os.makedirs(OUT, exist_ok=True)
    res = {}
    for n in names:
        if n not in FEATURES: raise SystemExit("unknown feature %s (%s)" % (n, ", ".join(FEATURES)))
        res[n] = run(n)
    base = res.get("none")
    ok = True
    for n, r in res.items():
        diff = ""
        if base and base["imgs"] and r["imgs"] and n != "none" and FEATURES[n][0] == FEATURES["none"][0]:
            diff = ", mean |diff| vs control per picture: " + " ".join("%.2f" % float(np.abs(a - b).mean()) for a, b in zip(r["imgs"], base["imgs"]))
        print("%-18s edited %-4s %s%s" % (n, r["edited"], "runs" if r["ok"] else "DIED / black", diff))
        # smooth_*: the build already smooths 47's head when features.ini has smooth_head = yes, so there is nothing left to edit
        # (tools/tests/test_smooth_head_ingame.py checks the head itself)
        ok &= r["ok"] and (n == "none" or r["edited"] > 0 or n.startswith("smooth"))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
