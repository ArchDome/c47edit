"""Soak bug C probe (2026-12-09): F5 where RegularAsianMale_1 walks in C1_2 (pivot y -71, a lower floor), F9 -> 47
dead at y -999883? python scratch/fall_probe.py [--x X --y Y --z Z] [--skip MASK]. Muted headless, posted keys only."""
import os, sys, struct, time, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
for p in (TOOLS, os.path.join(TOOLS, "re"), HERE, os.path.join(TOOLS, "tests")): sys.path.insert(0, p)
import numpy as np, headless
import test_checkpoint as tc, test_saves as ts, test_saves_all_levels as al
def arg(n, d): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
SPOT = (float(arg("--x", -152)), float(arg("--y", -71)), float(arg("--z", -2555)))
ASI = tc.ASI
def st(g, tag):
    h = g.hero()
    piv = struct.unpack("<3f", g.p.read(h + 0x8e8, 12)); hp = struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]
    print("  %-14s hero %#x pivot %s feet %s hp %d" % (tag, h, np.round(piv), np.round(g.hero_pos()), hp)); return piv, hp
def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI], cmds=["giveall"])
    call = lambda n, *a: g.plugin_call(ASI, n, a)
    try:
        tc.to_mission(g); tc.wait_limo(g)
        call("c47menu_sv_set_difficulty", 0)
        cs = tc.chars(g); t = cs.get("RegularAsianMale_1")
        if t: print("RegularAsianMale_1 at", np.round(al.pos(g, t)))
        st(g, "start")
        tc.move(g, g.hero(), SPOT); 
        for k in range(4): tc.run(g, 1.0); st(g, "moved +%ds" % (k + 1))
        if "--walk" in sys.argv: g.hold("up", 1.0); tc.run(g, 1.0); st(g, "walked")
        if "--skip" in sys.argv: print("sv_skip was", call("c47menu_sv_skip", int(arg("--skip", "0"))))
        g.press("f5"); tc.run(g, 2.0); st(g, "after F5")
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9"); tc.run(g, 0.3)
        ok = al.wait_load(g, call, loads0, "C1_2", True, [0]) and g.alive()
        print("load done", ok); g._hero = 0
        for k in range(8): st(g, "load +%.1fs" % (k * 0.5)); tc.run(g, 0.5)
        print("RESULT", "FELL" if st(g, "end")[1] <= 0 else "OK")
    finally:
        g.close()
if __name__ == "__main__": main()
