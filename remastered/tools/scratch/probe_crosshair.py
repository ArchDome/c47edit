"""Scratch: does anything aim-related follow vertical mouse movement? CrossHair object (by name) world position, 47's
rotation, and the MouseConCam position before/after big vertical mouse moves, with the Silverballer drawn."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from headless import u32, wintypes, ctypes
import numpy as np
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall"])
try:
    g.advance(2)
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
    for _ in range(3): g.press("pagedown"); g.step(3)
    u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    objs = {}
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        try:
            nm = g.p.cstr(g.p.u32(int(p) + 0x34), 24)
            if nm in ("CrossHair", "MouseConCam") or "rosshair" in nm: objs.setdefault(nm, []).append(int(p))
        except OSError: pass
    print({k: [hex(v) for v in vs] for k, vs in objs.items()})
    def state():
        out = {}
        for k, vs in objs.items():
            for i, v in enumerate(vs):
                out["%s%d" % (k, i)] = np.round(struct.unpack("<3f", g.p.read(v + 8, 12)), 1)
        out["si_mouse"] = np.round(struct.unpack("<2f", g.p.read(g.sysinterface() + 0xa95, 8)), 1)
        return out
    for tag, dy in (("start", 0), ("up", -800), ("down", 1600)):
        if dy: g.turn(0, dy); g.step(20)
        print(tag, state())
finally:
    g.close()
