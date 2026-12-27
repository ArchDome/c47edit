"""Automated headless test + screenshots: the CRT filter experiment (c47gfx post.rs, [Post] CRT=0..3, mask bit 0x800;
owner, playtest 021: "CRT filter: start experimenting, owner to pick").

C1_2 loaded directly, c47gfx with [Post] CRT=0 (off). At one game instant (shots run frames with dt = 0) the presets
are switched with c47gfx_post_crt(n) and shot:
  off      -> the reference;
  1 Clean  -> rows alternate bright / dark with a steady period (scanlines): row-mean autocorrelation at the period;
  2 Arcade -> also a 3-pixel column pattern (aperture mask): column means, period 3;
  3 Old TV -> curved: the corners are black, the centre is not;
  off again -> the same as the reference.
Playtest 022, CrtOnHud (default 1): the CRT covers the HUD too. With 3 Old TV all four corners are black (the HUD
boxes at the top are curved away as well); c47gfx_post_crt_hud(0) -> crt3_under_hud.png: the HUD is drawn flat on
top again (its top-left box differs from the CRT-on-HUD shot). `--menu` also injects c47menu (its overlay hook
then runs the CRT at the frame's end: c47gfx_post_crt_frame).
Screenshots (render size, `--res 1600x960` for bigger): tools/test-results/post_crt/{off,crt1,crt2,crt3}.png.
`--stock` = c47gfx without the export (expected FAIL).   exit 0 = pass
"""
import os, sys, shutil
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G

RUN_ALONE = True
OUT = os.path.join(TOOLS, "test-results", "post_crt")
PLUG = os.path.join(OUT, "plugin")
STOCK = "--stock" in sys.argv   # c47gfx loaded, the CRT presets never switched on: expected FAIL
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (audit batch 9; the ini says CRT=0, the test switches it at run time)


def period_strength(v, lo, hi):
    """Best normalised autocorrelation of a 1-D signal at lags lo..hi: (lag, value)."""
    v = v - v.mean()
    d = float((v * v).sum()) or 1.0
    best = max(((lag, float((v[:-lag] * v[lag:]).sum()) / d) for lag in range(lo, hi + 1)), key=lambda t: t[1])
    return best


def main():
    stock = STOCK
    res = sys.argv[sys.argv.index("--res") + 1] if "--res" in sys.argv else "640x480"
    os.makedirs(PLUG, exist_ok=True)
    gfx = os.path.join(PLUG, "c47gfx.asi"); shutil.copy2(os.path.join(G.PLUGINS, "c47gfx.asi"), gfx)
    open(os.path.join(PLUG, "c47gfx.ini"), "w").write("[Post]\nCRT=0\n")
    plugs = [gfx]
    if "--menu" in sys.argv:
        menu = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(os.path.join(G.PLUGINS, "c47menu.asi"), menu); plugs.append(menu)
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, res=res, cmds=["god 1", "invisible 1"], plugins=plugs)
    size = []
    def full(path=None):                     # the whole render (the client rect can be smaller on the test desktop)
        if not size: size.append(g._render_size() or (640, 480))
        rs = size[0]
        img = g._gl_shot(*rs)                # (not _finish_shot: it trims black borders - the curved presets have them)
        if path: img.save(path)
        return img
    g._shot = full
    r = {}
    try:
        g.advance(4.0)
        def shot(tag):
            p = os.path.join(OUT, tag + ".png"); g.shot(p)
            return np.asarray(Image.open(p).convert("RGB"), dtype=np.float64)
        def crt(n):
            if stock: return
            g.plugin_call(gfx, "c47gfx_post_crt", (n,))
        a0 = shot("off"); quiet = float(np.abs(shot("off2") - a0).mean())
        crt(1); a1 = shot("crt1")
        crt(2); a2 = shot("crt2")
        crt(3); a3 = shot("crt3")
        if not stock: g.plugin_call(gfx, "c47gfx_post_crt_hud", (0,))
        a3u = shot("crt3_under_hud")
        if not stock: g.plugin_call(gfx, "c47gfx_post_crt_hud", (1,))
        crt(0); a4 = shot("off_again")
        h, w = a0.shape[:2]
        # scanlines: rows of the CRT frame relative to the reference (removes the scene's own structure)
        rows = (a1.mean(2) / (a0.mean(2) + 8.0)).mean(1)[h // 8: h - h // 8]
        lag, sc = period_strength(rows, 3, 12)
        cols = (a2.mean(0) / (a0.mean(0) + 8.0))[:, 0][w // 8: w - w // 8]       # red channel across columns
        mlag, mc = period_strength(cols, 2, 6)
        cs = h // 20
        corners = np.mean([a3[-cs:, :cs].mean(), a3[-cs:, -cs:].mean()])     # bottom ones: the HUD (drawn after) covers the top
        centre = a3[h // 2 - cs: h // 2 + cs, w // 2 - cs: w // 2 + cs].mean()
        back = float(np.abs(a4 - a0).mean())
        top = np.mean([a3[:cs, :cs].mean(), a3[:cs, -cs:].mean()])
        hb = (slice(int(h * 0.02), int(h * 0.11)), slice(int(w * 0.02), int(w * 0.17)))   # the top-left HUD box
        hud_d = float(np.abs(a3[hb] - a3u[hb]).mean())
        print("CRT on HUD: top corners %.1f; HUD box changed by %.1f vs CRT under the HUD" % (top, hud_d))
        r["CRT over the HUD"] = top < 6.0 and hud_d > 8.0
        print("render %dx%d; idle change %.2f" % (w, h, quiet))
        print("1 Clean: row pattern period %d, strength %.2f" % (lag, sc))
        print("2 Arcade: column pattern period %d, strength %.2f" % (mlag, mc))
        print("3 Old TV: corners %.1f vs centre %.1f" % (corners, centre))
        print("off again vs off: %.2f" % back)
        r["scanlines"] = sc > 0.5
        r["aperture mask"] = mlag == 3 and mc > 0.5
        r["curved corners"] = corners < 6.0 and centre > 20.0
        r["off again = off"] = back < quiet + 0.5
        r["alive"] = g.alive()
    finally:
        g.close()
    for k, v in r.items(): print("%-16s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(r) and all(r.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
