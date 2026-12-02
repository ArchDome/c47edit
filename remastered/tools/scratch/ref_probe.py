"""Probe: what a character's refs resolve to (TLO-4, the guard's own member +0x20) - saves v6 member refs."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, test_checkpoint as tc
g = headless.Game("C1_HongKong/C1_2.zip", lock=True)
try:
    g.advance(3); p = g.p; rb = p.modules()["hitmandlc.dlc"] - 0x0fcc0000
    for nm, t in list(tc.chars(g).items())[:4]:
        vm = p.u32(t + 0xa43); b = p.u32(vm + 0xe0)
        grp = p.u32(t + 0x44)
        for lab, r in (("tlo-4", p.u32(t - 4)), ("grp-4", p.u32(grp - 4)), ("mem+0x20", p.u32(b + 0x20)), ("mem+0x8", p.u32(b + 0x8))):
            o = g.obj(r) if r else 0
            print("%-26s %-8s ref %#x -> obj %#x (tlo %#x, grp %#x) vt %#x" % (nm, lab, r, o or 0, t, grp, (p.u32(o) - rb) if o else 0))
finally:
    g.close()
