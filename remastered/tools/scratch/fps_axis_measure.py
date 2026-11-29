"""Scratch: which view-matrix axis is 'forward'? For each axis 0-5 (ini FirstPersonAxis, forward 30 cm, drop 0):
first person, camera offset from 47 (horizontal + height), then 47 walks forward 1 s: the forward axis puts the
camera ~30 cm ahead along the walking direction."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
ASI = os.path.join(TOOLS, "..", "plugins", "c47menu", "target", "i686-pc-windows-gnu", "release", "c47menu.dll")
for axis in range(6):
    open(ASI[:-4] + ".ini", "w").write("[Menu]\nFirstPersonForward=30\nFirstPersonDrop=0\nFirstPersonAxis=%d\n" % axis)
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[ASI])
    try:
        g.advance(2)
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        cam = None
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            try:
                if g.p.cstr(g.p.u32(int(p) + 0x34), 16) == "MouseConCam": cam = int(p); break
            except OSError: pass
        g.press("v"); g.advance(2)
        c = np.array(struct.unpack("<3f", g.p.read(cam + 8, 12))); h0 = np.array(g.hero_pos())
        g.hold("forward", 1.0); h1 = np.array(g.hero_pos())
        walk = (h1 - h0)[[0, 2]]; walk /= np.linalg.norm(walk) + 1e-9
        off = (c - h0)[[0, 2]]
        print("axis %d: camera offset horizontal %s (along walk %+.0f cm, sideways %+.0f cm), height %+.0f" % (
            axis, np.round(off), off @ walk, off[0] * walk[1] - off[1] * walk[0], c[1] - h0[1]))
    finally:
        g.close()
