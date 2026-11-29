"""Scratch: who writes the item menu selection (ctl +0x50) when PageDown moves / opens the menu?"""
import os, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, watch
from test_quick_items import menu
g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"])
try:
    g.advance(1.5); g.press("pagedown"); g.step(3)
    lst, rows = menu(g)
    res = {}
    t = threading.Thread(target=lambda: res.update(watch.watch(g.pid, lst + 0xd4, size=4, kind="w", secs=2.0, stack=4)))
    t.start(); time.sleep(0.5); g.press("pagedown"); g.step(3); t.join()
    (eip, st), _n = list(res.items())[0]; ctl = st[1]
    for label, act in (("PageDown (menu open)", lambda: (g.press("pagedown"), g.step(3))),
                       ("click (take item)", lambda: (headless.u32.PostMessageW(g.hwnd, 0x0201, 1, 0), g.step(3), headless.u32.PostMessageW(g.hwnd, 0x0202, 0, 0), g.step(3))),
                       ("PageDown (menu closed -> opens)", lambda: (g.press("pagedown"), g.step(3)))):
        res = {}
        t = threading.Thread(target=lambda: res.update(watch.watch(g.pid, ctl + 0x50, size=4, kind="w", secs=2.0, stack=6)))
        t.start(); time.sleep(0.5); act(); t.join()
        print(label, "ctl %08x" % ctl)
        for (e, s), n in res.items(): print("   eip %08x x%d stack %s" % (e, n, " ".join("%08x" % v for v in s)))
finally:
    g.close()
