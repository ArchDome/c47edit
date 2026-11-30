"""Probe: put 47 at (x, y, z) in a C1_4 copy and take 4 screenshots turning ~90 deg each. usage: look_at.py x y z tag"""
import os, sys, shutil
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(T, "re")); sys.path.insert(0, T)
import headless, testcopy
import numpy as np

def main():
    x, y, z = (float(v) for v in sys.argv[1:4]); tag = sys.argv[4] if len(sys.argv) > 4 else "look"
    def build(p):
        shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), p)
        testcopy.place_hero(p, np.array([x, y, z]))
    path, rel = headless.cached_level("C1_HongKong", build, key=("look_at", x, y, z),
                                      depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")])
    out = os.path.join(T, "..", "test-results"); os.makedirs(out, exist_ok=True)
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"])
        try:
            g.advance(1.0)
            print("47 at", np.round(g.hero_pos()), "yaw", round(g.hero_yaw()))
            for i in range(4):
                g.advance(0.5)
                f = os.path.join(out, "%s_%d.png" % (tag, i)); g.shot(f)
                print(f, "yaw", round(g.hero_yaw()))
                g.turn(2800); g.advance(1.0)
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)

if __name__ == "__main__":
    main()
