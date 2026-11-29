"""Scratch: the menu window manager keeps the cursor as doubles at +0xd6 (x) / +0xde (y), window pixels
(HitmanDlc 0xfd45550 SetCursorPos: clamp, normalise to +0x106/+0x10e, move MousePointer, hover test).
Find that object in the engine's object table, print its vtable / name, write Options' spot there, click."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from headless import u32, wintypes, ctypes
import numpy as np

g = headless.Game(None, lock=True, timeout=120, own_profile=True)
try:
    for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):
        g.advance(float(s[1:])) if s.startswith("w") else g.press(s)
    g.capture_log()
    g.menu_point(300, 200); g.step(3)
    dlc = g.p.modules()["hitmandlc.dlc"]
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    mgr = None
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            x, y = struct.unpack("<2d", g.p.read(p + 0xd6, 16))
        except OSError: continue
        if abs(x - 300) < 2 and abs(y - 200) < 2:
            vt = g.p.u32(p)
            try: name = g.p.cstr(g.p.u32(p + 0x34), 32)
            except OSError: name = "?"
            print("manager %x vtable dlc+%x name %r pos %.1f,%.1f" % (p, vt - dlc, name, x, y)); mgr = p
    pos = lambda: struct.unpack("<2d", g.p.read(mgr + 0xd6, 16))
    g.p.write(mgr + 0xd6, struct.pack("<d", 497.0)); g.p.write(mgr + 0xde, struct.pack("<d", 408.0)); g.step(6)
    print("after write + 6 frames", pos())
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); centre = ((r.bottom // 2) << 16) | (r.right // 2)
    u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(6)
    u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(4); u32.PostMessageW(g.hwnd, 0x0202, 0, centre); g.step(6)
    g.advance(2)
    print("after click", [l.split(")", 1)[-1].strip() for l in g.take_log() if "Scene" in l])
finally:
    g.close()
