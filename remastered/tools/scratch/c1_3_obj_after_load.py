"""C1_3: load the checkpoint made after 'red' (RedDragonMemberKilled was accomplished when it was saved) and read the
objective table at +0 .. +30 s of game time. Does the kill objective come back after a load? Reads only."""
import os, sys, time
import numpy as np
HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "re")
sys.path.insert(0, HERE)
import walklib
OUT = r"J:\GameDev\C47\tools\test-results\playthrough"
SAVES = os.path.join(HERE, "headless_runs", "play_c13", "saves")
logf = open(os.path.join(OUT, "C1_3_%s_obj_after_load.log" % time.strftime("%Y-%m-%d_%H%M")), "w", encoding="utf-8")


def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); logf.write(s + "\n"); logf.flush()


lv = walklib.Level("C1_3")
g, call = walklib.start_game(lv.name)
w = walklib.Walk(g, call, lv.zip, log=log); w.lv = lv
try:
    log("before the load:", w.objectives())
    walklib.restore(w, call, SAVES, "red")
    t0 = w.t()
    for k in range(8):
        log("+%.0f s: objectives %s; RedDragonMember dead %s at %s; 47 at %s" % (
            w.t() - t0, w.objectives(), w.dead("RedDragonMember"), np.round(w.cpos("RedDragonMember")), np.round(w.pos())))
        g.advance(4.0)
finally:
    try: g.close()
    except Exception: pass
    logf.close()
