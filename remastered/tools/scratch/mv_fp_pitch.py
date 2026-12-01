"""First person look down/up (playtest 005: "looking far down jumps into 47's chest, FOV seems to zoom"): C1_2,
Silverballer drawn, first person; the mouse moves down (then up) in steps, logging per step the view pitch (c47menu_fpview
row 0), the eye position relative to 47 (fpview pos - hero pos), the camera before our offsets (fpdbg p0) and screenshots.
python tools/scratch/mv_fp_pitch.py [--nogun]   (DY env: px per step, default 40; N env: steps, default 14)"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from headless import u32, wintypes, ctypes
from pe_util import Bin
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(HERE, "fp_pitch"); os.makedirs(OUT, exist_ok=True)
DY = int(os.environ.get("DY", "40")); N = int(os.environ.get("N", "14"))
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall", "invisible 1"], plugins=[ASI])
try:
    g.advance(2)
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
    c = (cy << 16) | cx
    if "--nogun" not in sys.argv:
        for _ in range(3): g.press("pagedown"); g.step(3)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
    g.press("v"); g.advance(1); g.press("v"); g.advance(2)
    u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
    b = Bin(ASI); base = g.p.modules()["c47menu.asi"]
    va = base + b.exports["c47menu_fpview"] - b.base
    def dbg():
        fn = base + b.exports["c47menu_fpdbg"] - b.base
        return [struct.unpack("<f", struct.pack("<I", g.remote.call(fn, (i,))))[0] for i in range(8)]
    def row(tag):
        v = struct.unpack("<16f", g.p.read(va, 64)); h = g.hero_pos()
        pitch = math.degrees(math.asin(max(-1, min(1, v[1]))))
        d = dbg(); my = struct.unpack("<f", g.p.read(g.sysinterface() + 0xa99, 4))[0]
        print("%-6s mouse_y %7.0f pitch %+6.1f  eye-47 (%+6.1f %+6.1f %+6.1f)  p0-47 (%+6.1f %+6.1f %+6.1f)  up_row (%+.2f %+.2f %+.2f)"
              % (tag, my, pitch, v[9] - h[0], v[10] - h[1], v[11] - h[2], d[2] - h[0], d[3] - h[1], d[4] - h[2], v[3], v[4], v[5]))
        g.shot(os.path.join(OUT, "%s.png" % tag))
    row("level")
    for k in range(N):
        for _ in range(4):
            u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy + DY // 4) << 16) | cx); g.step(1)
        g.step(4); row("dn%02d" % k)
    for k in range(2 * N):
        for _ in range(4):
            u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy - DY // 4) << 16) | cx); g.step(1)
        g.step(4); row("up%02d" % k)
finally:
    g.close()
