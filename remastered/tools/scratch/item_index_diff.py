"""Scratch: what else changes on PageDown (besides the bar)? Diff the objects passed to the bar-move call + the list."""
import os, sys, threading, time, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, watch
import numpy as np
from test_quick_items import menu
g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"])
try:
    g.advance(1.5); g.press("pagedown"); g.step(3)
    lst, rows = menu(g)
    res = {}
    t = threading.Thread(target=lambda: res.update(watch.watch(g.pid, lst + 0xd4, size=4, kind="w", secs=2.0, stack=4)))
    t.start(); time.sleep(0.5); g.press("pagedown"); g.step(3); t.join()
    cands = {lst: "list"}
    for (eip, st), n in res.items():
        for v in st:
            try:
                g.p.read(v, 0x400); cands[v] = "stack arg %08x" % v
            except Exception: pass
    snaps = []
    for k in range(4):
        snaps.append({a: np.frombuffer(g.p.read(a, 0x400), dtype="<u4").copy() for a in cands})
        g.press("pagedown"); g.step(3)
    for a, tag in cands.items():
        S = np.array([s[a] for s in snaps])
        for i in range(S.shape[1]):
            col = S[:, i]
            if len(set(col)) > 1 and len(set(col)) >= 3:
                print("%-22s +%03x %s" % (tag, 4 * i, " ".join("%08x" % v for v in col)))
finally:
    g.close()
