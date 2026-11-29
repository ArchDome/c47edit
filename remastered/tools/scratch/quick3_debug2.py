import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import held, settle, ASI, menu
from PIL import Image
g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
crops = []; log = []
try:
    g.advance(2); g.press("esc"); g.advance(2)
    g.press("3"); settle(g, 2.0); crops.append(g.shot().crop((440, 0, 640, 40)))
    log.append("after 1st 3: q=%08x" % g.plugin_call(ASI, "c47menu_quick"))
    for n in range(2, 5):
        g.press("3"); settle(g, 1.5); g.advance(1.5); crops.append(g.shot().crop((440, 0, 640, 40)))
        q = g.plugin_call(ASI, "c47menu_quick"); log.append("after 3 #%d: target row %d" % (n, (q >> 8) & 0x3f))
finally:
    g.close()
print("\n".join(log))
s = Image.new("RGB", (200, 40 * len(crops)))
for i, c in enumerate(crops): s.paste(c, (0, 40 * i))
s.resize((400, 80 * len(crops))).save(os.path.join(TOOLS, "test-results", "quick3b.png"))
