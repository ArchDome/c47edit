"""Which object does hero vfunc 0x934 (drag toggle) take? C1_2, nearest NPC killed (Die native), 47 placed 70 cm away,
then vfunc 0x934(tlo) (or [tlo+0x44] with --geom), state bit 0x200000, walk back 1 s, body travel.
python tools/scratch/mv_drag_call.py [--geom]"""
import os, struct, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"])
try:
    g.advance(1.5)
    hero = g.hero(); h = np.array(g.hero_pos())
    npc = min((t for t in g.characters() if t != hero), key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
    g.remote.call(g.p.modules()["hitmandlc.dlc"] + (0xfe009c0 - 0x0fcc0000), (), this=npc)   # Die native
    g.advance(3.0)
    body = np.array(g.char_pos(npc))
    print("npc %#x dead flag +0x76e = %d, geom %#x" % (npc, g.p.u32(npc + 0x76e), g.p.u32(npc + 0x44)))
    m = g.p.read(hero + 0x8c4, 36)
    bm = g.remote.alloc(m + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *(body + np.array([float(os.environ.get("D", "70")), 10.0, 0.0]))) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(hero) + 0x5a0), (bm, bp), this=hero); g.advance(0.5)
    arg = g.p.u32(npc + 0x44) if "--geom" in sys.argv else npc
    g.remote.call(g.p.u32(g.p.u32(hero) + 0x934), (arg,), this=hero); g.step(5)
    st = g.p.u32(hero + 0x3034)
    tag = "geom" if "--geom" in sys.argv else "tlo"
    g.shot(os.path.join(HERE, "dc_%s_0.png" % tag))
    b0 = np.array(g.char_pos(npc)); g.hold("back", 1.0); b1 = np.array(g.char_pos(npc))
    g.shot(os.path.join(HERE, "dc_%s_1.png" % tag))
    print("state %#x dragging %s; body moved %.0f cm, 47 at %.0f cm from body" % (st, bool(st & 0x200000),
          np.linalg.norm((b1 - b0)[[0, 2]]), np.linalg.norm((b1 - np.array(g.hero_pos()))[[0, 2]])))
finally:
    g.close()
