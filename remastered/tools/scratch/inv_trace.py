"""Scratch: save system b - which CUI Inventory.cpp function runs when items are added (console giveall), and with
which `this` (= the inventory component)? Traces each of the 6 functions in turn (execution breakpoint, regs) while
`giveall` runs, then dumps the component's list (this+0x14: [?, ?, count, refs...])."""
import os, sys, struct, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, watch
FUNCS = [0x0fcf3560, 0x0fcf3e60, 0x0fcf41d0, 0x0fcf4390, 0x0fcf4540, 0x0fcf49d0]
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"])
try:
    g.advance(2)
    dlc = g.p.modules()["hitmandlc.dlc"]; rb = dlc - 0x0fcc0000; h = g.hero()
    for f in FUNCS:
        calls = []
        t = threading.Thread(target=lambda: calls.extend(watch.trace_calls(g.pid, f + rb, nargs=2, secs=2.5, regs=True)))
        t.start(); time.sleep(0.3)
        g.cmd("giveall"); g.advance(1.0)
        t.join()
        thiss = {}
        for c in calls:
            ecx = c[2] if len(c) > 2 and isinstance(c[2], int) else None
            thiss[ecx] = thiss.get(ecx, 0) + 1
        print("%08x: %d calls, this %s" % (f, len(calls), {("%08x" % k if k else None): v for k, v in list(thiss.items())[:4]}))
        for this in list(thiss)[:2]:
            if not this: continue
            try:
                owner = g.p.u32(this + 8); lst = g.p.u32(this + 0x14)
                w = struct.unpack("<6I", g.p.read(lst, 24))
                print("    this %08x owner %s list %08x: %s" % (this, "47" if owner == h else hex(owner), lst, " ".join("%x" % x for x in w)))
            except Exception as e: print("    this %08x: %s" % (this, e))
finally:
    g.close()
