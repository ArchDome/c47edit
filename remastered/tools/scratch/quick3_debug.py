import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import held, settle, ASI, menu
from PIL import Image
g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
crops = []
try:
    g.advance(2); g.press("esc"); g.advance(2)
    for k in ["3", "3", "3"]:
        g.press(k); settle(g, 2.0)
        q = g.plugin_call(ASI, "c47menu_quick")
        crops.append(g.shot().crop((440, 0, 640, 40)))
        print(k, "quick=%08x rows=%d target=%d" % (q, q & 0xff, (q >> 8) & 0xff), "held:", held(g)[0])
finally:
    g.close()
s = Image.new("RGB", (200, 40 * len(crops)))
for i, c in enumerate(crops): s.paste(c, (0, 40 * i))
s.resize((400, 80 * len(crops))).save(os.path.join(TOOLS, "test-results", "quick3.png"))
