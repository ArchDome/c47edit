"""Scratch: the C1_4 spot where first person saw through a building corner. Plugin copy with an ini (wall-ray mask
FirstPersonWallMask = argv[1], default 5): screenshots first person / classic / first person 1 m back, and the last
wall ray (offset length, hit distance) read from the plugin AFTER the moves (plugin_call disturbs later key presses)."""
import os, sys, shutil, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI
from PIL import Image
MASK = sys.argv[1] if len(sys.argv) > 1 else "5"
d = os.path.join(TOOLS, "test-results", "fpmask_" + MASK); os.makedirs(d, exist_ok=True); shutil.copy2(ASI, d)
with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\nFirstPersonWallMask=%s\n" % MASK)
PL = os.path.join(d, "c47menu.asi")
g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[PL])
shots = []
try:
    g.advance(2); g.press("esc"); g.advance(1)
    g.press("v"); g.advance(0.5); g.press("v"); g.advance(1.5)
    for k in range(3):
        g.hold("forward", 4.0)
        headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
        g.turn(900, 0); g.step(10)
    g.hold("forward", 4.0); g.step(3)
    shots.append(g.shot())                                    # first person against the corner
    v = [struct.unpack("<f", struct.pack("<I", g.plugin_call(PL, "c47menu_fpdbg", (i,)) & 0xffffffff))[0] for i in range(2)]
    print("mask %s: offset len %.1f, hit dist %.1f, 47 at %s" % (MASK, v[0], v[1], [round(x) for x in g.hero_pos()]))
finally:
    g.close()
shots[0].resize((320, 240)).save(os.path.join(TOOLS, "test-results", "fps_wall2_%s.png" % MASK))
