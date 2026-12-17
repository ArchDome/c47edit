"""Scratch: rr_wide_sea (C1_4 sea to the horizon). Stock vs wide, 47 on the pier, four headings, the install's plugins
(DrawDistance=250). Writes test-results/sea_wide.png. No args."""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, c47spk as S, rr_wide_sea
from PIL import Image
src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
rows = []
for tag in ("stock", "wide"):
    path, rel = headless.private_level("C1_HongKong")
    shutil.copy2(src, path)
    if tag == "wide":
        lv = S.Level(path); print("applied", rr_wide_sea.apply(lv)); tmp = path + ".t.zip"; lv.save(tmp); shutil.move(tmp, path)
    testcopy.place_hero(path, (-1266.0, -630.0, 11453.0))
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"])
        try:
            g.advance(2); tiles = []
            for k in range(4):
                tiles.append(g.shot().resize((400, 300)))
                headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
                g.turn(2600, 0); g.step(25)
            rows.append(tiles); print(tag, "alive", g.alive())
        finally:
            g.close()
    finally:
        os.remove(path)
s = Image.new("RGB", (1600, 600))
for r, tiles in enumerate(rows):
    for i, im in enumerate(tiles): s.paste(im, (400 * i, 300 * r))
s.save(os.path.join(TOOLS, "test-results", "sea_wide.png"))
