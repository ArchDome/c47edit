"""Automated headless test (WRITTEN, NOT RUN: no game slots yet): c47gfx rasteriser table wrappers (rast.rs) - P0 probe, P1 character light.

Lockstep C1_2 (640x480):
  A) env C47GFX_RASTPROBE=1: the wrappers get installed (status bits == 15), polygons are counted for the textured / lightmapped keys, and
     the vertex-colour keys have colours inside 0..1 -> proves the table layout, the fastcall wrapper ABI and that the game still draws.
  B) env C47GFX_CHARLIGHT=2 (bright preset) vs plain: the frame changes (mean |diff| > 0.3), remapped polygons > 0 (c47gfx_rast(902)), the game
     is alive and the picture is not black; with C47GFX_CHARLIGHT=0 the frame equals the plain one (mean |diff| < 1).
  C) [Light] ShadowVolume in c47gfx.ini (gfx-fix 2026-12-22, bughunt-gfx #8: the key was never read, only env C47GFX_STENCIL
     worked): c47gfx from its own folder with an ini, the stencil mode it set up (c47gfx_stencil(0)): the test install's
     shipped c47gfx.ini -> 0 (the default stays off); ShadowVolume=1 -> 1; ShadowVolume=1 with env C47GFX_STENCIL=0 -> 0
     (the env still overrides).
Shots: test-results/rast/*.png. `--stock`: no plugin (expected to FAIL).
"""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from gfx_common import GFX
from post_common import lum

RUN_ALONE = False
OUT = os.path.join(TOOLS, "test-results", "rast")
LEVEL = "C1_HongKong/C1_2.zip"
CHARLIGHT = "2"                 # the character-light preset of the "light" game (env C47GFX_CHARLIGHT)
MUTATE = [("const", "CHARLIGHT", "0")]   # tests/mutate.py (audit batch 9; an env sabotage is popped by run(), lesson 2)

def run(env, tag, stock):
    for k, v in env.items(): os.environ[k] = v
    try: g = headless.Game(LEVEL, lock=True, cmds=["god 1"], plugins=[] if stock else [GFX], timeout=240)
    finally:
        for k in env: os.environ.pop(k, None)
    try:
        g.step(60)
        p = os.path.join(OUT, tag + ".png"); g.shot(p)
        call = (lambda i: g.plugin_call(GFX, "c47gfx_rast", (i,))) if not stock else (lambda i: 0)
        info = dict(status=call(904), remapped=call(902), polys=sum(call(k) for k in range(79)),
                    colour_ok=all(call(300 + k) <= 1500 for k in range(79) if call(500 + k) & 0x100 and call(500 + k) & 0x8 == 0))
        return np.asarray(Image.open(p).convert("RGB")).astype(np.float32), info, g.alive()
    finally:
        g.close()

def shadow_mode(ini_text, env, tag):
    """c47gfx from its own folder with this c47gfx.ini: the stencil shadow mode it set up (rast.rs setup -> stencil.rs)."""
    import shutil
    d = os.path.join(OUT, "ini_" + tag); os.makedirs(d, exist_ok=True)
    asi = os.path.join(d, "c47gfx.asi"); shutil.copy2(GFX, asi)
    with open(os.path.join(d, "c47gfx.ini"), "w", newline="") as f: f.write(ini_text)
    for k, v in env.items(): os.environ[k] = v
    try: g = headless.Game(LEVEL, lock=True, cmds=["god 1"], plugins=[asi], timeout=240)
    finally:
        for k in env: os.environ.pop(k, None)
    try:
        g.step(10)
        return g.plugin_call(asi, "c47gfx_stencil", (0,))
    finally:
        g.close()

def main():
    stock = "--stock" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    plain, ip, a1 = run({"C47GFX_POST": "0"}, "plain", stock)
    probe, ipr, a2 = run({"C47GFX_RASTPROBE": "1"}, "probe", stock)
    light, il, a3 = run({"C47GFX_CHARLIGHT": CHARLIGHT}, "light", stock)
    off, io, a4 = run({"C47GFX_CHARLIGHT": "0"}, "off", stock)
    if stock: print("stock: no plugin"); print("FAIL"); sys.exit(1)
    d_probe = float(np.abs(probe - plain).mean()); d_light = float(np.abs(light - plain).mean()); d_off = float(np.abs(off - plain).mean())
    print("probe: status %d, polygons %d, colours in range %s, frame diff %.2f; charlight: remapped %d, diff %.2f, lum %.1f; off diff %.2f; alive %s"
          % (ipr["status"], ipr["polys"], ipr["colour_ok"], d_probe, il["remapped"], d_light, lum(light).mean(), d_off, a1 and a2 and a3 and a4))
    ok = (ipr["status"] & 15) == 15 and ipr["polys"] > 100 and ipr["colour_ok"] and d_probe < 1.0 and il["remapped"] > 0 and d_light > 0.3 \
         and lum(light).mean() > 15 and d_off < 1.0 and a1 and a2 and a3 and a4
    shipped = open(os.path.join(headless.GAME, "scripts", "c47gfx.ini"), newline="").read()
    sv = [l.strip() for l in shipped.splitlines() if l.strip().lower().startswith("shadowvolume=")]
    m_ship = shadow_mode(shipped, {}, "shipped")
    m_on = shadow_mode("[Light]\nShadowVolume=1\nShadowVolumeAlpha=30\n", {}, "on")
    m_env = shadow_mode("[Light]\nShadowVolume=1\n", {"C47GFX_STENCIL": "0"}, "env0")
    print("C: stencil mode with the shipped ini (%s) %d, ShadowVolume=1 %d, ShadowVolume=1 + env C47GFX_STENCIL=0 %d" % (", ".join(sv), m_ship, m_on, m_env))
    ok = ok and m_ship == 0 and m_on == 1 and m_env == 0
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
