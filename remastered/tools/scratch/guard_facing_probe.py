"""Scratch (test_body_blame set-up): where is an NPC's facing? Prints, for C1_2's RedDragonMember#door0, the floats at
track-link +0x8c4 (47's matrix offset) and at its geometry [tlo+0x44] + 0x14 .. +0x40, before and after he walks."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
g = headless.Game("C1_HongKong/C1_2.zip", lock=True)
try:
    g.advance(2)
    for t in g.characters():
        nm = g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
        if nm not in ("RedDragonMember#door0", "BlueLotusMember#SE2"): continue
        geo = g.p.u32(t + 0x44)
        print(nm, "tlo", hex(t), "geo", hex(geo), "pos", [round(v) for v in g.char_pos(t)])
        print("  tlo+0x8c4", [round(v, 2) for v in struct.unpack("<9f", g.p.read(t + 0x8c4, 36))])
        fl = struct.unpack("<16f", g.p.read(geo + 0x8, 64))
        print("  geo+0x8..", [round(v, 2) for v in fl])
finally:
    g.close()
