"""Scratch: one piece of the fibre-wire tests' input (tests/garrote_setup.py), to see which one breaks another game's laptop clicks.
python scratch/interfere.py idle|menu|hold|keys"""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
mode = sys.argv[1]
path, rel = headless.private_level("C1_HongKong")
shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
u32 = headless.u32
g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1", "giveall"], lock=True, timeout=120)
try:
    r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
    centre = ((r.bottom // 2) << 16) | (r.right // 2)
    g.advance(1)
    for _ in range(6):                                   # ~ the length of the other test
        if mode == "menu":
            for k in range(14): g.press("pagedown"); g.step(3)
            u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
            g.advance(0.8)
        elif mode == "hold":
            u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.advance(2); u32.PostMessageW(g.hwnd, 0x0202, 0, centre); g.advance(0.5)
        elif mode == "keys":
            g.hold("forward", 1.5); g.hold("left", 1.0)
        elif mode == "shot":
            g.shot(); g.advance(1.0); g.shot(); g.advance(1.0)
        else:
            g.advance(2.5)
finally:
    g.close()
    try: os.remove(path)
    except OSError: pass
print(mode, "done")
