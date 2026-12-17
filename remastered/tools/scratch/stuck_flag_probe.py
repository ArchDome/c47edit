"""Probe (saves): hero +0x2ed0 (byte 2) in normal situations vs the bar trap (stuck_diff_probe: trapped 1, free idle 2,
free walking 0). Fresh C1_4 (walk_c1_4's start)."""
import os, sys
WT = r"J:\GameDev\C47-wt\walkthrough\tools"
sys.path.insert(0, os.path.join(WT, "re")); sys.path.insert(0, os.path.join(WT, "tests"))
MINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import numpy as np, walk_c1_4 as W
import test_checkpoint as tc
W.ASI = os.path.join(os.path.dirname(MINE), "mod", "assets", "plugins", "c47menu.asi"); g, call = W.start_game()
v = lambda: (g.p.u32(g.hero() + 0x2ed0) >> 16) & 0xff
try:
    w = W.Walk(g, call); w.run(2)
    import struct
    P = lambda v: struct.pack("<I", v & 0xffffffff)
    def gt_894(arg):
        h = g.hero()
        code = bytes([0x60, 0xb9]) + P(h) + bytes([0x6a, arg, 0x8b, 0x01, 0xff, 0x90]) + P(0x894) + bytes([0x61, 0xc2, 0x04, 0x00])
        g.game_thread_call(g.remote.alloc(code), 0); g.step(1)
    for arg in (1, 12):
        tc.move(g, g.hero(), np.array([-1300.0, 114.0, 3800.0])); w.run(1)
        gt_894(arg); tc.move(g, g.hero(), np.array([-1609.0, 114.0, 3938.0])); w.run(2)
        g.hold("forward", 1.0); print("0x894(%d) then the trap spot, after W: %s" % (arg, np.round(g.hero_pos())))
        tc.move(g, g.hero(), np.array([-1609.0, 114.0, 3938.0])); w.run(1); gt_894(arg); w.run(1)
        g.hold("forward", 1.0); print("the trap spot then 0x894(%d), after W: %s" % (arg, np.round(g.hero_pos())))
finally:
    g.close()
