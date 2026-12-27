"""A clip for the owner's tablet (about 25 s): the four objectives are done, 47 walks round the corner to his own car and leaves in it.
  python tools/re/clip_own_car.py     -> tools/test-results/clips/own_car.mp4   (one hidden game, C1_4, the plugin's end screen at the end)
Real keys (forward and the mouse); the guards do not see him. Exit 0 = the mission ended as a success, no picture missed, under 25 MB."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
for p in (TOOLS, HERE, os.path.join(TOOLS, "tests")): sys.path.insert(0, p)
import numpy as np
import headless, test_checkpoint as tc, test_saves_c1_4 as t4, test_saves_scene as tss, test_own_car as T
from clip_lei_gate import Film, SIZE
from test_suspicion import place
OUT = os.path.join(TOOLS, "test-results", "clips", "own_car.mp4")


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True); rec = None; ok = False
    lv = T.L.open_level(os.path.join(T.BUILD, "C1_HongKong", "C1_4.zip"), T.BUILD); start = np.array(T.L.get_pos(lv, T.L.parent_of(lv, T.L.find_path(lv, T.R.START))))
    (cx, cz), rows = T.R.place((start[0], start[2])); mid = np.array([cx, start[1], cz]); away = start + np.array([-600.0, 0.0, 1100.0])
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[tc.ASI], res="%dx%d" % SIZE); call = lambda n, *a: g.plugin_call(tc.ASI, n, a)
    done = lambda: bool(call("c47menu_rating_screen") & 1)
    try:
        t4.to_level(g); call("c47menu_sv_set_difficulty", 0); tc.run(g, 3.0); g.cmd("god 1"); g.cmd("invisible 1"); g.cmd("infotext 0")
        deg = lambda a, b: math.degrees(math.atan2(b[2] - a[2], b[0] - a[0]))
        place(g, away); g.advance(1.5)
        for n in T.FLAGS: tss.set_(g, n, 1)
        place(g, away, deg(away, mid)); g.advance(1.5); rec = Film(g, OUT, every=1, fps=30, size=SIZE); g.advance(1.5); g.key_down("forward"); last = np.array(g.hero_pos()); end = g.time() + 25
        while g.time() < end and not done(): g.advance(0.25)
        g.key_up("forward"); ok = done(); print("mission over %s, 47 at %s" % (ok, np.array(g.hero_pos()).round())); g.advance(7.0)
    finally:
        if rec: ok = bool(rec.finish()) and rec.fails == 0 and ok
        g.close()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)


if __name__ == "__main__": main()
