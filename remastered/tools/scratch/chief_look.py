"""Scratch: user's note 'Tribe chief: earrings are a square texture, crown visible from one side only' (C4_1). Put 47
1.5 m from the chief and screenshot first person while circling him (V twice, look up a bit)."""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, testcopy, c47spk as S
import numpy as np
from PIL import Image
from test_quick_items import ASI
src = os.path.join(headless.GAME, "C4_ColombianRainForest", "C4_1.zip")
lv = S.Level(src); W = testcopy.world_positions(lv)
chief = [o for o in lv.objects if o.name == "Ground" and o.path == ["Characters", "Tribe_Chief"]][0]
cp = W[chief.id][3, :3]; print("chief at", [round(v) for v in cp])
import struct
path, rel = None, "C4_ColombianRainForest/C4_1.zip"
tiles = []
try:
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=[ASI])
    try:
        g.advance(2); g.press("esc"); g.advance(2)
        h = g.hero(); m = g.p.read(h + 0x8c4, 36)
        bm = g.remote.alloc(m + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *(cp + np.array([150.0, 20.0, 0.0]))) + bytes(4))
        g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h); g.advance(1.0)
        g.press("v"); g.advance(0.5); g.press("v"); g.advance(1.0)
        u = headless.u32
        for k in range(8):
            u.PostMessageW(g.hwnd, 0x001C, 1, 0); u.PostMessageW(g.hwnd, 0x0006, 1, 0)
            g.turn(1300, 0); g.step(15)
            tiles.append(g.shot().resize((320, 240)))
        print("47 at", [round(v) for v in g.hero_pos()])
    finally:
        g.close()
finally:
    pass
s = Image.new("RGB", (1280, 480))
for i, im in enumerate(tiles): s.paste(im, (320 * (i % 4), 240 * (i // 4)))
s.save(os.path.join(TOOLS, "test-results", "chief_look.png"))
