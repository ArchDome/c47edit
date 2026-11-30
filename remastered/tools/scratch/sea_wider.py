"""Scratch: user's 'Make the sea wider than a puddle' (C1_4). Scale the OceanWater plane's vertices (REVP chunk, header
p[6] = float offset, p[10] = count; local coordinates) by FACTOR in x/z in a test copy; place 47 on the pier and
screenshot towards the sea, stock vs wider. python scratch/sea_wider.py [FACTOR=4]"""
import os, sys, struct, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, c47spk as S
import numpy as np
from PIL import Image
FACTOR = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0
src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")

def widen(path):
    lv = S.Level(path)
    o = [o for o in lv.objects if o.name == "OceanWater"][0]
    h = lv.header(o.hoff); off, nv = h[6], h[10]
    users = [x.name for x in lv.objects if x.hoff != o.hoff and len(lv.header(x.hoff)) > 10 and lv.header(x.hoff)[6] == off]
    rev = lv.root.find("REVP")
    v = np.frombuffer(rev.maindata, np.float32, nv * 3, off * 4).reshape(-1, 3).copy()
    print("OceanWater: %d vertices, x %.0f..%.0f, z %.0f..%.0f, shared with %s" % (nv, v[:, 0].min(), v[:, 0].max(), v[:, 2].min(), v[:, 2].max(), users or "nobody"))
    v[:, 0] *= FACTOR; v[:, 2] *= FACTOR
    data = bytearray(rev.maindata); data[off * 4: off * 4 + nv * 12] = v.astype(np.float32).tobytes(); rev.maindata = bytes(data)
    lv.dirty.add(lv.objects[0]); tmp = path + ".t.zip"; lv.save(tmp); shutil.move(tmp, path)

rows = []
for tag in ("stock", "wider"):
    path, rel = headless.private_level("C1_HongKong")
    shutil.copy2(src, path)
    if tag == "wider": widen(path)
    testcopy.place_hero(path, (-1266.0, -630.0, 11453.0))           # the pier (Sound_WaterPier)
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"])
        try:
            g.advance(2); tiles = []
            for k in range(4):
                tiles.append(g.shot().resize((320, 240)))
                headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
                g.turn(2600, 0); g.step(25)
            rows.append(tiles); print(tag, "alive", g.alive())
        finally:
            g.close()
    finally:
        os.remove(path)
s = Image.new("RGB", (1280, 480))
for r, tiles in enumerate(rows):
    for i, im in enumerate(tiles): s.paste(im, (320 * i, 240 * r))
s.save(os.path.join(TOOLS, "test-results", "sea_wider.png"))
