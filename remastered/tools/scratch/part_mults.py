"""Scratch: body-part damage factors (HitmanDlc 0xfd9c3d0 = character vfunc 0x6c8(part)): per part 0..6 the field
it reads (+0x1fa..+0x20e, two scaled by constants) and the values on live C1_4 guards and 47."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from pe_util import Bin
b = Bin(os.path.join(headless.GAME, "HitmanDlc.dlc"))
f64 = lambda a: struct.unpack("<d", struct.pack("<Q", b.u32(a) | (b.u32(a + 4) << 32)))[0]
targets = [b.u32(0xfd9c42c + 4 * i) for i in range(7)]
FIELD = {0xfd9c3e0: (0x1fa, 1), 0xfd9c3e9: (0x1fe, 1), 0xfd9c3f2: (0x202, 1), 0xfd9c3fb: (0x206, 1),
         0xfd9c404: (0x20a, f64(0xfeb03d8)), 0xfd9c413: (0x20e, f64(0xfeb05f0))}
print("part -> (field, scale):", [(i, FIELD.get(t, hex(t))) for i, t in enumerate(targets)])
g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"])
try:
    g.advance(1.5)
    for c in [g.hero()] + list(g.characters())[:4]:
        vals = [round(struct.unpack("<f", g.p.read(c + off, 4))[0] * sc, 3) for off, sc in [FIELD[t] for t in targets if t in FIELD]]
        print("hero " if c == g.hero() else "npc  ", hex(c), "factors by part:", vals)
finally:
    g.close()
