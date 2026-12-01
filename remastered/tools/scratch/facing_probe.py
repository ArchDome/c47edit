"""Scratch: find an NPC's facing - floats around its geometry's position (+8) that form unit rotation rows; prints
the geometry's first 0x60 bytes as floats for 3 guards, plus the hero's matrix for comparison."""
import os, sys, struct, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
g = headless.Game("C1_HongKong/C1_4.zip", cmds=["god 1"], lock=True)
try:
    g.advance(2.0)
    nm = lambda t: g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
    for t in g.characters()[:4]:
        geo = g.p.u32(t + 0x44); f = struct.unpack("<24f", g.p.read(geo, 96))
        print(nm(t)); print("  ", " ".join("%d:%.2f" % (4 * i, v) for i, v in enumerate(f) if abs(v) < 1e6))
        # rows of 3 with unit length
        for off in range(0, 0x60, 4):
            r = struct.unpack("<3f", g.p.read(geo + off, 12))
            if all(abs(x) <= 1.001 for x in r) and abs(math.sqrt(sum(x * x for x in r)) - 1) < 0.01 and any(abs(x) > 0.05 for x in r):
                print("   unit row at +%#x: %s" % (off, [round(x, 3) for x in r]))
finally:
    g.close()
