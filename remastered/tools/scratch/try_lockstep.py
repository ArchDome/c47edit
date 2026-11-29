"""Scratch: lockstep. Exact frame stepping, and are two runs with the same per-frame input identical?"""
import os, sys, struct, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re"))
import headless

def run():
    g = headless.Game("C1_4", cmds=["god 1"], lock=True)
    try:
        pass
        t0 = g.time(); g.step(30); t1 = g.time()
        wall = time.time(); g.step(300); wall = time.time() - wall
        g.key_down("forward"); g.step(45); g.key_up("forward")
        g.key_down("turnleft"); g.step(20); g.key_up("turnleft"); g.step(30)
        pos = g.hero_pos(); yaw = g.hero_yaw()
        rng = g.p.u32(g.sysinterface() + headless.RNG_STATE)
        return (round(t1 - t0, 6), round(wall, 2), [round(v, 3) for v in pos], round(yaw, 3), rng, round(g.time(), 4))
    finally:
        g.close()

for k in range(3):
    print(run())
