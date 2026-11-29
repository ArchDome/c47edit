"""Scratch: dual pistols - does a second giveall (or picking up another pistol) switch 47 to two guns? HUD crops."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import settle, ASI
from PIL import Image
g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
shots = []
try:
    g.advance(1.5)
    g.press("4"); settle(g, 1.5); g.press("4"); settle(g, 1.5)       # GunHardBaller
    shots.append(g.shot())
    g.cmd("giveall"); g.advance(1.0)
    shots.append(g.shot())
    g.press("4"); settle(g, 1.5); g.press("4"); settle(g, 1.5)
    shots.append(g.shot())
finally:
    g.close()
s = Image.new("RGB", (640 * len(shots), 480))
for i, im in enumerate(shots): s.paste(im, (640 * i, 0))
s.resize((480 * len(shots), 360)).save(os.path.join(TOOLS, "test-results", "dual_spike.png"))
