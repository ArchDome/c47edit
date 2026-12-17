"""C0_1: put 47 (his own suit) near the guard Personnel at the end and watch what happens (the knockout flow). RUN_ALONE."""
import os, sys, math, struct, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, os.path.join(TOOLS, "tests", "walkthrough"))
import headless
import numpy as np
import test_checkpoint as tc, test_saves as ts, test_saves_all_levels as A
import test_saves_motion_a2 as M
g = headless.Game(None, cmds=[], lock=True, timeout=240, own_profile=True, plugins=[A.ASI])
call = lambda name, *a: g.plugin_call(A.ASI, name, a)
try:
    A.to_level(g, A.ROW["C0_1"], False)
    call("c47menu_sv_set_difficulty", int(os.environ.get("DIFF", "0")))
    tc.run(g, 40.0)
    allc = tc.chars(g); print("ALL", {nm: (A.skeleton(g, t), A.dead(g, t), None if A.pos(g, t) is None else [round(float(x)) for x in A.pos(g, t)]) for nm, t in allc.items()})
    cs = {nm: t for nm, t in allc.items() if A.dead(g, t) is False}; sp = M.spots(g, cs)
    for nm in cs: print("  ", nm, None if sp[nm] is None else [round(float(x)) for x in sp[nm]])
    guard = [nm for nm in cs if "Personnel" in nm or "Personel" in nm]
    print("guards", guard)
    if not guard: raise SystemExit
    gp = sp[guard[0]]
    h = g.hero(); print("hero hp", g.p.u32(h + 0x3024))
    off = np.array([float(os.environ.get("DX", "300")), 0.0, 0.0])
    p = gp + off
    yaw = math.radians(math.degrees(math.atan2(-off[2], -off[0])) - 180.0); c, s = math.cos(yaw), math.sin(yaw)
    m = struct.pack("<9f", c, 0, s, 0, 1, 0, -s, 0, c)
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *[float(x) for x in p]) + bytes(4))), this=h)
    g.take_log()
    for i in range(24):
        tc.run(g, 5.0)
        hp = g.p.u32(g.hero() + 0x3024) if g.hero() else None
        print("t=%3d hp=%s hero=%s" % (i * 5, hp, g.hero_pos()), [l.rstrip()[-100:] for l in g.take_log()[-3:]])
        if i in (1, 6, 12): g.shot(os.path.join(TOOLS, "test-results", "c01ko_%d.png" % i))
finally:
    try: g.close()
    except Exception: pass
    shutil.rmtree(ts.SAVES, ignore_errors=True)
