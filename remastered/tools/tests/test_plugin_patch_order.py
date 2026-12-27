"""Test: c47turn and c47menu both patch the pickup queue entry 0xfd9b030 (c47turn NoActionBreak refuses 47's pickups while
he strangles; c47menu reports every pickup request: pickup -> third person, PickupHeadFollow).  Whichever installs second must
chain in front of the first one's jmp, so BOTH load orders must work.  Plugin installs race (every plugin waits for
HitmanDlc in its own thread), so the test forces the order with the ini key InstallDelayMs (c47turn.ini [Turn] / c47menu.ini
[Menu], 1500 ms, tests only): run 1 = c47turn first, run 2 = c47menu first.  Each run: 47 gets the pickup message; c47menu must
have seen it (c47menu_pq[4] >= 1, c47menu_cam[14] = 1) and c47turn's action hooks must be in (c47turn_garrote[1] == 1).
`--natural`: no delay in either (the natural order, informational).   exit 0 = pass
"""
import os, shutil, struct, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "scratch"))
import headless
import numpy as np
from pe_util import Bin

RUN_ALONE = True
# tests/mutate.py (audit batch 9): c47turn's half (GA_ON off: no action hooks, c47turn_garrote[1] 0). c47menu's half has
# no switch since a3-camkeys (FirstPerson=0 no longer skips fpq_install, so that mutant survived; a3-review 12-24), and
# the chaining itself has none either.
MUTATE = [("ini", "c47turn", "Garrote", "NoActionBreak", "0")]
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")

def plugins(turn_delay, menu_delay):
    d = os.path.join(headless.RUNS, "patchorder_" + uuid.uuid4().hex[:6]); os.makedirs(d, exist_ok=True)
    for n in ("c47turn.asi", "c47menu.asi"): shutil.copy2(os.path.join(PL, n), d)
    src = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read().splitlines()
    i = next(k for k, l in enumerate(src) if l.strip() == "[Menu]")
    src.insert(i + 1, "InstallDelayMs=%d" % menu_delay)
    open(os.path.join(d, "c47menu.ini"), "w", encoding="latin-1", newline="\r\n").write("\n".join(src) + "\n")
    open(os.path.join(d, "c47turn.ini"), "w").write("[Turn]\nInstallDelayMs=%d\n[Camera]\nPickupHeadFollow=1\n" % turn_delay)
    return [os.path.join(d, "c47turn.asi"), os.path.join(d, "c47menu.asi")]

def run(tag, turn_delay, menu_delay):
    import test_checkpoint as tc
    from world_items_probe import wrappers
    from item_msg_probe import send
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins(turn_delay, menu_delay))
    try:
        g.advance(4); import time; time.sleep(5); g.advance(1); g.press("esc"); g.advance(1)    # real-time wait: the delayed plugin installs 1.5 s late
        mb = Bin(g.plugins[-1]); mbase = g.p.modules()["c47menu.asi"] - mb.base
        tb = Bin(g.plugins[0]); tbase = g.p.modules()["c47turn.asi"] - tb.base
        pq = lambda: struct.unpack("<8I", g.p.read(mbase + mb.exports["c47menu_pq"], 32))
        cam14 = lambda: struct.unpack("<I", g.p.read(mbase + mb.exports["c47menu_cam"] + 56, 4))[0]
        ga = lambda: struct.unpack("<8I", g.p.read(tbase + tb.exports["c47turn_garrote"], 32))
        h = g.hero(); tgt = [w for w in wrappers(g) if w[3] != "ROOT"][0]
        tc.move(g, h, np.array(tgt[4], dtype=float) + np.array([0.0, 5.0, 60.0])); g.advance(1.0)
        send(g, "MSG_PICKUPITEM", tgt[8]); flag = 0
        for _ in range(20): g.step(2); flag = max(flag, cam14())
        p, a = pq(), ga()
        ok = p[4] >= 1 and flag == 1 and a[1] == 1
        print("%-14s pickup requests seen by c47menu %d, pickup flag %d, c47turn action hooks %d  -> %s" % (tag, p[4], flag, a[1] if a[1] < 1 << 31 else -1, "ok" if ok else "BAD"))
        return ok
    finally:
        g.close()

def main():
    ok = True
    if "--natural" in sys.argv: ok = run("natural order", 0, 0)
    else:
        ok = run("c47turn first", 0, 1500) and ok
        ok = run("c47menu first", 1500, 0) and ok
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
