"""Coordinator 2026-12-12: can a REAL (completed) close kill leave 47 inside the floor? C1_2 with "invisible 1" (nobody
reacts), for --n victims near 47: 47 placed behind one, the item taken (--how wire|knife), fire held --hold s, then
--wait s. 47's height (+0x8ec, feet) on the floor before the strike vs after the kill, and after a short walk.
Muted headless, posted keys only."""
import os, sys, struct, shutil, random
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
for p in (TOOLS, os.path.join(TOOLS, "re"), HERE, os.path.join(TOOLS, "tests")): sys.path.insert(0, p)
sys.argv += ["--levels", "C1_2"]
import numpy as np, headless
import test_playthrough_messy as M
import test_checkpoint as tc, test_saves as ts, test_saves_all_levels as al
def arg(n, d): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
HOW = arg("--how", "wire"); N = int(arg("--n", "3")); HOLD = float(arg("--hold", "4")); WAIT = float(arg("--wait", "7"))
ITEM = {"wire": "PianoWire", "knife": "Knife"}[HOW]
def y(g): g._hero = 0; return struct.unpack("<f", g.p.read(g.hero() + 0x8ec, 4))[0]
def main():
    M.write_plugin("C1_2"); shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[M.ASI], cmds=["giveall", "invisible 1"])
    c = M.Ctx(g); c.level = "C1_2"; c.saved_fire = False; c.spotted_at = 0.0; M.R.level = "C1_2"
    M.keep_alive(c)
    try:
        M.enter_level(c)
        done = set()
        for k in range(N):
            cands = [(nm, t) for nm, t in M.living(c) if nm not in done and "car" not in nm.lower()]
            near = M.nearest(c, cands)
            if not near: break
            _, nm, t = near[0]; done.add(nm)
            import test_saves_drag as DR
            print("victim %s at %s, world %s" % (nm, np.round(al.pos(g, t)), np.round(al.wpos(g, t))), flush=True)
            M.face_place(g, t, 55.0 if HOW == "wire" else 70.0, behind=True); tc.run(g, 1.5)
            y0 = y(g); p0 = np.array(g.hero_pos())
            took = M.take_item(g, lambda n: n.startswith(ITEM)); tc.run(g, 0.5)
            M.face_place(g, t, 55.0 if HOW == "wire" else 70.0, behind=True); tc.run(g, 0.8)
            y1 = y(g)
            M.mouse(g, HOLD); tc.run(g, WAIT)
            dead = al.dead(g, t); y2 = y(g); p2 = np.array(g.hero_pos())
            tc.run(g, 3.0); y3 = y(g)
            g.hold("back", 1.0); tc.run(g, 1.0); y4 = y(g); p4 = np.array(g.hero_pos())
            print("  took %s; feet y: on the floor %.0f, at the strike %.0f, after the kill %.0f (+3 s %.0f), after a 1 s walk %.0f "
                  "(moved %.0f cm); victim dead %s -> SUNK %.0f cm" % (took, y0, y1, y2, y3, y4, float(np.linalg.norm((p4 - p2)[[0, 2]])),
                  dead, y0 - y3), flush=True)
    finally:
        g.close()
if __name__ == "__main__": main()
