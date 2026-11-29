"""Does 47's rendered body turn smoothly or in 30 Hz steps?

python re/turn_model_steps.py [--speed 0.1] [--secs 0.8]

While 47 turns on the spot, the follow camera stays put for about the first second, so on screen only 47 moves.
Captures frames in slow motion (game time slowed), drops repeated captures, and for each new frame measures how
much 47's screen region changed against the previous one. Smooth model rotation: every new frame differs; 30 Hz
stepping: changes only every ~33 ms of game time with identical frames in between.
"""
import argparse, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import headless

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--level", default="C1_4"); ap.add_argument("--speed", type=float, default=0.1)
    ap.add_argument("--secs", type=float, default=0.8)
    a = ap.parse_args()
    g = headless.Game(a.level, cmds=["god 1"], res="640x480")
    caps = []
    try:
        time.sleep(2)
        g.speed(a.speed); g.key_down("turnleft"); t0 = g.time()
        while g.time() - t0 < a.secs:
            t = g.time() - t0
            caps.append((t, np.asarray(g.shot().convert("L"), dtype=np.int16)))
        g.key_up("turnleft"); g.speed(1.0)
    finally:
        g.close()
    h, w = caps[0][1].shape
    body = (slice(int(h * 0.55), h), slice(int(w * 0.3), int(w * 0.7)))     # 47 from behind
    sky = (slice(0, int(h * 0.4)), slice(0, w))                                 # background
    rows = []; prev = caps[0]
    for t, im in caps[1:]:
        dbody = np.abs(im[body] - prev[1][body]).mean(); dsky = np.abs(im[sky] - prev[1][sky]).mean()
        rows.append((t, t - prev[0], dbody, dsky)); prev = (t, im)
    print("%d captures over %.2f s game time" % (len(caps), caps[-1][0]))
    print("  t(ms)  dt(ms)  body-diff  background-diff")
    for t, dt, db, ds in rows: print("%7.1f %6.1f %9.2f %9.2f" % (t * 1000, dt * 1000, db, ds))
    moved = [r for r in rows if r[2] > 0.05]
    if len(moved) > 1:
        iv = np.diff([r[0] for r in moved]) * 1000
        print("body changed on %d of %d captures; median gap between changes %.1f ms game time" % (len(moved), len(rows), np.median(iv)))

if __name__ == "__main__":
    main()
