"""Automated headless test: no horizontal bands from the ambient occlusion on flat ground (c47gfx post.rs FS_AO /
FS_AOBLUR), and no post pass on the main menu (c47gfx_post_menu, reported by c47menu modern.rs). Playtest 016.

Bands: the owner saw dark horizontal bands stacked across the whole screen, fixed on the screen (they slid over the
world as he looked from up to down), C1_4 street, Modern preset with AO on. Cause: the AO pass is half size, so each of
its pixel centres sat exactly on the border of two full-size depth texels; the nearest-filtered depth rounded to either
side by row (float error), so in some rows p and its neighbour were the same texel (slope 0 -> a wrong normal) and those
rows came out occluded: regular lines (AO buffer before the fix: row-profile std 4.05, max 18 levels; after: 0.27 / 1.0).
Lockstep C1_4 at 1280x720 (widescreen fix), c47gfx + c47menu, every effect off (env C47GFX_POST=0); 47 at the playtest
016 snapshot spot (outside the restaurant), first person, looking down at the flat pavement and the steps. Shots of one
frozen frame: off -> AO (mask 16) -> the AO buffer alone (0x50) -> off again -> Modern + AO + bloom with "no level"
reported (c47gfx_post_menu(1), the main-menu state) -> the same with the level back.
Banding = the std (and max) of a flat-ground region's row-mean profile minus its 15-row running mean (lower right of the
frame: pavement, no kerb, no steps).
pass = plumbing (patched, programs built, BeginView hooked, FBOs, pass before the HUD) and AO drawn;
       the two "off" shots agree (mean |diff| < 1);
       AO buffer banding std < 1.5 and max < 6 levels; with AO on, banding at most off x 1.15 + 0.1;
       AO still works: buffer >= 30 % near white, >= 3 % occluded (< 200) (the steps' contact shading);
       c47menu reports a level running (c47gfx_post_count(13) = 0);
       "no level": no pass ran (frame count unchanged) and the shot equals "off" (mean |diff| < 1); with the level back
       the pass runs again.
Shots: test-results/post_fx/aobands_{off,ao,aobuf,menu,level}.png.
`--stock`: no plugins (expected to FAIL).
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "grade"))
import headless
from headless import u32, wintypes, ctypes
from gfx_common import GFX
from post_common import OUT, load, lum, plumbing_ok
from capture_frames import place

RUN_ALONE = False
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
SPOT = (-446.4, -6.0, -77.8)                       # playtest 016 snapshots 004-008 (C1_4, first person)
MODERN = 1 | 8 | 0x20 | 0x100
AO = 16                                            # the AO bit the test switches on (c47gfx_post_set)
MUTATE = [("const", "AO", 0)]   # tests/mutate.py (audit batch 9): AO never drawn. The band fix itself has no switch

def banding(a):
    l = lum(a); h, w = l.shape
    r = l[int(0.45 * h):int(0.95 * h), int(0.72 * w):int(0.97 * w)].mean(1)
    k = 15; hp = (r - np.convolve(r, np.ones(k) / k, "same"))[k:-k]
    return float(hp.std()), float(np.abs(hp).max())

def main():
    stock = "--stock" in sys.argv
    if not stock: os.environ["C47GFX_POST"] = "0"
    os.environ["C47_WIDE"] = "1"                   # stays set until close: shot() crops to the render size with it
    try: g = headless.Game("C1_HongKong/C1_4.zip", lock=True, res="1280x720", cmds=["god 1", "invisible 1"],
                           plugins=[] if stock else [GFX, ASI])
    finally: os.environ.pop("C47GFX_POST", None)
    os.makedirs(OUT, exist_ok=True)
    ok = False; s = {}
    try:
        g.advance(3)
        place(g, SPOT); g.advance(1)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        g.press("f1"); g.advance(1)                                      # first person (c47menu)
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        for _ in range(12):                                              # look down (window messages, no real input)
            u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy + 30) << 16) | cx); g.step(2)
        g.step(5)
        if stock: print("no plugins: no AO, nothing to measure"); return
        call = lambda fn, *a: g.plugin_call(GFX, fn, a)
        def shot(name, mask):
            call("c47gfx_post_set", mask)
            p = os.path.join(OUT, "aobands_" + name + ".png"); g.shot(p); s[name] = load(p)
        shot("off", 0); shot("ao", AO); ao_ran = call("c47gfx_post_count", 5); shot("aobuf", AO | 0x40); shot("off2", 0)
        reported = call("c47gfx_post_count", 13)
        call("c47gfx_post_menu", 1)
        f0 = call("c47gfx_post_count", 1); shot("menu", MODERN | AO | 4); f1 = call("c47gfx_post_count", 1)
        call("c47gfx_post_menu", 0)
        shot("level", MODERN | AO | 4); f2 = call("c47gfx_post_count", 1)
        call("c47gfx_post_set", 0)
        st = {"flags": call("c47gfx_post"), "pre_hud": call("c47gfx_post_count", 2), "fbo": call("c47gfx_post_count", 4)}
        base = float(np.abs(s["off"] - s["off2"]).mean())
        b_off, b_ao, b_buf = banding(s["off"]), banding(s["ao"]), banding(s["aobuf"])
        bl = lum(s["aobuf"])[60:, :]
        white, occl = float((bl > 230).mean()), float((bl < 200).mean())
        menu_diff = float(np.abs(s["menu"] - s["off"]).mean()); level_diff = float(np.abs(s["level"] - s["off"]).mean())
        print("c47gfx_post 0x%x, FBOs %d, frames before the HUD %d, AO drawn %d; off vs off again %.2f"
              % (st["flags"] & 0xff, st["fbo"], st["pre_hud"], ao_ran, base))
        print("banding (row-profile std / max): off %.2f / %.1f, AO on %.2f / %.1f, AO buffer %.2f / %.1f"
              % (b_off + b_ao + b_buf))
        print("AO buffer: %.1f %% white, %.1f %% occluded" % (100 * white, 100 * occl))
        print("c47menu reported no-level = %d (want 0 in a level); no-level: %d passes, vs off %.2f; level back: %d passes, "
              "vs off %.2f" % (reported, f1 - f0, menu_diff, f2 - f1, level_diff))
        ok = (plumbing_ok(st) and ao_ran == 1 and base < 1.0
              and b_buf[0] < 1.5 and b_buf[1] < 6.0 and b_ao[0] <= b_off[0] * 1.15 + 0.1
              and white >= 0.30 and occl >= 0.03
              and reported == 0 and f1 == f0 and menu_diff < 1.0 and f2 > f1 and level_diff > 1.0)
    finally:
        g.close(); os.environ.pop("C47_WIDE", None)
        print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
