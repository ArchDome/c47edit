"""Scratch: save-system spike - can 47 be placed anywhere at runtime? hero->vfunc 0x5a0(&matrix 3x3, &pos) is what
the scripts' MoveHitman / SetAbsolutePosition natives call (after reading a reference object's matrix + position via
vfunc 0x190). Remote call with his own rotation and a position 3 m to the side; then walk a little: does it stick?"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"])
try:
    g.advance(1.5)
    hero = g.hero()
    p0 = np.array(g.hero_pos()); m = g.p.read(hero + 0x8c4, 36)
    target = p0 + np.array([300.0, 0.0, 0.0])
    bm = g.remote.alloc(m + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *target) + bytes(4))
    fn = g.p.u32(g.p.u32(hero) + 0x5a0)
    print("before", [round(v) for v in p0])
    g.remote.call(fn, (bm, bp), this=hero)
    g.step(2); print("right after", [round(v) for v in g.hero_pos()])
    g.advance(2.0); print("2 s later", [round(v) for v in g.hero_pos()])
    g.hold("forward", 1.0); print("after walking 1 s", [round(v) for v in g.hero_pos()])
    g.shot(os.path.join(TOOLS, "test-results", "teleport.png"))
finally:
    g.close()
