"""Scratch: wide main menu - Right x3 then Enter; screenshots after Enter, scenes, pointer, navdbg."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_menu_keys as T
from PIL import Image
g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=T.wide_plugins() + [T.ASI], res="1280x720")
shots = []
try:
    g.capture_log()
    T.keys(g, "w3,esc,w3,esc,w4,esc,w4,esc,w4"); g.take_log()
    T.keys(g, "arrowright,arrowright,arrowright"); print("pointer", T.pointer(g)); shots.append(g.shot())
    T.keys(g, "enter"); shots.append(g.shot()); g.advance(1.5); shots.append(g.shot())
    print("scenes", T.scenes(g), "pointer", T.pointer(g))
finally:
    g.close()
s = Image.new("RGB", (3 * 640, 360))
for i, im in enumerate(shots): s.paste(im.resize((640, 360)), (640 * i, 0))
s.save(os.path.join(TOOLS, "test-results", "menu_wide_enter.png"))
