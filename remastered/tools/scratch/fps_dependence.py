"""Scratch: is gameplay frame-rate dependent? Lockstep at a fixed frame time, per fps: 47 walks / runs 1.5 s of game
time (distance), then shoots the nearest door guard (C1_2 lure copy, 47 ~8.5 m away) until he falls; the body's
path is sampled every frame for 4 s (total travel, final distance from where he stood, peak speed, still moving?).
python scratch/fps_dependence.py [30 60 144 300]"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
os.environ["LURE_DY"] = "-60"                       # aim level (at the guard), not at the street
import headless, test_lure
import numpy as np
fpss = [int(a) for a in sys.argv[1:]] or [30, 60, 144, 300]
path, rel = test_lure.build_level()
try:
    for fps in fpss:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[test_lure.ASI])
        try:
            g.advance(2)
            dt = 1.0 / fps
            guard, fire = test_lure.aim(g)
            g.p.write(g._vdt, struct.pack("<d", dt))
            others = [t for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - np.array(g.hero_pos())) > 100]
            gp0s = {t: np.array(g.char_pos(t)) for t in others}
            gp0 = np.array(g.char_pos(guard))
            from test_quick_items import settle
            g.press("6"); settle(g, 2.0)                         # Uzi
            u32 = headless.u32
            u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
            u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320)
            for k in range(int(2.0 / dt)):                      # 2 s burst, sweeping left/right
                g.step(1)
                if k % max(1, int(0.1 / dt)) == 0: g.turn(30 if (k // int(0.5 / dt)) % 2 else -30, 0, steps=1)
            u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
            g.shot(os.path.join(TOOLS, "test-results", "fpsdep_after_shots_%d.png" % fps))
            pts = []
            for _ in range(int(4.0 / dt)): g.step(1); pts.append(np.array(g.char_pos(guard)))
            P = np.array(pts); steps = np.linalg.norm(np.diff(P, axis=0), axis=1)
            p0 = np.array(g.hero_pos()); g.hold("back", 1.5); walk = float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]]))
            p0 = np.array(g.hero_pos()); g.key_down("run"); g.hold("back", 1.5); g.key_up("run")
            run = float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]])); g.advance(0.5)
            print("%4d fps: walk %.0f cm, run %.0f cm | body: travel %.0f cm, ends %.0f cm from his spot, peak %.0f cm/s, "
                  "last-0.5 s motion %.1f cm" % (fps, walk, run, steps.sum(), np.linalg.norm((P[-1] - gp0)[[0, 2]]),
                  steps.max() / dt, steps[-int(0.5 / dt):].sum()), flush=True)
            g.shot(os.path.join(TOOLS, "test-results", "fpsdep_%d.png" % fps))
        finally:
            g.close()
finally:
    if os.path.exists(path): os.remove(path)
