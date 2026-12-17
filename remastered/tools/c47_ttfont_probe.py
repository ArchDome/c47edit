r"""Probe: thin 1-px vertical lines in TrueType text with MSAA (owner 019, 2560x1440, MSAA=4: the "A" of HEALTH / ARMOR, next to
the HUD's "%", left of S / T on the laptop). Cause + fix: c47gfx pixfmt.rs ([Render] MSAA2D, env C47GFX_MSAA2D); tasks/notes/font-fixes.md.
python tools/c47_ttfont_probe.py hud|laptop [msaa2d values, default 1,0] [preset overrides: MSAA=0,FontNearest=0]
Every run: the graphics preset (tools/presets/graphics.ini: MSAA=4 ...) as the test install's c47gfx.ini, h47.ini (the widescreen fix,
which sizes the window) at 2560x1440, both put back afterwards; muted, off-screen, lockstep.
  hud:    C1_4 started directly, the HUD box (HEALTH / %100).        -> tools/test-results/ttfont/hud_<v>.png
  laptop: menu -> C1_4 -> Esc (intro) -> the briefing laptop typed out. -> tools/test-results/ttfont/laptop_<v>.png
Prints the 1-px lines found (a column brighter than BOTH neighbours by >= 20 levels for >= 6 rows: glyph strokes are wider)."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); WT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "tests")); sys.path.insert(0, os.path.join(HERE, "re")); sys.path.insert(0, HERE)
import numpy as np
from PIL import Image
OUT = os.path.join(HERE, "test-results", "ttfont")
RES = (2560, 1440)
HUD_BOX = (40, 90, 340, 200)            # HEALTH + %100 at 2560x1440 (owner 002: the same place)
LAPTOP_BOX = (560, 180, 2000, 940)       # the laptop's text page at 2560x1440


def lines(path, box, minrun=6, gap=20):
    """1-px-wide vertical lines in box: [(x, run, y_end, value)]."""
    a = np.asarray(Image.open(path).convert("L"), dtype=np.int16)
    x0, y0, x1, y1 = box; found = []
    for x in range(max(1, x0), min(a.shape[1] - 1, x1)):
        c, l, r = a[y0:y1, x], a[y0:y1, x - 1], a[y0:y1, x + 1]
        m = (c >= l + gap) & (c >= r + gap)
        run = best = end = 0
        for i, v in enumerate(m):
            run = run + 1 if v else 0
            if run > best: best, end = run, i
        if best >= minrun: found.append((x, best, y0 + end, int(c[end])))
    return found


def crop(path, box, out, k=4):
    im = Image.open(path).convert("RGB").crop(box)
    im.resize((im.width * k, im.height * k), Image.NEAREST).save(out)


def setkey(t, k, v): return re.sub(r"(?m)^(%s\s*=\s*)\S+" % k, r"\g<1>%s" % v, t)


def shoot(what, msaa2d, over=()):
    """One game: returns (png path, MSAA samples the game got, c47gfx_msaa2d())."""
    import headless
    from gfx_common import GFX, start_early, SCRIPTS
    os.makedirs(OUT, exist_ok=True)
    os.environ["C47GFX_MSAA2D"] = str(msaa2d)
    ini, h47 = os.path.join(SCRIPTS, "c47gfx.ini"), os.path.join(SCRIPTS, "h47.ini")
    old_ini, old_h47 = open(ini, newline="").read(), open(h47, newline="").read()
    g = None
    try:
        t = open(os.path.join(HERE, "presets", "graphics.ini"), newline="").read()
        for kv in over: k, v = kv.split("="); t = setkey(t, k, v)              # preset overrides (bisecting), e.g. MSAA=0
        open(ini, "w", newline="").write(t)
        open(h47, "w", newline="").write(setkey(setkey(old_h47, "Width", RES[0]), "Height", RES[1]))
        res = "%dx%d" % RES
        if what == "hud":
            g = start_early("C1_HongKong/C1_4.zip", GFX, False, lock=True, timeout=240, res=res, cmds=["god 1"])
            g.advance(4)
        else:
            g = start_early(None, GFX, False, lock=True, timeout=240, res=res, own_profile=True, unique_class=True)
            g.menu_start_level("C1_4"); g.advance(2)
            g.press("esc"); g.advance(20)                      # skip the intro; the laptop types its first page out
            c0 = g.plugin_call(GFX, "c47gfx_msaa2d"); g.advance(2); c1 = g.plugin_call(GFX, "c47gfx_msaa2d")
            print("laptop, 2 s: 2D views %d, 3D views %d" % ((c1 & 0x7fff) - (c0 & 0x7fff), (c1 >> 15 & 0x7fff) - (c0 >> 15 & 0x7fff)), flush=True)
        p = os.path.join(OUT, "%s_%s%s.png" % (what, msaa2d, "".join("_" + kv.replace("=", "") for kv in over))); g.shot(p)
        return p, g.plugin_call(GFX, "c47gfx_pixfmt_get", (2,)), g.plugin_call(GFX, "c47gfx_msaa2d")
    finally:
        if g is not None: g.close()
        open(ini, "w", newline="").write(old_ini); open(h47, "w", newline="").write(old_h47)


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else "hud"
    vals = [int(v) for v in (sys.argv[2] if len(sys.argv) > 2 else "1,0").split(",")]
    over = sys.argv[3].split(",") if len(sys.argv) > 3 else ()
    box = HUD_BOX if what == "hud" else LAPTOP_BOX
    for v in vals:
        p, samples, flat = shoot(what, v, over)
        w, h = Image.open(p).size
        crop(p, box, os.path.join(OUT, "%s_%s_crop.png" % (what, v)), 4 if what == "hud" else 2)
        found = lines(p, box)
        print("%s MSAA2D=%d: %dx%d, samples %d, 2D views without MSAA %d, 3D views %d, 1-px lines %d %s"
              % (what, v, w, h, samples, flat & 0x7fff, flat >> 15 & 0x7fff, len(found), found[:8]), flush=True)


if __name__ == "__main__":
    main()
