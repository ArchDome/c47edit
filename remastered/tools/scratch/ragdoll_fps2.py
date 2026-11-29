"""Scratch: ragdoll vs frame rate, controlled: C1_4 copy with 47 1.5 m from the HQ lobby guard (test_enforcer's
placement), face him, Uzi (quick key 6), set the frame time, one 0.4 s burst; sample his position every frame 5 s.
python scratch/ragdoll_fps2.py [30 60 144 300]"""
import os, sys, struct, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, TOOLS)
import headless, place_near_guard
from test_quick_items import ASI
import numpy as np
fpss = [int(a) for a in sys.argv[1:]] or [30, 60, 144, 300]
u32 = headless.u32
src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
path, rel = headless.cached_level("C1_HongKong", lambda p: place_near_guard.run("RedDragonMemberTriadHQLobby2", "NoGoTraidHQ1", dst=p),
                                  key=("ragdoll_lobby",), depends=[src])
try:
    for fps in fpss:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
        try:
            g.advance(1.5)
            h = np.array(g.hero_pos())
            others = [t for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - h) > 60]
            guard = min(others, key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
            p0 = np.array(g.hero_pos()); g.hold("back", 0.3); dd = np.array(g.hero_pos()) - p0
            off = math.degrees(math.atan2(-dd[2], -dd[0])) - g.hero_yaw()
            def he():
                h = np.array(g.hero_pos()); gp = np.array(g.char_pos(guard))
                return (math.degrees(math.atan2(gp[2] - h[2], gp[0] - h[0])) - (g.hero_yaw() + off) + 180) % 360 - 180
            for _ in range(60):
                e = he()
                if abs(e) < 2: break
                u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
                g.turn(-e * 4, 0); g.step(4)
                if abs(he()) > abs(e): g.turn(e * 8, 0); g.step(4)
            g.press("6"); end = time.time() + 2.0
            while time.time() < end: g.step(1); time.sleep(0.01)
            g.advance(2.0)
            gap = float(np.linalg.norm((np.array(g.char_pos(guard)) - np.array(g.hero_pos()))[[0, 2]]))
            gp0 = np.array(g.char_pos(guard))
            dt = 1.0 / fps; g.p.write(g._vdt, struct.pack("<d", dt))
            u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
            u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320)
            pts = []
            for k in range(int(5.0 / dt)):
                g.step(1)
                if k == int(0.4 / dt): u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
                pts.append(np.array(g.char_pos(guard)))
            P = np.array(pts); st = np.linalg.norm(np.diff(P, axis=0), axis=1)
            mv = next((i for i, s in enumerate(st) if s > 0.5), None)
            print("%4d fps: gap %.0f cm, aim err %.1f | body travel %.0f cm, ends %.0f cm away horizontally (y %+.0f), "
                  "first move at %s s, last 1 s %.1f cm" % (fps, gap, he(), st.sum(), np.linalg.norm((P[-1] - gp0)[[0, 2]]),
                  P[-1][1] - gp0[1], "%.2f" % (mv * dt) if mv is not None else "never", st[-int(1.0 / dt):].sum()), flush=True)
            g.shot(os.path.join(TOOLS, "test-results", "ragdoll2_%d.png" % fps))
        finally:
            g.close()
finally:
    if os.path.exists(path): os.remove(path)
