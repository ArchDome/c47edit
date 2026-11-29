"""Scratch: can the menu cursor be moved by writing MousePointer_03's position (+8/+0xc floats)? Main menu: write
Options' position, button down/up at the window centre (no move), expect OptionsScreen to be pushed."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from headless import u32, wintypes, ctypes

PTR_VT = 0x1f3ce0                        # HitmanDlc RVA of the window-object vtable (MousePointer_03's class)
g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True)
try:
    for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):
        g.advance(float(s[1:])) if s.startswith("w") else g.press(s)
    g.capture_log()
    # find MousePointer_* through the engine's object table (as headless.characters() does)
    import numpy as np
    vt = g.p.modules()["hitmandlc.dlc"] + PTR_VT
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    cur = None
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        try:
            if g.p.u32(int(p)) == vt and g.p.cstr(g.p.u32(int(p) + 0x34), 32).startswith("MousePointer"):
                cur = int(p); break
        except OSError: pass
    print("cursor object", hex(cur) if cur else None)
    pos = lambda: struct.unpack("<2f", g.p.read(cur + 8, 8))
    print("before", pos())
    g.p.write(cur + 8, struct.pack("<2f", 497.0, 408.0)); g.step(3)
    print("after write + 3 frames", pos())
    g.shot(os.path.join(TOOLS, "test-results", "cursor_write.png"))
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); centre = ((r.bottom // 2) << 16) | (r.right // 2)
    u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(6)
    g.p.write(cur + 8, struct.pack("<2f", 496.0, 408.0))
    u32.PostMessageW(g.hwnd, 0x0200, 0, centre + 3); g.step(6)           # tiny real move (+3 px ~ +1 cursor px)
    print("after zero move", pos())
    u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(4); u32.PostMessageW(g.hwnd, 0x0202, 0, centre); g.step(6)
    g.advance(2)
    print("after click", pos(), [l.split(")", 1)[-1].strip() for l in g.take_log() if "Scene" in l])
finally:
    g.close()
