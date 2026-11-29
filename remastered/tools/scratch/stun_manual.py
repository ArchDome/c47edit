import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import held, menu
import struct
g = headless.Game("C5_Sanitarium/C5_1.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"])
try:
    g.advance(2); g.press("esc"); g.advance(3)
    for n in (1, 8):        # row 1 = Stun, row 8 = PoisonInjection
        g.press("pagedown"); g.step(3)
        for _ in range(n): g.press("pagedown"); g.step(3)
        lst, rows = menu(g); bar = struct.unpack("<f", g.p.read(lst + 0xd4, 4))[0] - 4
        print("bar on", min(rows, key=lambda r: abs(r[0] - bar))[1])
        u = headless.u32; u.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(3); u.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
        g.advance(1.5); print(" -> in hand:", held(g)[0])
        g.press("holster"); g.advance(1)
finally:
    g.close()
