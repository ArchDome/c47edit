"""Scratch (a2, doors stay open): leave a level running untouched for N s and log every door's status changes
(+0x7d 0/1 open, 2/3 closed) - who uses doors on their own (guards' patrols) and whether they still close them.
python scratch/probe_doors_npc.py [stock] [C1_4|C1_2] [secs]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_doors_stay_open as t

def main():
    a = sys.argv[1:]; stock = "stock" in a
    lv = next((x for x in a if x in t.LEVELS), "C1_4"); secs = int(next((x for x in a if x.isdigit()), "150"))
    g = headless.Game(t.LEVELS[lv], lock=True, timeout=600, cmds=["god 1", "invisible 1"], plugins=[] if stock else [t.ASI])
    try:
        g.advance(4.0); ds = t.doors(g)
        last = {d: g.p.u32(d + 0x7d) for d, _ in ds}; ev = []
        for s in range(secs * 2):
            g.advance(0.5)
            for d, nm in ds:
                v = g.p.u32(d + 0x7d)
                if v != last[d]: ev.append((s / 2.0, nm, last[d], v)); last[d] = v
        for e in ev: print("  t=%5.1f  %-28s %d -> %d" % e)
        print("%s %s: %d doors, %d status changes, open at the end: %d"
              % ("stock" if stock else "fixed", lv, len(ds), len(ev), sum(1 for d in last if last[d] in (0, 1))))
    finally: g.close()

if __name__ == "__main__":
    main()
