"""Before / after screenshot pairs for every opt-in graphics feature (for the owner's eyes; not a pass / fail test, exit 0 unless the baseline fails).

Lockstep C1_4 (the restaurant street, 640x480), c47gfx loaded by the install's ASI loader (gfx_common.start_early), the same frozen frame for each pair.
  * post effects: ONE game with every effect off, the masks switched live (c47gfx_post_set / _param / _preset), as post_common.shots does;
  * one game per hook feature (env switches: character light, MSAA, HD textures, texture filter for all textures, stencil shadow volumes).
Output tools/test-results/gfx_compare/: <feature>_before.png, <feature>_after.png, <feature>_pair.png (before | after | |diff| x4) and index.md
(mean |diff| per feature; "(no visible change)" below 0.05 means the feature did nothing in this scene).
Env C47_CMP_ONLY=a,b limits the features (names as in the table below).
"""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from gfx_common import GFX, start_early

RUN_ALONE = False
OUT = os.path.join(TOOLS, "test-results", "gfx_compare")
LEVEL = "C1_HongKong/C1_4.zip"
TEXDIR = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "textures")

POST = [("grade", 1, None, []), ("grain", 2, [(1, 60)], []), ("bloom", 4, [(2, 80)], []), ("fxaa", 8, None, []),
        ("ao", 16, [(8, 0)], []), ("sharpen", 0x20, [(6, 100)], []), ("vignette", 0x100, [(7, 60)], []),
        ("modern", 0, None, [("c47gfx_preset", (1,)), ("c47gfx_post_level", (1,))])]
# name, env (applied at game start), pitch of the camera (0 = none)
HOOKS = [("charlight_soft", {"C47GFX_CHARLIGHT": "1"}, 0), ("charlight_bright", {"C47GFX_CHARLIGHT": "2"}, 0),
         ("msaa4", {"C47GFX_MSAA": "4"}, 0), ("hd_textures", {"C47GFX_TEXREP": TEXDIR}, 0),
         ("texture_filter_all", {"C47GFX_FILTERALL": "1"}, 0),
         ("stencil_shadows", {"C47GFX_DEPTH": "1", "C47GFX_STENCIL": "1", "C47GFX_STENCIL_DIR": "5"}, 200)]

def load(p): return np.asarray(Image.open(p).convert("RGB")).astype(np.float32)

def game(env, **kw):
    old = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try: return start_early(LEVEL, GFX, False, lock=True, cmds=["god 1"], timeout=240, **kw)
    finally:
        for k, v in old.items():
            if v is None: os.environ.pop(k, None)
            else: os.environ[k] = v

def shot(g, name, pitch=0, steps=40):
    g.step(steps)
    if pitch: g.turn(0, pitch); g.step(30)
    p = os.path.join(OUT, name + ".png"); g.shot(p); return p

def pair(name, before, after, rows):
    a, b = load(before), load(after)
    d = np.clip(np.abs(a - b) * 4, 0, 255)
    Image.fromarray(np.concatenate([a, b, d], axis=1).astype(np.uint8)).save(os.path.join(OUT, name + "_pair.png"))
    m = float(np.abs(a - b).mean()); rows.append((name, m))
    print("%-20s mean |diff| %.2f%s" % (name, m, "" if m >= 0.05 else "  (no visible change)"))

def main():
    os.makedirs(OUT, exist_ok=True)
    only = [x for x in os.environ.get("C47_CMP_ONLY", "").split(",") if x]
    want = lambda n: not only or n in only
    rows = []
    g = game({"C47GFX_POST": "0"})
    try:
        g.step(20)
        base = os.path.join(OUT, "post_before.png"); g.shot(base)
        for name, mask, params, extra in POST:
            if not want(name): continue
            for i, v in params or (): g.plugin_call(GFX, "c47gfx_post_param", (i, v))
            g.plugin_call(GFX, "c47gfx_post_set", (mask,))
            for fn, args in extra: g.plugin_call(GFX, fn, args)
            p = os.path.join(OUT, name + "_after.png"); g.shot(p)
            q = os.path.join(OUT, name + "_before.png"); Image.open(base).save(q)
            pair(name, q, p, rows)
            if name == "modern": g.plugin_call(GFX, "c47gfx_preset", (0,)); g.plugin_call(GFX, "c47gfx_post_set", (0,))
    finally: g.close()
    cache = {}
    for name, env, pitch in HOOKS:
        if not want(name): continue
        if pitch not in cache:
            g = game({"C47GFX_DEPTH": "1"} if name == "stencil_shadows" else {})
            try: cache[pitch] = shot(g, "base_p%d" % pitch, pitch)
            finally: g.close()
        g = game(env)
        try: after = shot(g, name + "_after", pitch)
        finally: g.close()
        before = os.path.join(OUT, name + "_before.png"); Image.open(cache[pitch]).save(before)
        pair(name, before, after, rows)
    with open(os.path.join(OUT, "index.md"), "w") as f:
        f.write("# Graphics before / after (C1_4, frozen frame)\n\nOpen `<feature>_pair.png`: left before, middle after, right the difference x4.\n\n")
        for n, m in rows: f.write("- **%s**: mean |diff| %.2f%s\n" % (n, m, "" if m >= 0.05 else " (no visible change in this scene)"))

if __name__ == "__main__":
    main()
