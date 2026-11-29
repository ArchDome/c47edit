"""Scratch: how does 47 hold the pistol (third person)? Equip via PageDown + click, shots idle / firing."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from headless import u32, wintypes, ctypes
from PIL import Image
OUT = os.path.join(TOOLS, "test-results", "fps")
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall"])
try:
    g.advance(2)
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
    for _ in range(3): g.press("pagedown"); g.step(3)
    u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
    shots = [os.path.join(OUT, "pose_idle.png")]; g.shot(shots[-1])
    g.hold("forward", 1.0); shots.append(os.path.join(OUT, "pose_walk.png")); g.shot(shots[-1])
    u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(4); shots.append(os.path.join(OUT, "pose_fire.png")); g.shot(shots[-1])
    g.step(10); shots.append(os.path.join(OUT, "pose_fire2.png")); g.shot(shots[-1])
    u32.PostMessageW(g.hwnd, 0x0202, 0, c)
    s = Image.new("RGB", (400 * len(shots), 300))
    for i, p in enumerate(shots): s.paste(Image.open(p).resize((400, 300)), (400 * i, 0))
    s.save(os.path.join(OUT, "pose_sheet.png"))
finally:
    g.close()
