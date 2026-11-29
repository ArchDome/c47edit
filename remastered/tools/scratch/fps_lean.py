"""Scratch: first person + lean (LeanOutLeft = Z, scan 0x2C; LeanOutRight = C, 0x2E in this Hitman.cfg): does the
view move with the lean? Screens: classic no lean / classic lean left / first person no lean / lean left / lean right."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI
from PIL import Image
import numpy as np
headless.Game.KEYS["leanleft"] = (0x5A, 0x2C); headless.Game.KEYS["leanright"] = (0x43, 0x2E)
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[ASI])
shots = []
try:
    g.advance(2)
    def lean(k):
        g.key_down(k); g.advance(1.0); im = g.shot(); g.key_up(k); g.advance(0.8); return im
    shots.append(g.shot()); shots.append(lean("leanleft"))
    g.press("v"); g.advance(0.5); g.press("v"); g.advance(1.5)
    shots.append(g.shot()); shots.append(lean("leanleft")); shots.append(lean("leanright"))
finally:
    g.close()
a = [np.asarray(s.convert("L"), dtype=np.int16) for s in shots]
print("FP left vs right %.1f; FP no-lean vs 1.8 s later baseline n/a" % np.abs(a[4] - a[3]).mean())
print("classic: lean changes the view by %.1f; first person: left %.1f, right %.1f (mean pixel diff)" %
      (np.abs(a[1] - a[0]).mean(), np.abs(a[3] - a[2]).mean(), np.abs(a[4] - a[2]).mean()))
s = Image.new("RGB", (320 * 5, 240))
for i, im in enumerate(shots): s.paste(im.resize((320, 240)), (320 * i, 0))
s.save(os.path.join(TOOLS, "test-results", "fps_lean.png"))
