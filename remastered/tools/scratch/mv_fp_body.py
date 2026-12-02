"""First person looking down at 47's body (007: "let the owner see 47's body when looking down"). C1_2, gun drawn, first
person, the mouse down to the pitch limit; for each FirstPersonDownForward value (c47menu_fp_down, cm ahead of 47 at
full down pitch) a screenshot, also one while walking. python tools/scratch/mv_fp_body.py [CM,CM,...]"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from headless import u32, wintypes, ctypes
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(HERE, "fp_body"); os.makedirs(OUT, exist_ok=True)
vals = [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "1000,15,5,0,-8").split(",")]
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall", "invisible 1"], plugins=[ASI])
try:
    g.advance(2)
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2; c = (cy << 16) | cx
    for _ in range(3): g.press("pagedown"); g.step(3)
    u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
    g.press("v"); g.advance(1); g.press("v"); g.advance(2)
    u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
    for _ in range(50): u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy + 30) << 16) | cx); g.step(2)
    g.step(10)
    for v in vals:
        g.plugin_call(ASI, "c47menu_fp_down", (v & 0xffffffff,)); g.step(6)
        g.shot(os.path.join(OUT, "down_%d.png" % v)); print("down", v)
    g.key_down("forward"); g.step(20); g.shot(os.path.join(OUT, "walk_%d.png" % vals[-1])); g.key_up("forward")
finally:
    g.close()
