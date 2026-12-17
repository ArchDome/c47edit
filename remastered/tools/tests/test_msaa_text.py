"""Automated headless test: no stray 1-px vertical lines in the HUD text with MSAA on (c47gfx pixfmt.rs, [Render] MSAA2D=0).

Owner playtest 019 (2560x1440, graphics preset with MSAA=4): a thin line in the "A" of HEALTH / ARMOR, stray columns next to
the "%" of "%100", and lines left of S / T on the laptop. With MSAA the ZTTFont glyph quads' partly covered edge pixels sample
the glyph page at the pixel centre, outside the glyph, and pick up the neighbouring glyph's column (tasks/notes/font-fixes.md).
The fix draws every 2D view (HUD, text, menus, laptop) with GL_MULTISAMPLE off; the 3D view keeps MSAA.
Route: the graphics preset as c47gfx.ini, the window at 2560x1440 (h47.ini), C1_4 started directly, the HUD box shot (muted, off-screen).
PASS: the game got a multisample format, 2D views ran without it, and no 1-px line (a column brighter than both neighbours by
>= 20 levels for >= 6 rows) in the HEALTH / %100 box. Shots: tools/test-results/ttfont/hud_<0|1>.png (+ 4x crop).
`--stock`: MSAA2D=1 (MSAA on 2D too, the old look; expected to FAIL: the A line at x 115 and one next to the %).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "re"))
import c47_ttfont_probe as probe
from PIL import Image

RUN_ALONE = False


def main():
    v = 1 if "--stock" in sys.argv else 0
    p, samples, flat = probe.shoot("hud", v)
    probe.crop(p, probe.HUD_BOX, os.path.join(probe.OUT, "hud_%d_crop.png" % v))
    w, h = Image.open(p).size
    found = probe.lines(p, probe.HUD_BOX)
    print("MSAA2D=%d: %dx%d, MSAA samples %d, 2D views without MSAA %d, 1-px lines in the HUD box %d %s"
          % (v, w, h, samples, flat & 0x7fffffff, len(found), found[:6]))
    ok = (w, h) == probe.RES and samples >= 2 and flat & 0x7fffffff > 0 and not found
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
