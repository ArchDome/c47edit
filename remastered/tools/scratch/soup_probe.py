"""Probe (saves, poison dinner): with the soup test copy, what is in 47's inventory 20 s in, and do script prints reach
the log (RRTEST soup)?"""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
import test_saves_c1_4 as t14
import test_saves_poison_dinner as P
P.install_copy()
g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[tc.ASI])
try:
    t14.to_level(g); g.capture_log()
    log = []
    for i in range(25):
        tc.run(g, 1.0); log += g.take_log()
    print("inventory:", [(n, r) for _, n, r in tc.inventory(g)])
    pr = [l.strip()[-100:] for l in log if "] : " in l]
    print("%d log lines, %d script prints; first:" % (len(log), len(pr))); [print("  ", l) for l in pr[:15]]
    print("RRTEST:", [l for l in log if "RRTEST" in l][:5])
finally:
    g.close(); P.restore()
