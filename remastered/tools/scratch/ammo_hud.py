"""Scratch: save system b - does firing consume ammo in a DefaultScene boot? C1_2, giveall (no god), pistol in hand;
HUD weapon box (top right) before / after 3 shots, side by side in test-results/ammo_hud.png."""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI
from PIL import Image
u32 = headless.u32
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(2); g.press("esc"); g.advance(1)
    g.press("4"); end = time.time() + 1.5
    while time.time() < end: g.step(1); time.sleep(0.01)
    g.advance(1.5)
    a = g.shot()
    for k in range(3):
        u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(4); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
        g.advance(1.0)
    b = g.shot()
    w, h = a.size
    box = (int(w * 0.70), 0, w, int(h * 0.15))
    s = Image.new("RGB", ((box[2] - box[0]) * 2 + 10, box[3]), "white")
    s.paste(a.crop(box), (0, 0)); s.paste(b.crop(box), (box[2] - box[0] + 10, 0))
    s = s.resize((s.width * 3, s.height * 3))
    s.save(os.path.join(TOOLS, "test-results", "ammo_hud.png"))
finally:
    g.close()
