"""Scratch: after each quick pick (+3 s), open the menu and log: the selection object's +0x50 row, the bar's row,
and the HUD weapon box (screenshot crop). Sequence 3 3 3 4 4 6 holster(Q) 3."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import settle, ASI, menu
from PIL import Image
import numpy as np
g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
crops = []
try:
    g.advance(2)
    for k in ["3", "3", "3", "4", "4", "6", "holster", "3"]:
        g.press(k); settle(g, 1.5); g.advance(3.0)
        crops.append(g.shot().crop((440, 0, 640, 40)))
        ctl = g.plugin_call(ASI, "c47menu_selobj")
        g.key_down("pagedown"); g.step(1)
        lst, rows = menu(g); names = {}
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        p50 = g.p.u32(ctl + 0x50) if ctl else 0
        try: n50 = g.p.cstr(g.p.u32(p50 + 0x34), 40)
        except Exception: n50 = "?"
        bar = struct.unpack("<f", g.p.read(lst + 0xd4, 4))[0] - 4
        nbar = min(rows, key=lambda r: abs(r[0] - bar))[1] if rows else "?"
        g.step(4); g.key_up("pagedown"); g.step(2)
        bar2 = struct.unpack("<f", g.p.read(lst + 0xd4, 4))[0] - 4
        nbar2 = min(rows, key=lambda r: abs(r[0] - bar2))[1] if rows else "?"
        print("%-8s +0x50: %-28s bar at open: %-28s bar 5 frames later: %s" % (k, n50, nbar, nbar2))
        g.press("esc"); g.step(5)      # close the menu without taking anything? (esc)
finally:
    g.close()
s = Image.new("RGB", (200, 40 * len(crops)))
for i, c in enumerate(crops): s.paste(c, (0, 40 * i))
s.resize((400, 80 * len(crops))).save(os.path.join(TOOLS, "test-results", "held_truth.png"))
