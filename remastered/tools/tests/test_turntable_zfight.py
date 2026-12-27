"""Test (Q30, game-free, ~1-2 min of Blender): the load screen's Silverballer turntable has no z-fighting.

Playtest 041 (12:07): "the silver baller in the loading screen, the spinning one, appears to have shimmers and z-fighting".
The draw is exact (sw-gfx probe 12-22: every in-game frame of the curtain equals its .c47tt frame sampled like GL LINEAR,
mean error < 0.1 levels), so the fight was baked into the pre-rendered frames: "Silverballer Slide.glb" has faces lying
on other faces of the same mesh (the top of the slide) and Silverballer.glb's grip medallion has its emblem on its base;
the depth test picked a different face at each angle - a sliver along the slide flickered frame to frame.
Fix: tools/blender_turntable.py --dedupe (the smaller face of each overlapping same-facing pair is lifted 0.02 units).

How a fight is found: the camera is orthographic, so rendering the same frame from a different distance (--dist 20 and
23.7 model reaches) gives the same picture - except where two surfaces have (nearly) the same depth: there the winner
changes. Count the pixels that change (colour x alpha or alpha by > 30) over FRAMES.
  pass 1: with the shipped recipe (DEDUPE) at most MAX_FLIPS pixels change (no --dedupe: 130 over these 13 frames;
          with it: 0);
  pass 2: the shipped mod/assets/turntables/Silverballer.c47tt is that recipe: its FRAMES differ from the --dist 20
          render in at most MAX_SHIP_DIFF pixels (the 12-15 file, rendered without --dedupe: 954).
SKIP (NORUN) when Blender (J:\\GameDev\\Blender) or the owner's source models (source-art, main checkout only) are missing.
"""
import os, struct, subprocess, sys, shutil
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from turntable_pack import unpack_frame

RUN_ALONE = False
BLENDER = r"J:\GameDev\Blender\blender.exe"
DEDUPE = True                     # the recipe's --dedupe (MUTATE: off -> the fights come back)
MUTATE = [("const", "DEDUPE", False)]
FRAMES = "0,10,20,30,40,50,60,70,80,88,90,100,110"
MAX_FLIPS = 30
MAX_SHIP_DIFF = 150
OUT = os.path.join(TOOLS, "test-results", "turntable_zfight")
TT = os.path.join(ROOT, "mod", "assets", "turntables", "Silverballer.c47tt")
# the shipped recipe (commit 053bc12 + Q30)
RECIPE = ["--drop", "^Silencer$", "--align", "(?i)slide", "--frames", "120", "--mirror", "--size", "256"]

def source_models():
    for base in (ROOT, os.path.join(os.path.dirname(ROOT), "..", "C47"), r"J:\GameDev\C47"):
        d = os.path.join(base, "source-art", "HiRes", "Hardballer", "Final Silverballer")
        if os.path.exists(os.path.join(d, "Silverballer.glb")): return [os.path.join(d, "Silverballer.glb"), os.path.join(d, "Silverballer Slide.glb")]
    return None

def render(tag, dist, glbs):
    out = os.path.join(OUT, tag); shutil.rmtree(out, ignore_errors=True)
    cmd = [BLENDER, "-b", "--factory-startup", "-P", os.path.join(TOOLS, "blender_turntable.py"), "--", out] + glbs + RECIPE \
          + ["--dist", str(dist), "--only", FRAMES] + (["--dedupe"] if DEDUPE else [])
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=900)
    for l in r.stdout.splitlines():
        if l.startswith(("DEDUPE", "TURNTABLE")): print("  blender:", l)
    if r.returncode != 0: print(r.stdout[-2000:], r.stderr[-2000:]); raise RuntimeError("blender failed")
    return {int(i): np.asarray(Image.open(os.path.join(out, "frame_%03d.png" % int(i))).convert("RGBA")).astype(np.int32) for i in FRAMES.split(",")}

def visible(a):
    """What the curtain shows: colour x alpha, and alpha (turntable_pack zeroes the colour of fully transparent pixels)."""
    return np.concatenate([a[..., :3] * a[..., 3:4] // 255, a[..., 3:4]], axis=2)

def changed(a, b): return int((np.abs(visible(a) - visible(b)).max(axis=2) > 30).sum())

def main():
    glbs = source_models()
    if not os.path.exists(BLENDER) or not glbs:
        print("SKIP: no Blender (%s) or no source models (source-art)" % BLENDER); sys.exit(0)
    os.makedirs(OUT, exist_ok=True)
    near, far = render("dist20", 20, glbs), render("dist23", 23.7, glbs)
    flips = [changed(near[i], far[i]) for i in sorted(near)]
    print("depth fights (pixels that change with the camera distance) per frame %s: %s, total %d (limit %d)" % (FRAMES, flips, sum(flips), MAX_FLIPS))
    m = open(TT, "rb").read(); w, h, n = struct.unpack_from("<HHH", m, 4); o = 12; ship = {}
    for i in range(n):
        (L,) = struct.unpack_from("<I", m, o)
        if i in near: ship[i] = unpack_frame(m[o + 4:o + 4 + L], w, h).astype(np.int32)
        o += 4 + L
    sd = [changed(ship[i], near[i]) for i in sorted(near)]
    print("shipped %s vs the recipe's render: pixels differing per frame %s, total %d (limit %d)" % (os.path.basename(TT), sd, sum(sd), MAX_SHIP_DIFF))
    checks = {"no depth fights in the recipe's frames": sum(flips) <= MAX_FLIPS,
              "the shipped turntable is the recipe's render": sum(sd) <= MAX_SHIP_DIFF}
    for k, v in checks.items(): print("  %-45s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
