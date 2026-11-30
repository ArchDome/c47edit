"""Probe: first-person look left/right with the full shipped plugin set (real ASI loader, sound=True) and small,
realistic mouse moves per frame. Prints view yaw (c47menu_fpview) and 47's yaw per phase."""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from pe_util import Bin

def wrap(a): return (a + 180) % 360 - 180
ASI = os.path.join(headless.GAME, "scripts", "c47menu.asi")
LEVEL = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "C1_HongKong/C1_2.zip"
PX = int(os.environ.get("PX", "4"))

g = headless.Game(LEVEL, lock=True, cmds=["god 1"], sound=True)
try:
    g.advance(2)
    b = Bin(ASI); va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_fpview"] - b.base
    fv = lambda: struct.unpack("<16f", g.p.read(va, 64))
    vyaw = lambda: (lambda v: math.degrees(math.atan2(v[2], v[0])))(fv())
    r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
    cx, cy = r.right // 2, r.bottom // 2
    headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
    def mouse(dx, frames, key=None):
        if key: g.key_down(key)
        for _ in range(frames):
            headless.u32.PostMessageW(g.hwnd, 0x0200, 0, (cy << 16) | ((cx + dx) & 0xffff)); g.step(1)
        if key: g.key_up(key)
        g.step(5)
    def phase(tag, dx, frames, key=None):
        v0, h0, p0 = vyaw(), g.hero_yaw(), g.hero_pos()
        mouse(dx, frames, key)
        p1 = g.hero_pos()
        mv = math.hypot(p1[0] - p0[0], p1[2] - p0[2])
        wd = math.degrees(math.atan2(p1[2] - p0[2], p1[0] - p0[0])) if mv > 5 else float("nan")
        print("%-28s view %+7.1f  47 %+7.1f  moved %5.0f cm  walk dir - view %+6.1f   mouseCtl %d" % (
            tag, wrap(vyaw() - v0), wrap(g.hero_yaw() - h0), mv, wrap(wd - vyaw()), g.p.read(g.hero() + 0x900, 1)[0]))
    print("frames counter", fv()[12])
    phase("stock view, mouse", PX, 60)
    g.press("v"); g.advance(1.0); g.press("v"); g.advance(2.0)
    print("frames counter", fv()[12])
    phase("FP still, mouse +", PX, 60)
    phase("FP still, mouse -", -PX, 60)
    phase("FP walking, no mouse", 0, 30, "forward")
    phase("FP walking, mouse +", PX, 60, "forward")
    phase("FP strafe right", 0, 30, "right")
    g.shot(os.path.join(TOOLS, "test-results", "cam_fp_probe.png"))
finally:
    g.close()
