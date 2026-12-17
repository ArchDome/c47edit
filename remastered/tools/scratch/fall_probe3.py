"""Soak bug C probe 3: 47 moved straight to --spot (x,y,z) in C1_2, F5, F9 [--skip 256: the load leaves 47's placement out]
[--after y: then the probe places 47 at the saved x/z and this y]. 47 sampled after. Muted headless, posted keys only."""
import os, sys, struct, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
for p in (TOOLS, os.path.join(TOOLS, "re"), HERE, os.path.join(TOOLS, "tests")): sys.path.insert(0, p)
import numpy as np, headless
import test_checkpoint as tc, test_saves as ts, test_saves_all_levels as al
def arg(n, d): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
SPOT = tuple(float(v) for v in arg("--spot", "377,-170,-2468").split(","))
def st(g, tag):
    h = g.hero(); piv = struct.unpack("<3f", g.p.read(h + 0x8e8, 12)); hp = struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]
    print("  %-14s pivot %s hp %d" % (tag, np.round(piv), hp)); return piv, hp
def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[tc.ASI], cmds=["giveall"])
    call = lambda n, *a: g.plugin_call(tc.ASI, n, a)
    try:
        tc.to_mission(g); tc.wait_limo(g); call("c47menu_sv_set_difficulty", 0)
        tc.move(g, g.hero(), (SPOT[0], SPOT[1] + float(arg("--drop", "0")), SPOT[2]))
        for k in range(3): tc.run(g, 1.0); st(g, "moved +%ds" % (k + 1))
        g.press("f5"); tc.run(g, 2.0); sv = st(g, "after F5")[0]
        if "--skip" in sys.argv: call("c47menu_sv_skip", int(arg("--skip", "0")))
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9"); tc.run(g, 0.3)
        print("load done", al.wait_load(g, call, loads0, "C1_2", True, [0]) and g.alive()); g._hero = 0
        st(g, "load +0")
        if "--after" in sys.argv:
            tc.move(g, g.hero(), (sv[0], float(arg("--after", "0")), sv[2])); print("  placed by the probe at y", arg("--after", "0"))
        for k in range(8): tc.run(g, 0.5); st(g, "+%.1fs" % ((k + 1) * 0.5))
        print("RESULT", "FELL" if st(g, "end")[1] <= 0 else "OK")
    finally:
        g.close()
if __name__ == "__main__": main()
