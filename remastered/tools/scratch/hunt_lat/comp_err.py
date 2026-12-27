"""Compile the hunt AI's scripts in a headless C4_1 and print the compiler's errors.
python comp_err.py [stamp] (stamp: with test_hunt_move's RRDBG line)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); T0 = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(T0, "tests"), T0, os.path.join(T0, "re")]
STAMP = "stamp" in sys.argv; sys.argv = sys.argv[:1]
import headless, gsc, compile_check, test_jungle_chase as J, test_hunt_move as M, rr_hunt_ai
if STAMP: M.stamp(rr_hunt_ai)
path, rel = headless.private_level("C4_ColombianRainForest"); J.make_level(path)
try:
    g = headless.Game(rel.replace("\\", "/"), lock=True, timeout=240)
    try:
        now = set(compile_check.entries(path)); orig = compile_check.entries(os.path.join(compile_check.C47, "mod", "handmade", "C4_ColombianRainForest", "C4_1.zip"))
        print("scripts in memory", g.scripts, "of", len(orig), "precompiled", len(now), flush=True)
        c = gsc.GSC(g.p); c.set_interfaces(c.find_interfaces(("TrackLinkObj", "GeomObj", "Ctrl")))
        for n in ["Scripts\\AllLevels\\std\\Guard.sdl"] + [x for x in orig if x not in now and g.scripts < len(orig)][:3]:
            r = c.compile(n); bad = [l for l in r["log"] if "rror" in l or "abort" in l or "line " in l]
            print(n, "errors", r["errors"], *["\n     " + l[:240] for l in bad[:6]], flush=True)
        c.restore()
    finally: g.close()
finally:
    try: os.remove(path)
    except OSError: pass
