"""Scratch: MenuKeys with the widescreen fix at 1280x720 - screenshots after the intro keys and after each arrow, and
the pointer position (layout units) each time."""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_menu_keys as T
from PIL import Image
shots = []
g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=T.wide_plugins() + [T.ASI], res="1280x720")
try:
    g.capture_log()
    T.keys(g, "w3,esc,w3,esc,w4,esc,w4,esc,w4"); shots.append(g.shot()); print("after intro keys: pointer", T.pointer(g))
    for k in range(3):
        T.keys(g, "arrowright"); print("right", k + 1, "pointer", T.pointer(g)); shots.append(g.shot())
    print([l.strip()[-70:] for l in g.take_log() if "Scene" in l][-5:])
finally:
    g.close()
s = Image.new("RGB", (4 * 480, 270))
for i, im in enumerate(shots): s.paste(im.resize((480, 270)), (480 * i, 0))
s.save(os.path.join(TOOLS, "test-results", "menu_wide_debug.png"))
