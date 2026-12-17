"""Scratch (playtest 020 "load speed: untouched ~31 s, with Esc presses ~11 s"): how long a HANDS-OFF F9 load takes
and where the time goes. C1_2, own profile, Normal: F5, 47 moved 6 m, F9, then no key at all from the test. Prints a
timeline (seconds after F9) of the scene pushes / pops, restart.rs state, checkpoint phase, laptop / buttons, and the
end (the replay done = loads counter up, phase 0). Muted, hidden desktop, no mouse.
usage: python load_timeline.py [runs]
"""
import os, sys, time, shutil, ctypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import numpy as np
import headless
import test_checkpoint as tc

ASI = tc.ASI

def buttons(g):
    buf = g.remote.alloc(b"\0" * 400)
    n = g.plugin_call(ASI, "c47menu_shown_buttons", (buf, 400))
    return g.p.cstr(buf, 400) if n else ""

def one():
    saves = os.path.join(headless.GAME, "C47Saves"); shutil.rmtree(saves, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=[ASI])
    call = lambda n, *a: g.plugin_call(ASI, n, a)
    try:
        tc.to_mission(g); tc.wait_ready(g, False); tc.wait_limo(g)
        call("c47menu_sv_set_difficulty", 1)
        g._hero = 0; h = g.hero()
        tc.move(g, h, np.array(g.hero_pos()) + np.array([300.0, 10.0, 150.0])); g.advance(1.0)
        save_pos = np.array(g.hero_pos())
        g.press("f5"); tc.run(g, 1.5)
        tc.move(g, h, save_pos + np.array([-600.0, 10.0, 0.0])); g.advance(1.0)
        l0 = (call("c47menu_checkpoint") >> 8) & 0xff
        g.take_log(); g.press("f9"); t0 = time.time(); last = None; end = None
        while time.time() - t0 < 120:
            tc.run(g, 0.25)
            d = call("c47menu_checkpoint"); rs = call("c47menu_rs") & 0xff
            sc = [l.rstrip().split(")")[-1] for l in g.take_log() if "cene" in l]
            state = (d >> 28, rs, call("c47menu_laptop_up") & 1, buttons(g))
            if sc or state != last:
                print("  %5.1f s  phase %d  restart %d  laptop_up %d  buttons [%s]  %s" % (time.time() - t0, *state, "; ".join(sc)))
                last = state
            if ((d >> 8) & 0xff) > l0 and (d >> 28) == 0: end = time.time() - t0; break
        tc.run(g, 1.0); g._hero = 0
        dist = float(np.linalg.norm(np.array(g.hero_pos()) - save_pos))
        print("  load done after %s s, 47 %.0f cm from the saved spot; death-screen presses %#x" % (None if end is None else "%.1f" % end, dist, call("c47menu_rs_skips")))
        return end
    finally:
        g.close(); shutil.rmtree(saves, ignore_errors=True)

if __name__ == "__main__":
    for i in range(int(sys.argv[1]) if len(sys.argv) > 1 else 1): print("run", i + 1); one()
