"""Probe (FIXES, playtest 020): "Laptop: purple pixels bleed through the black fade at the edge of the green panel,
strongest on the right side above the Mercers digit counter". C1_1 laptop loaded directly, Enter x4 (Equipment
page): a shot with no plugin and one with the install's c47gfx (its own scripts\\c47gfx.ini). Counts purple pixels
(R and B well above G) and prints where they are; screens in test-results/laptop_purple_*.png."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from gfx_common import start_early
GFX = os.path.join(headless.GAME, "scripts", "c47gfx.asi")
OUT = os.path.join(TOOLS, "test-results")
for tag in sys.argv[1:] or ("stock", "gfx"):           # gfx: loaded the real way (ASI loader, start_early), its ini as is
    g = start_early("C1_HongKong/C1_1_Laptop.zip", GFX, tag == "stock", lock=True, timeout=120, own_profile=True)
    try:
        g.advance(4)
        for i in range(5):
            img = g.shot(os.path.join(OUT, "laptop_purple_%s_%d.png" % (tag, i)))
            a = np.asarray(img.convert("RGB"), dtype=int); H, W = a.shape[:2]
            r, gg, b = a[..., 0], a[..., 1], a[..., 2]
            pur = (r - gg > 25) & (b - gg > 25)
            ys, xs = np.nonzero(pur)
            where = ""
            if len(xs):
                hist = np.histogram2d(ys * 480 // H, xs * 640 // W, bins=[6, 8], range=[[0, 480], [0, 640]])[0].astype(int)
                where = "\n" + "\n".join("     " + " ".join("%5d" % v for v in row) for row in hist)
            print("%s page %d: %dx%d purple px %d%s" % (tag, i, W, H, int(pur.sum()), where))
            g.press("enter"); g.advance(2)
    finally:
        g.close()
