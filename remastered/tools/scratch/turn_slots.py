"""Scratch: which of 47's cached animation slots (0xa4 apart from Std_Pose +0xae1) are READ while he turns on the spot
(key 1 held) but not while he stands still? One hardware read watch at a time (tools/re/watch.py)."""
import os, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, watch
u32 = headless.u32
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"])
try:
    g.advance(2)
    hero = g.hero()
    offs = list(range(0xae1, 0x2700, 0xa4))
    res = {}
    for phase in ("still", "turning"):
        for off in offs:
            hits = {}
            t = threading.Thread(target=lambda: hits.update(watch.watch(g.pid, hero + off, size=4, kind="r", secs=0.8)))
            t.start(); time.sleep(0.2)
            if phase == "turning": g.key_down("turnleft")
            for k in range(20):
                g.step(1)
                if phase == "turning" and k % 3 == 2: u32.PostMessageW(g.hwnd, 0x0100, 0x31, 1 | (0x02 << 16) | (1 << 30))
            if phase == "turning": g.key_up("turnleft")
            t.join(); g.step(10)
            res[(phase, off)] = sum(hits.values())
    for off in offs:
        a, b = res[("still", off)], res[("turning", off)]
        if a or b: print("+%04x  still %4d  turning %4d%s" % (off, a, b, "   <-- turning only" if b and not a else ""))
finally:
    g.close()
