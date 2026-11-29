"""Scratch: pick by name = open the menu (PageDown), set the highlight (InventoryList +0xd4, Inventory_Select +0xc) to the
button's row, click. Screens of the weapon box after each pick."""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
from PIL import Image
from item_menu_index import objs, named

def pick(g, lst, sel, name, mode):
    g.press("pagedown"); g.step(3)
    b = [p for p in named(g, name) if g.p.u32(p) == 0x0feb8be8 and g.p.u32(p + 0x44) == lst][0]
    by = struct.unpack("<f", g.p.read(b + 0xc, 4))[0]; sy = struct.unpack("<f", g.p.read(lst + 0xd4, 4))[0]
    print(name, "button y", by, "highlight", sy)
    if mode == "write":
        g.p.write(lst + 0xd4, struct.pack("<f", by)); g.p.write(sel + 0xc, struct.pack("<f", by)); g.step(2)
    else:
        n = round((by - sy) / 16)
        for _ in range(abs(n)): g.press("pagedown" if n > 0 else "pageup"); g.step(2)
    u32 = headless.u32
    u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
    g.advance(1.0)
    return g.shot().crop((440, 0, 640, 40))

mode = sys.argv[1] if len(sys.argv) > 1 else "write"
g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"])
try:
    g.advance(1.5)
    lst = named(g, "InventoryList")[0]; sel = named(g, "Inventory_Select")[0]
    crops = [pick(g, lst, sel, n, mode) for n in ["CloseCombatPianoWire", "GunDeserteagle", "SubUzi", "GunHardBaller"]]
    s = Image.new("RGB", (200, 40 * len(crops)))
    for i, c in enumerate(crops): s.paste(c, (0, 40 * i))
    s.resize((400, 80 * len(crops))).save(os.path.join(TOOLS, "test-results", "pick2_%s.png" % mode))
finally:
    g.close()
