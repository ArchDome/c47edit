"""Owner screenshot (2026-12-09): the C1_4 roof guards RedDragonMemberGuardQ16 / Q17 (the Die-native kills of
test_saves_uzis that keep their stiff death pose after a load). Muted, headless, no mouse. Writes
test-results/roof_guards_{alive,dead,dead2}.png. No arguments."""
import math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
for p in (TOOLS, os.path.join(TOOLS, "re"), os.path.join(TOOLS, "tests"), HERE): sys.path.insert(0, p)
import headless
import test_checkpoint as tc
import test_saves_all_levels as al
import test_syringe as TS
OUT = os.path.join(TOOLS, "test-results")
NAMES = ["RedDragonMemberGuardQ16", "RedDragonMemberGuardQ17"]
g = headless.Game(None, cmds=["god 1", "invisible 1"], lock=True, timeout=240, own_profile=True, plugins=[tc.ASI])
call = lambda name, *a: g.plugin_call(tc.ASI, name, a)
def view(target_pos, dist, ang_deg, name):
    a = math.radians(ang_deg); d = np.array([math.cos(a), 0.0, math.sin(a)])
    spot = np.array(target_pos) - d * dist + np.array([0.0, 5.0, 0.0])
    TS.place_live(g, tuple(float(x) for x in spot), ang_deg); tc.run(g, 1.5)
    print(name, "47 at", np.round(g.hero_pos()), "target", np.round(target_pos))
    g.shot(os.path.join(OUT, name))
try:
    al.to_level(g, al.ROW["C1_4"], True); call("c47menu_sv_set_difficulty", 0)
    for i in range(6):
        if not (call("c47menu_sv_state") >> 1) & 1: break
        g.press("esc"); tc.run(g, 5.0)
    tc.run(g, 3.0)
    cs = tc.chars(g)
    ps = [np.array(g.char_pos(cs[n])) for n in NAMES if n in cs]
    print("roof guards:", {n: np.round(g.char_pos(cs[n])) for n in NAMES if n in cs})
    mid = sum(ps) / len(ps)
    def ring(tag):
        for k in range(8):
            a = math.radians(k * 45); d = np.array([math.cos(a), 0.0, math.sin(a)])
            spot = mid - d * 330 + np.array([0.0, 5.0, 0.0])
            TS.place_live(g, tuple(float(x) for x in spot), k * 45.0); tc.run(g, 1.5)
            y = float(g.hero_pos()[1]); print(tag, k * 45, "47 y", round(y))
            if abs(y - 800) < 60: g.shot(os.path.join(OUT, "roof_%s_%03d.png" % (tag, k * 45)))
    ring("alive")
    for n in NAMES:
        if n in cs: al.kill(g, cs[n])
    tc.run(g, 6.0)
    ring("dead")
finally:
    g.close()
