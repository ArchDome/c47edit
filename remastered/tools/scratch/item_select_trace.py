"""Scratch: who moves the item menu's bar (InventoryList +0xd4) on PageDown? Write watch with return addresses."""
import os, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, watch
from test_quick_items import menu
g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"])
try:
    g.advance(1.5); g.press("pagedown"); g.step(3)
    lst, rows = menu(g)
    base = g.p.modules()["hitmandlc.dlc"]; rb = base - 0x0fcc0000
    print("list %08x, dlc base %08x" % (lst, base))
    res = {}
    t = threading.Thread(target=lambda: res.update(watch.watch(g.pid, lst + 0xd4, size=4, kind="w", secs=2.5, stack=10)))
    t.start(); time.sleep(0.5)
    g.press("pagedown"); g.step(3)
    t.join()
    for (eip, st), n in sorted(res.items(), key=lambda kv: -kv[1])[:6]:
        print("eip %08x x%d  stack: %s" % (eip - rb, n, " ".join("%08x" % (v - rb if base <= v < base + 0x400000 else v) for v in st)))
finally:
    g.close()
