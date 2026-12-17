"""Soak bug C probe 2: the soak's steps 13-19 by hand in C1_2 - RegularAsianMale_1 (moved to --x/--z first, optional)
killed by the engine path with 47 behind him, 47 beside the body (floor + 100), drags it back, wire in hand, F5, F9.
47 sampled every 0.25 s after the load. Muted headless, posted keys only."""
import os, sys, struct, math, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
for p in (TOOLS, os.path.join(TOOLS, "re"), HERE, os.path.join(TOOLS, "tests")): sys.path.insert(0, p)
import numpy as np, headless
import test_checkpoint as tc, test_saves as ts, test_saves_all_levels as al, test_saves_ragdoll as rgt, test_saves_drag as DR
import test_playthrough_messy as M
def arg(n, d): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
def st(g, tag):
    h = g.hero(); piv = struct.unpack("<3f", g.p.read(h + 0x8e8, 12)); hp = struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]
    print("  %-14s pivot %s hp %d dragging %s" % (tag, np.round(piv), hp, DR.dragging(g))); return piv, hp
def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[M.ASI if os.path.exists(M.ASI) else tc.ASI], cmds=["giveall"])
    asi = M.ASI if os.path.exists(M.ASI) else tc.ASI
    call = lambda n, *a: g.plugin_call(asi, n, a)
    try:
        tc.to_mission(g); tc.wait_limo(g); call("c47menu_sv_set_difficulty", 0)
        t = tc.chars(g)["RegularAsianMale_1"]
        if "--x" in sys.argv:
            tc.move(g, t, (float(arg("--x", 0)), 14.0, float(arg("--z", 0)))); tc.run(g, 1.0)
        print("victim at", np.round(al.pos(g, t)))
        c = M.Ctx(g); c.level = "C1_2"
        M.face_place(g, t, 80.0, behind=True); M.engine_kill(c, t); tc.run(g, 2.0)
        p = DR.wpos(g, t); print("body (lowest particle)", np.round(p)); st(g, "after kill")
        tc.move(g, g.hero(), (float(p[0]) + 70.0, float(p[1]) + M.PIVOT, float(p[2]))); tc.run(g, 0.8); st(g, "beside body")
        DR.drag(g, t); g.hold("back", 2.5); tc.run(g, 0.3); st(g, "dragged"); DR.drag(g, 0); tc.run(g, 4.0); st(g, "let go")
        g.press("f5"); tc.run(g, 2.0); st(g, "after F5")
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9"); tc.run(g, 0.3)
        print("load done", al.wait_load(g, call, loads0, "C1_2", True, [0]) and g.alive()); g._hero = 0
        for k in range(16): st(g, "load +%.2fs" % (k * 0.25)); tc.run(g, 0.25)
        print("RESULT", "FELL" if st(g, "end")[1] <= 0 else "OK")
    finally:
        g.close()
if __name__ == "__main__": main()
