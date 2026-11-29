"""Scratch: how do posted mouse moves map to the MENU cursor in lockstep?
Boot to the level list, slam the cursor into the top-left corner, then post single moves of known size and locate
the cursor from screenshot diffs (frames are frozen while shot() runs, so only the cursor changes)."""
import os, sys, ctypes
from ctypes import wintypes
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless

OUT = os.path.join(TOOLS, "test-results")
SEQ = "w3,esc,w3,esc,w4,esc,w4,esc,w4,enter,w4,enter,w4".split(",")

def run_seq(g):
    for s in SEQ:
        if s.startswith("w"): g.advance(float(s[1:]))
        else: g.press(s)

def grab(g):
    p = os.path.join(OUT, "_cursor_tmp.png"); g.shot(p)
    return np.asarray(Image.open(p).convert("L"), dtype=np.int16)

def where(a, b):
    """Bounding box of pixels that changed between two frozen frames."""
    d = np.abs(a - b) > 40
    ys, xs = np.nonzero(d)
    if not len(xs): return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())

def main():
    g = headless.Game(None, lock=True, timeout=120)
    try:
        run_seq(g)
        r = wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        print("client", r.right, r.bottom)
        def move(dx, dy, frames=2):
            headless.u32.PostMessageW(g.hwnd, 0x0200, 0, (((cy + dy) & 0xFFFF) << 16) | ((cx + dx) & 0xFFFF)); g.step(frames)
        for _ in range(12): move(-200, -200)
        g.step(4); prev = grab(g)
        for dx, frames in [(10, 2), (10, 2), (20, 2), (40, 2), (40, 6), (80, 2), (5, 2), (5, 2)]:
            move(dx, 0, frames); g.step(3); cur = grab(g)
            print("move +%d (then %d frames):" % (dx, frames), "changed box", where(prev, cur))
            prev = cur
        for dy in (20, 40):
            move(0, dy); g.step(3); cur = grab(g)
            print("move y+%d:" % dy, "changed box", where(prev, cur)); prev = cur
        g.shot(os.path.join(OUT, "menu_cursor_end.png"))
    finally:
        g.close()

if __name__ == "__main__":
    main()
