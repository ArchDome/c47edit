"""Automated headless test: noise lure (feature noise_lure, tools/rr_lure.py).

C1_2 test copy: 47 starts 9 m from the door guard (RedDragonMember#door0), invisible to the AI ("invisible 1": the
guard cannot see him), Silverballer (silenced) drawn, first person (c47menu, V twice), turned to face the guard and
looking down so the shot hits the street ~4.5 m ahead - about 4.5 m from the guard. One shot. Expected: the guard's
script logs RRLURE and he walks toward the impact (gets >= 1.5 m closer to it within 8 s).
"""
import math, os, struct, subprocess, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from headless import u32, wintypes, ctypes
import numpy as np

RUN_ALONE = True      # mouse aiming: under the full parallel suite mouse input can be lost
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
POST = "RedDragonMember#door0"

def main():
    def build(p):
        subprocess.run([sys.executable, os.path.join(TOOLS, "re", "place_near_post.py"), "C1_HongKong/C1_2.zip", POST,
                        "--dist", "900", "--dx", "0", "--dz", "-1", "--out", p], check=True, capture_output=True)
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    path, rel = headless.cached_level("C1_HongKong", build, key=("lure", POST, 900),
        depends=[src, os.path.join(TOOLS, "re", "place_near_post.py")])
    ok = False
    try:
        cmds = ["god 1", "giveall"] + (["invisible 1"] if os.environ.get("LURE_INVISIBLE", "1") == "1" else [])
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=cmds, plugins=[ASI])
        try:
            g.capture_log(); g.advance(2)
            r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
            act = lambda: (u32.PostMessageW(g.hwnd, 0x001C, 1, 0), u32.PostMessageW(g.hwnd, 0x0006, 1, 0), g.step(2))
            for _ in range(3): g.press("pagedown"); g.step(3)          # giveall list: Silverballer (silenced)
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1.5)
            g.press("v"); g.advance(1); g.press("v"); g.advance(1.5)
            # the guard = the nearest scripted character to the post side; face him by turning until aligned
            h = np.array(g.hero_pos())
            others = [t for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - h) > 100]   # not 47 himself
            guard = min(others, key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
            def heading_err():
                h = np.array(g.hero_pos()); gp = np.array(g.char_pos(guard))
                want = math.degrees(math.atan2(gp[2] - h[2], gp[0] - h[0]))
                # 47's facing: walk direction measured below; yaw + offset
                return (want - (g.hero_yaw() + off) + 180) % 360 - 180
            p0 = np.array(g.hero_pos()); g.hold("forward", 0.3); d = np.array(g.hero_pos()) - p0
            off = math.degrees(math.atan2(d[2], d[0])) - g.hero_yaw()
            for _ in range(40):
                e = heading_err()
                if abs(e) < 3: break
                act(); g.turn(-e * 4, 0); g.step(4)
                if abs(heading_err()) > abs(e): g.turn(e * 8, 0); g.step(4)
            act(); g.turn(0, int(os.environ.get("LURE_DY", "270"))); g.step(10)   # look down ~17 deg: impact ~4.5 m ahead
            gp0 = np.array(g.char_pos(guard)); h = np.array(g.hero_pos())
            print("47 %.0f cm from the guard, heading error %.0f deg" % (np.linalg.norm((gp0 - h)[[0, 2]]), heading_err()))
            g.take_log()
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c)
            # where did the bullet hit? ~4.5 m ahead: estimate from 47 towards the guard
            fwd = (gp0 - h)[[0, 2]]; fwd /= np.linalg.norm(fwd)
            impact = h[[0, 2]] + fwd * 450
            d0 = float(np.linalg.norm(gp0[[0, 2]] - impact)); lured = False; dmin = d0
            for _ in range(16):
                g.advance(0.5)
                lured |= any("RRLURE" in l for l in g.take_log())
                dmin = min(dmin, float(np.linalg.norm(np.array(g.char_pos(guard))[[0, 2]] - impact)))
            print("guard to the impact: %.0f cm at the shot, closest %.0f cm; RRLURE logged %s" % (d0, dmin, lured))
            ok = lured and d0 - dmin >= 150
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
