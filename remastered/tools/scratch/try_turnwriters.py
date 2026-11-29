"""Scratch: which code writes 47's position (+0x8e8) while he turns on the spot? (data breakpoint + call stack)"""
import os, sys, threading, time, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re"))
import headless, watch

g = headless.Game("C1_4", cmds=["god 1", "invisible 1"], lock=True)
try:
    g.advance(1.0)
    h = g.hero(); mods = g.p.modules(); inv = sorted((v, k) for k, v in mods.items())
    def where(x):
        b = max((m for m in inv if m[0] <= x), default=(0, "?"))
        return "%s+%x" % (b[1], x - b[0]) if b[1] != "?" and x - b[0] < 0x400000 else "%x" % x
    stop = [False]
    def turn():
        vk, sc = g.KEYS["turnleft"]; g.key_down("turnleft"); k = 0
        while not stop[0]:
            g.step(1); k += 1
            if k % 3 == 0: headless.u32.PostMessageW(g.hwnd, 0x0100, vk, 1 | (sc << 16) | (1 << 30))
        g.key_up("turnleft")
    t = threading.Thread(target=turn); t.start()
    time.sleep(0.3)
    hits = watch.watch(g.pid, h + 0x8e8, 4, "w", 1.5, stack=12)
    stop[0] = True; t.join()
    c = collections.Counter()
    for (eip, stk), n in hits.items(): c[(where(eip), tuple(where(v) for v in stk if "+" in where(v))[:5])] += n
    for (e, s), n in c.most_common(8): print("x%-4d %s  <- %s" % (n, e, " <- ".join(s)))
finally:
    g.close()
