"""Probe (fp-jitter): where does the MouseConCam object keep the view matrix the shots follow?
C1_2, first person; compare the c47menu_fpview matrix / position with floats inside the camera object."""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def main():
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall", "invisible 1"], plugins=[ASI])
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        g.press("f1"); g.advance(2)
        g.turn(300, -100); g.step(10)
        from pe_util import Bin
        b = Bin(ASI); va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_fpview"] - b.base
        v = struct.unpack("<16f", g.p.read(va, 64)); print("fpview", [round(x, 3) for x in v[:12]])
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        cams = []
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            try:
                if g.p.cstr(g.p.u32(int(p) + 0x34), 16) == "MouseConCam": cams.append(int(p))
            except OSError: pass
        print("cams", [hex(c) for c in cams])
        for cam in cams[:1]:
            data = g.p.read(cam, 0x600)
            fl = struct.unpack("<%df" % (len(data) // 4), data)
            for i, x in enumerate(fl):
                for j, y in enumerate(v[:12]):
                    if abs(abs(x) - abs(y)) < 2e-3 and abs(y) > 0.05 and j < 9: print("cam+%#x = %.4f ~ fpview[%d]=%.4f" % (i * 4, x, j, y))
    finally:
        g.close()

if __name__ == "__main__":
    main()
