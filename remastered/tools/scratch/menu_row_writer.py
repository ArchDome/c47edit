"""Scratch: who decides which item-menu rows are shown (= what 47 owns)? Write watch on an owned row button's flags
(+0x3c) while PageDown opens the menu; print the writer and its callers (stack)."""
import os, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, watch
import numpy as np
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall"])
try:
    g.advance(1.5)
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    btn = None
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            if g.p.u32(p) == 0x0feb8be8 and g.p.cstr(g.p.u32(p + 0x34), 40) == "GunHardBaller" \
               and g.p.cstr(g.p.u32(g.p.u32(p + 0x44) + 0x34), 20) == "InventoryList": btn = p
        except OSError: pass
    print("row button %08x flags %08x" % (btn, g.p.u32(btn + 0x3c)))
    dlc = g.p.modules()["hitmandlc.dlc"]
    res = {}
    t = threading.Thread(target=lambda: res.update(watch.watch(g.pid, btn + 0x3c, size=4, kind="w", secs=2.5, stack=12)))
    t.start(); time.sleep(0.4)
    g.press("pagedown"); g.step(4)
    t.join()
    print("flags now %08x" % g.p.u32(btn + 0x3c))
    for (eip, st), n in res.items():
        cs = [("%08x" % (v - dlc + 0x0fcc0000)) for v in st if dlc <= v < dlc + 0x300000]
        print("eip %08x x%d  dlc return addresses on stack: %s" % (eip - dlc + 0x0fcc0000, n, " ".join(cs)))
finally:
    g.close()
