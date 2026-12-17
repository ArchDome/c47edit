"""Probe (fp-re): hero action queue around a MSG_PICKUPITEM pickup and Q (tasks/notes/fp-re.md item 1).
Logs queue count, head bit / item, hero+0x75e, +0x254/+0x258 (pending pickups), +0x8a6 (CUI lock), hand item.
Usage: python tools/scratch/fp_queue_probe.py [--stock]"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_quick_items import settle, in_hand

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def q(g, h):
    """Real queue: derived ZRefTab list (vtable 0x0fecedd0): nodes linked from list+0x1c via node+4 (next),
    entry data at node-8 (bit) / node-4 (item); count = list+0x14 - free list [list+0x24]+0x14."""
    u = g.p.u32
    lst = u(h + 0x240); ents = []
    if lst:
        fl = u(lst + 0x24); cnt = u(lst + 0x14) - (u(fl + 0x14) if fl else 0)
        n = u(lst + 0x1c); k = 0
        while n and k < 8:
            ents.append("%x/%x" % (u(n - 8), u(n - 4))); n = u(n + 4); k += 1
    else: cnt = 0
    return "cnt %d q %s 75e %08x 254 %x 258 %x 8a6 %d hand %s" % (
        cnt, ents, u(h + 0x75e), u(h + 0x254), u(h + 0x258), u(h + 0x8a6), in_hand(g, h))

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    try:
        import test_checkpoint as tc
        from world_items_probe import wrappers
        from item_msg_probe import send
        g.advance(2)
        h = g.hero()
        print("start", q(g, h))
        rb0 = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000
        items = [w for w in wrappers(g) if w[3] != "ROOT"]
        for tgt in items[:1]:
            tc.move(g, h, np.array(tgt[4], dtype=float) + np.array([0.0, 5.0, 60.0])); g.advance(0.8)
            print("item", tgt[3], "before", q(g, h))
            send(g, "MSG_PICKUPITEM", tgt[8])
            if "--watch" in sys.argv:
                import threading, watch
                rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000
                out = {}
                th = threading.Thread(target=lambda: out.update(watch.watch(g.pid, (g.p.u32(h + 0x240) + 0x14) if "--cnt" in sys.argv else h + 0x75e, 4, "w", secs=8.0, stack=6)))
                th.start(); import time; time.sleep(0.5)
                for i in range(10):
                    print("   list %x" % g.p.u32(h + 0x240)); g.advance(0.3); print(" w+%.1f" % (0.3 * (i + 1)), q(g, h))
                th.join()
                for k, n in sorted(out.items(), key=lambda kv: -kv[1])[:20]:
                    eip, st = k
                    print("  hit eip %08x x%d stack %s" % (eip - rb, n, " ".join("%08x" % (s - rb if 0x10000000 <= s - rb < 0x10100000 else s) for s in st)))
                break
            for i in range(8):
                g.advance(0.4); print(" t+%.1f" % (0.4 * (i + 1)), q(g, h))
            for rep in range(2):
                g.press("holster"); settle(g, 1.0)
                for i in range(6):
                    g.advance(0.5); print(" Q%d+%.1f" % (rep + 1, 0.5 * (i + 1)), q(g, h), "250 %x 24c %x" % (g.p.u32(h + 0x250), g.p.u32(h + 0x24c)))
    finally:
        g.close()

if __name__ == "__main__":
    main()
