"""Scratch: ragdoll vs frame rate, controlled: 47 walks up to ~2.5 m from the C1_2 door guard (lure test copy), takes
the Uzi and fires one short burst (0.3 s) at him; the frame time is set just before the shot.
The body is sampled every frame for 4 s: travel, final distance from where he stood, settled or not.
python scratch/ragdoll_fps.py [30 60 144 300]"""
import os, shutil, struct, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
os.environ["LURE_DY"] = "-40"
import headless, test_lure
from test_quick_items import settle
import numpy as np
fpss = [int(a) for a in sys.argv[1:]] or [30, 60, 144, 300]
d = os.path.join(TOOLS, "test-results", "ragdoll_plugin"); os.makedirs(d, exist_ok=True)
shutil.copy2(test_lure.ASI, d)
with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\nQuick4Key=55\nQuick4=GunSawnOffShotgun\n")
path, rel = test_lure.build_level()
u32 = headless.u32
try:
    for fps in fpss:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1", "giveall"],
                          plugins=[os.path.join(d, "c47menu.asi")])
        try:
            g.advance(2)
            guard, fire = test_lure.aim(g)
            for _ in range(40):                                  # walk up to ~2.5 m
                gap = float(np.linalg.norm((np.array(g.char_pos(guard)) - np.array(g.hero_pos()))[[0, 2]]))
                if gap < 260: break
                g.hold("forward", 0.15)
            # target = the guard nearest to 47 NOW; heading from 47's yaw + the walk-direction offset (as the test's aim)
            h = np.array(g.hero_pos())
            others = [t for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - h) > 60]
            guard = min(others, key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
            p0 = np.array(g.hero_pos()); g.hold("back", 0.2); dd = np.array(g.hero_pos()) - p0
            off = math.degrees(math.atan2(-dd[2], -dd[0])) - g.hero_yaw()     # walked backwards: facing = -dd
            def he():
                h = np.array(g.hero_pos()); gp = np.array(g.char_pos(guard))
                want = math.degrees(math.atan2(gp[2] - h[2], gp[0] - h[0]))
                return (want - (g.hero_yaw() + off) + 180) % 360 - 180
            for _ in range(60):
                e = he()
                if abs(e) < 1.5: break
                u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
                g.turn(-e * 4, 0); g.step(4)
                if abs(he()) > abs(e): g.turn(e * 8, 0); g.step(4)
            gap = float(np.linalg.norm((np.array(g.char_pos(guard)) - np.array(g.hero_pos()))[[0, 2]]))
            e = he()
            g.press("6"); settle(g, 2.0)                         # Uzi
            gp0 = np.array(g.char_pos(guard))
            g.p.write(g._vdt, struct.pack("<d", 1.0 / fps)); dt = 1.0 / fps
            u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320)
            n_hold = int(0.3 / dt)                               # short burst
            pts = []
            for k in range(int(5.0 / dt)):
                g.step(1)
                if k == n_hold: u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
                pts.append(np.array(g.char_pos(guard)))
            P = np.array(pts); steps = np.linalg.norm(np.diff(P, axis=0), axis=1)
            moved_at = next((i for i, s in enumerate(steps) if s > 0.5), None)
            print("%4d fps: gap %.0f cm, heading err %.1f | body travel %.0f cm, ends %.0f cm from his spot (y %+.0f), "
                  "falls at %s s, last 1 s motion %.1f cm" % (fps, gap, e, steps.sum(), np.linalg.norm((P[-1] - gp0)[[0, 2]]),
                  P[-1][1] - gp0[1], "%.2f" % (moved_at * dt) if moved_at is not None else "never",
                  steps[-int(1.0 / dt):].sum()), flush=True)
            g.shot(os.path.join(TOOLS, "test-results", "ragdoll_%d.png" % fps))
        finally:
            g.close()
finally:
    if os.path.exists(path): os.remove(path)
