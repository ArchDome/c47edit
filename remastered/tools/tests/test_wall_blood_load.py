"""Automated headless test: blood stains on walls (feature wall_blood) and a quicksave / load, a level restart by the
engine's own route. C1_2 from the menu (a load needs that route), F5, stains made with injected hits on the walls round
47, F9: after the load no stain is left (like bullet holes), the game lives, and a new hit makes a new stain (the picture
is found again in the new copy of the level). --stock: [WallBlood] off, expected FAIL.   exit 0 = pass"""
import os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import numpy as np
import headless
import test_checkpoint as tc, test_saves as ts
import test_wall_blood as W

RUN_ALONE = True
MUTATE = [("feature_off", "wall_blood"), ("feature_off", "saves")]

def spray(r):
    """Hits from 47's chest in 12 directions: marks alive afterwards."""
    g = r.g; p = np.array(g.hero_pos()) + [0, 30.0, 0]
    for a in np.arange(12) * np.pi / 6: r.hit(p, (np.sin(a), -0.25, np.cos(a)), 5, 5.0, g.p.u32(g.hero() - 4)); g.step(2)
    return r.dbg()[16]

def main():
    r = W.Rig("load", {"Max": 96}, None, more="[Saves]\nEnabled=1\n")
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    r.g = g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[r.asi], cmds=["god 1", "invisible 1"])
    call = lambda n, *a: g.plugin_call(r.asi, n, a)
    try:
        tc.to_mission(g); tc.wait_ready(g, False); tc.wait_limo(g); call("c47menu_sv_set_difficulty", 1)
        g.press("f5"); g.advance(1.5)
        n = spray(r); W.check("stains before the load", n >= 3, "%d; counters %s %s" % (n, r.dbg(), r.why()))
        loads = (call("c47menu_checkpoint") >> 8) & 0xff; g.advance(1.0); g.take_log(); g.press("f9"); seen = []
        for _ in range(240):
            g.advance(0.25); seen += [l for l in g.take_log() if "cene" in l]
            if any(l.rstrip().endswith("C1_2_Laptop") for l in seen[-3:]): break
        tc.power_briefing(g); end = time.time() + 90; done = False
        while time.time() < end and not done:
            g.advance(0.5); d = call("c47menu_checkpoint"); done = ((d >> 8) & 0xff) > loads and d >> 28 == 0
        g.advance(1.0); g._hero = 0
        W.check("the load was made", done)
        left = r.objects("WallBlood")["WallBlood"]; late = 0             # the count stands still while the load's replay runs
        while r.dbg()[16] and late < 40: g.advance(0.25); late += 1
        W.check("no stain left after the load", left == 0 and r.dbg()[16] == 0, "%d objects; the count was 0 after %.2f s more" % (left, late / 4))
        n = spray(r); W.check("new stains in the new copy of the level", n >= 3 and r.dbg()[17] == 1, str(n))
        g.advance(2); W.check("the game lives", g.alive())
    finally:
        g.close(); shutil.rmtree(ts.SAVES, ignore_errors=True)
    print("PASS" if W.ok else "FAIL"); sys.exit(0 if W.ok else 1)

if __name__ == "__main__":
    main()
