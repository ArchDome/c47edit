"""Scratch: weapon box picture after picking the Uzi (a) by hand in the item menu (PageDown steps + click), (b) with
quick key 6 (c47menu fast path). C1_4, giveall. HUD crops side by side."""
import os, sys, struct, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI, menu
if len(sys.argv) > 1: ASI = os.path.abspath(sys.argv[1])
from PIL import Image
crops = []
for mode in ("menu", "quick"):
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
    try:
        g.advance(1.5)
        if mode == "menu":
            g.press("pagedown"); g.step(3)
            lst, rows = menu(g); names = [n for y, n in rows]
            for _ in range(names.index("SubUzi")): g.press("pagedown"); g.step(2)
            u = headless.u32; u.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(3); u.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
        else:
            g.press("6"); end = time.time() + 1.5
            while time.time() < end: g.step(1); time.sleep(0.01)
        g.advance(2.5)
        crops.append(g.shot().crop((440, 0, 640, 110)))
        import numpy as np
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4"); O = {}
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            try: O[int(p)] = (g.p.cstr(g.p.u32(int(p) + 0x34), 40), g.p.u32(int(p) + 0x44), g.p.u32(int(p) + 0x3c))
            except OSError: pass
        mp = [p for p, v in O.items() if v[0] == "MonitorPics"]
        shown = [(v[0], hex(v[2])) for p, v in O.items() if (v[1] in mp or p in mp) and v[2] & 0x100000]
        print(mode, "MonitorPics + children shown:", shown, "| quick record %08x " % (g.plugin_call(ASI, "c47menu_quick") if mode == "quick" else 0))
    finally:
        g.close()
s = Image.new("RGB", (400, 110))
for i, c in enumerate(crops): s.paste(c, (200 * i, 0))
s.resize((800, 220)).save(os.path.join(TOOLS, "test-results", "hud_pic_check.png"))
