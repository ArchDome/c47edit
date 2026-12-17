"""Probe (fp-jitter): what gives a bullet its direction in a third-person view - 47's heading or the camera's?
C1_2, Silverballer drawn, classic third-person view. While the mouse turns 47 (camera easing after him), fire and trace the
projectile's first raycast (scene vfunc 0x3c0 from 0xfdd7123: ray = origin xyz + direction xyz) like test_first_person_aim;
print the bullet's yaw / elevation next to 47's yaw and the camera view's yaw (c47menu_fpview)."""
import math, os, struct, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, watch
os.environ["C47_CRASHLOG"] = "0"
from headless import u32, wintypes, ctypes
import numpy as np
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def main():
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall", "invisible 1"], plugins=[ASI])
    try:
        g.advance(2)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
        for _ in range(3): g.press("pagedown"); g.step(3)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
        from pe_util import Bin
        b = Bin(ASI); va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_fpview"] - b.base
        si = g.sysinterface(); scene = g.p.u32(g.p.u32(si + 0x59) + 0x10a); fn = g.p.u32(g.p.u32(scene) + 0x3c0)
        shot_ret = g.p.modules()["hitmandlc.dlc"] + (0xfdd7123 - 0xfcc0000)
        ang = lambda x, z: math.degrees(math.atan2(z, x))
        for tag, turn in (("standing", 0), ("turning right", 400), ("turning left", -400)):
            res = []
            t = threading.Thread(target=lambda: res.extend(watch.trace_calls(g.pid, fn, nargs=3, secs=2.5, deref=(0, 24))))
            t.start(); time.sleep(0.6)
            views = []
            u32.PostMessageW(g.hwnd, 0x0201, 1, c)
            for i in range(14):
                if turn: g.turn(turn // 14 * 3, 0, steps=1)
                g.step(2)
                v = struct.unpack("<16f", g.p.read(va, 64)); views.append((ang(v[0], v[2]), g.hero_yaw()))
            u32.PostMessageW(g.hwnd, 0x0202, 0, c)
            t.join()
            rays = [struct.unpack("<6f", ray) for ret, a, e, ray in res if ret == shot_ret]
            print(tag, "rays", len(rays))
            for ray in rays[:3]:
                d = ray[3:]
                print("   bullet yaw %.1f elev %.1f" % (ang(d[0], d[2]), math.degrees(math.atan2(d[1], math.hypot(d[0], d[2])))))
            print("   view yaw / 47 yaw per frame:", [(round(a), round(math.degrees(h)) if abs(h) < 7 else round(h)) for a, h in views])
            g.advance(1)
    finally:
        g.close()

if __name__ == "__main__":
    main()
