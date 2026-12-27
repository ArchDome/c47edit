"""Automated headless test (needs the install rebuilt: build_plugins.py + build_mod.py): c47gfx stencil shadow volumes (stencil.rs, P3 steps 1-3).

Lockstep C1_4 (47 stands on the pavement: a flat floor), c47gfx loaded by the install's ASI loader (gfx_common.start_early), env C47GFX_DEPTH=1
(24-bit depth + 8-bit stencil format). Four frozen frames: plain; wire (C47GFX_STENCIL=2: the captured triangles in white and their silhouette
volumes in red, drawn over the scene = the position space and the extrusion direction on screen); vol (C47GFX_STENCIL=1: z-pass stencil volumes
straight down, darkened 45 %); vol with the light along +y (C47GFX_STENCIL_DIR=1).
pass = the context has stencil bits (>= 8) in every run; wire / vol captured triangles (> 0) and silhouette quads (> 0); vol differs from plain
       (mean |diff| > 0.05) and is only DARKER (under 0.5 % of pixels brighter by > 3); the game is alive.
Pictures test-results/stencil/{plain,wire,vol,vol_up}.png (look at them: the red volumes must hang below 47 in wire; vol must show a dark patch on
the pavement under / beside him, not on his body only). Env C47_STENCIL_KEY=<decimal rasteriser key> restricts the capture to one key; C47_STENCIL_EXT=<n> sets the caster size limit (default 100 units); C47_STENCIL_MODES=wire,vol,vol_up picks runs.
"""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from gfx_common import GFX, start_early, baseline_ini

RUN_ALONE = True    # loads the install's plugins; with other games running the camera started turned (2026-12-14: 33 mean diff in parallel, 0.3 alone)
OUT = os.path.join(TOOLS, "test-results", "stencil" + ("_k" + os.environ["C47_STENCIL_KEY"] if os.environ.get("C47_STENCIL_KEY") else "") + ("_e" + os.environ["C47_STENCIL_EXT"] if os.environ.get("C47_STENCIL_EXT") else "") + ("_p" + os.environ["C47_STENCIL_PITCH"] if os.environ.get("C47_STENCIL_PITCH") else ""))
LEVEL = "C1_HongKong/C1_4.zip"
# tests/mutate.py: c47gfx comes in through the install's ASI loader (start_early) and the test sets C47GFX_STENCIL itself,
# so ini / no_plugin sabotages do not reach it (lesson 34). STENCIL False = every run with C47GFX_STENCIL=0 (stencil.rs:89 MODE 0).
STENCIL = True
MUTATE = [("const", "STENCIL", False)]

def feed_lights(g, n=40):
    """Give the plugin the casting lights of the level nearest to 47 (c47_lights.py; the engine's z is the level data's -z)."""
    import struct, math
    from c47_lights import lights
    h = g.hero_pos()
    ls = lights(os.path.join(headless.GAME, LEVEL.replace("/", os.sep)))
    ls = sorted(ls, key=lambda l: math.dist((l[0], l[1], -l[2]), h))[:n]
    for i, l in enumerate(ls):
        for k, v in enumerate((l[0], l[1], -l[2], l[3])): g.plugin_call(GFX, "c47gfx_stencil_set", (i * 4 + k, struct.unpack("<I", struct.pack("<f", v))[0]))
    g.plugin_call(GFX, "c47gfx_stencil_set", (100000, len(ls)))

def run(name, env):
    old = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try: g = start_early(LEVEL, GFX, False, lock=True, cmds=["god 1"], timeout=240)
    finally:
        for k, v in old.items():
            if v is None: os.environ.pop(k, None)
            else: os.environ[k] = v
    try:
        g.step(40)
        if name.startswith("lit"): feed_lights(g)
        if os.environ.get("C47_STENCIL_PITCH"): g.turn(0, int(os.environ["C47_STENCIL_PITCH"])); g.step(30)
        p = os.path.join(OUT, name + ".png"); g.shot(p)
        info = [g.plugin_call(GFX, "c47gfx_stencil", (i,)) for i in range(10)] if env else None
        return np.asarray(Image.open(p).convert("RGB")).astype(np.float32), info, g.alive()
    finally:
        g.close()

def main():
    os.makedirs(OUT, exist_ok=True)
    key = {"C47GFX_STENCIL_KEY": os.environ["C47_STENCIL_KEY"]} if os.environ.get("C47_STENCIL_KEY") else {}
    if os.environ.get("C47_STENCIL_EXT"): key["C47GFX_STENCIL_EXT"] = os.environ["C47_STENCIL_EXT"]
    plain, _, a0 = run("plain", {})
    res = {}
    only = os.environ.get("C47_STENCIL_MODES")
    for name, env in [x for x in (("wire", {"C47GFX_STENCIL": "2"}), ("vol", {"C47GFX_STENCIL": "1"}), ("vol_up", {"C47GFX_STENCIL": "1", "C47GFX_STENCIL_DIR": "1"}), ("lit", {"C47GFX_STENCIL": "1"}), ("lit_wire", {"C47GFX_STENCIL": "2"}), ("vol_d4", {"C47GFX_STENCIL": "1", "C47GFX_STENCIL_DIR": "4"}), ("vol_d5", {"C47GFX_STENCIL": "1", "C47GFX_STENCIL_DIR": "5"}), ("vol_d6", {"C47GFX_STENCIL": "1", "C47GFX_STENCIL_DIR": "6"}), ("vol_d7", {"C47GFX_STENCIL": "1", "C47GFX_STENCIL_DIR": "7"})) if not only or x[0] in only.split(",")]:
        env = dict(env, C47GFX_DEPTH="1", **key)
        if not STENCIL: env["C47GFX_STENCIL"] = "0"
        res[name] = run(name, env)
    ok = a0
    for name, (img, info, alive) in res.items():
        d = float(np.abs(img - plain).mean())
        lp = plain.mean(axis=2); li = img.mean(axis=2)
        brighter = float((li > lp + 3).mean())
        print("%-7s mode %d stencil bits %d frames %d tris %d quads %d batches %d dropped %d | mean diff %.2f, brighter px %.3f %%, alive %s segments %d lit %d"
              % (name, info[0], info[1], info[2], info[3], info[4], info[5], info[6], d, 100 * brighter, alive, info[8], info[9]))
        ok &= alive and info[1] >= 8 and info[3] > 0 and info[4] > 0
        if name.startswith(("vol", "lit")) and not name.endswith("wire"): ok &= d > 0.05 and brighter < 0.005
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    with baseline_ini():          # compare against the build's own c47gfx.ini, not what a previous run left in TEST
        main()
