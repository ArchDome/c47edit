"""Scratch: does the item menu's highlight wrap (PageUp on the first row / PageDown on the last)?"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import menu
g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"])
try:
    g.advance(1.5); g.press("pagedown"); g.step(3)
    lst, rows = menu(g); bar = lambda: struct.unpack("<f", g.p.read(lst + 0xd4, 4))[0]
    print("rows", rows[0][0], "..", rows[-1][0], "bar", bar())
    g.press("pageup"); g.step(3); print("after PageUp on the first row: bar", bar())
    g.press("pageup"); g.step(3); print("again: bar", bar())
finally:
    g.close()
