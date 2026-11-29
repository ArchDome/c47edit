"""Scratch: is the "Sneak_Ambient" pattern push (HitmanDlc 0xfdddd23) executed while 47 sneaks in place / walks?
Execution breakpoint counts per phase."""
import os, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, watch, pe_util
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"])
try:
    g.advance(2)
    dlc = g.p.modules()["hitmandlc.dlc"]
    b = pe_util.Bin(os.path.join(headless.GAME, "HitmanDlc.dlc"))
    ins = [l for l in b.dis(0xfdddd10, 12)]
    print("\n".join(ins))
    addr = next(int(l.split()[0], 16) for l in ins if "0xfef0634" in l)
    fa = dlc + (addr - 0xfcc0000)
    for phase in ("stand", "sneak_still", "sneak_walk"):
        res = []
        t = threading.Thread(target=lambda: res.extend(watch.trace_calls(g.pid, fa, nargs=1, secs=2.0)))
        t.start(); time.sleep(0.5)
        if phase == "sneak_still": g.key_down("sneak")
        if phase == "sneak_walk": g.hold("forward", 1.0)
        else: g.advance(1.0)
        t.join()
        print(phase, "hits:", len(res))
    g.key_up("sneak")
finally:
    g.close()
