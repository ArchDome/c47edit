"""Probe: camera modes (U) and distances (N) with the shipped plugins (real ASI loader)."""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from pe_util import Bin
import numpy as np

def wrap(a): return (a + 180) % 360 - 180
headless.Game.KEYS["u"] = (0x55, 0x16); headless.Game.KEYS["n"] = (0x4E, 0x31)
SC = os.path.join(headless.GAME, "scripts")
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], sound=True)
try:
    g.advance(2)
    mods = g.p.modules()
    def exp(dll, name):
        b = Bin(os.path.join(SC, dll)); return mods[dll] + b.exports[name] - b.base
    mc, tc = exp("c47menu.asi", "c47menu_cam"), exp("c47turn.asi", "c47turn_cam")
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    cam = None
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        try:
            if g.p.cstr(g.p.u32(int(p) + 0x34), 16) == "MouseConCam": cam = int(p); break
        except OSError: pass
    r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
    headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
    def cam_rel():
        c = np.array(struct.unpack("<3f", g.p.read(cam + 8, 12))); h = np.array(g.hero_pos())
        o = c - h; return math.degrees(math.atan2(o[2], o[0])), math.hypot(o[0], o[2]), o[1]
    def show(tag):
        m = struct.unpack("<8I", g.p.read(mc, 32)); t = struct.unpack("<8I", g.p.read(tc, 32))
        f = lambda u: struct.unpack("<f", struct.pack("<I", u))[0]
        a, d, y = cam_rel()
        print("%-26s 47 yaw %7.1f  cam bearing %7.1f dist %4.0f up %4.0f | menu mode %d view %d dist %.0f | turn ORB %+6.1f drop %d align %d frames %d hh %.1f ch %.1f"
              % (tag, g.hero_yaw(), a, d, y, m[0], m[1], f(m[3]), f(t[2]), t[3], t[4], t[5], f(t[6]), f(t[7])))
    def mouse(dx, frames):
        for _ in range(frames):
            headless.u32.PostMessageW(g.hwnd, 0x0200, 0, (cy << 16) | ((cx + dx) & 0xffff)); g.step(1)
        g.step(5)
    show("start (classic)")
    mouse(20, 30); show("classic mouse +600")
    g.press("u"); g.step(3); show("U -> unlocked")
    mouse(40, 30); show("unlocked mouse +1200")
    mouse(40, 30); show("unlocked mouse +1200 more")
    g.shot(os.path.join(TOOLS, "test-results", "cam_unlocked_face.png"))
    p0 = np.array(g.hero_pos()); g.hold("forward", 1.0); g.step(5); p1 = np.array(g.hero_pos())
    show("unlocked walk W 1 s")
    print("   walked %.0f cm towards %.1f deg" % (np.linalg.norm((p1 - p0)[[0, 2]]), math.degrees(math.atan2(p1[2] - p0[2], p1[0] - p0[0]))))
    mouse(-30, 20); show("unlocked mouse -600")
    g.hold("forward", 1.0); g.step(5); show("unlocked walk W again")
    g.press("n"); g.advance(1.5); show("N -> medium"); g.shot(os.path.join(TOOLS, "test-results", "cam_dist_medium.png"))
    g.press("n"); g.advance(1.5); show("N -> far"); g.shot(os.path.join(TOOLS, "test-results", "cam_dist_far.png"))
    g.press("u"); g.advance(1.0); show("U -> classic")
    mouse(20, 30); show("classic mouse +600")
    g.press("n"); g.advance(1.5); show("N -> near")
finally:
    g.close()
