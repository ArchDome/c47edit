"""Scratch: c47menu Messages overlay - in C1_1, show the quick-key message (c47menu_toast(1)) and screenshot it; then
hold fast forward and screenshot the indicator. python scratch/toast_check.py [--wide]"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI
import test_menu_keys as T
from PIL import Image
wide = "--wide" in sys.argv
plugins = (T.wide_plugins() if wide else []) + [ASI]
shots = []
g = headless.Game("C1_HongKong/C1_1.zip", lock=True, cmds=["god 1"], plugins=plugins, **({"res": "1280x720"} if wide else {}))
try:
    g.advance(2); g.press("esc"); g.advance(2)
    shots.append(g.shot())
    print("state", g.plugin_call(ASI, "c47menu_state"))
    print("frames before", g.plugin_call(ASI, "c47menu_toast", (1,)))
    g.step(5); shots.append(g.shot())
    g.advance(2.0); shots.append(g.shot())
    print("frames after", g.plugin_call(ASI, "c47menu_toast", (0,)))
finally:
    g.close()
W = 480
s = Image.new("RGB", (W * len(shots), W * 3 // 4))
for i, im in enumerate(shots): s.paste(im.resize((W, W * im.size[1] // im.size[0])), (W * i, 0))
s.save(os.path.join(TOOLS, "test-results", "toast_check.png"))
