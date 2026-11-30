"""Scratch: user's note 'holding control can be used for dual wielding'. C1_2 + giveall, pistol drawn (quick key 4 ->
silenced Silverballer, again -> loud one), then hold Ctrl (left Ctrl, VK 0x11 / scan 0x1D): screenshots of the
pose without / with Ctrl, plus with Ctrl while firing."""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI
from PIL import Image
u32 = headless.u32
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
shots = []
try:
    g.advance(1.5)
    for k in ("4", "4"):
        g.press(k); end = time.time() + 1.5
        while time.time() < end: g.step(1); time.sleep(0.01)
    g.advance(2); shots.append(g.shot())
    g.key_down("ctrl")
    for k in range(40):
        g.step(1)
        if k % 3 == 2: u32.PostMessageW(g.hwnd, 0x0100, 0x11, 1 | (0x1D << 16) | (1 << 30))
    shots.append(g.shot())
    u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
    u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(6); shots.append(g.shot()); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
    g.key_up("ctrl"); g.advance(1); shots.append(g.shot())
finally:
    g.close()
s = Image.new("RGB", (1280, 240))
for i, im in enumerate(shots): s.paste(im.resize((320, 240)), (320 * i, 0))
s.save(os.path.join(TOOLS, "test-results", "ctrl_dual.png"))
