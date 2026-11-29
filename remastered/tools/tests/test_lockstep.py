"""Automated headless test: lockstep runs are repeatable (headless Game(lock=True): every frame waits for step(),
fixed 1/30 s per frame, random numbers seeded from game time).

Two games at once get the same per-frame input (walk forward 45 frames, turn 20, wait 30); 47 must end at the same
position and facing in both, and 30 frames must be exactly 1.0 s of game time.
(Level loading may finish one 8-frame startup chunk apart, so the absolute game time is not compared.)
"""
import os, sys, threading
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

def run(out, k):
    g = headless.Game("C1_4", cmds=["god 1"], lock=True)
    try:
        t0 = g.time(); g.step(30); t1 = g.time()
        g.step(60)
        g.key_down("forward"); g.step(45); g.key_up("forward")
        g.key_down("turnleft"); g.step(20); g.key_up("turnleft"); g.step(30)
        out[k] = (round(t1 - t0, 6), tuple(round(v, 2) for v in g.hero_pos()), round(g.hero_yaw(), 2))
    finally:
        g.close()

def main():
    out = {}
    ts = [threading.Thread(target=run, args=(out, k)) for k in range(2)]
    for t in ts: t.start()
    for t in ts: t.join()
    for k in sorted(out): print("run %d: 30 frames = %.6f s, 47 at %s facing %.2f" % ((k,) + out[k]))
    ok = len(out) == 2 and out[0] == out[1] and out[0][0] == 1.0 and out[0][1] != (0, 0, 0)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
