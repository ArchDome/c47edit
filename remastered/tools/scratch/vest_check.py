"""Scratch: user's note 'Bulletproof vest in middle of road?? (C1_2)'. The KevlarVest item template sits at world (0,0,0).
Place 47 ~3 m from the origin and screenshot in 4 directions; also print the vest template's properties vs Compass."""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, c47spk as S
from PIL import Image
src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
lv = S.Level(src)
for nm in ("KevlarVest", "Compass", "Binoculars"):
    o = [o for o in lv.objects if o.name == nm and o.classname == "ZITEMGROUP"]
    if o: print(nm, [(p[0], p[2]) for p in o[0].props() if p[0] in ("Hands", "HeroCanPickup", "Price", "Create", "lStartState")])
path, rel = headless.private_level("C1_HongKong")
shutil.copy2(src, path); testcopy.place_hero(path, (0.0, 20.0, -300.0))
tiles = []
try:
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"])
    try:
        g.advance(2); print("47 at", [round(v) for v in g.hero_pos()])
        for k in range(4):
            tiles.append(g.shot().resize((320, 240)))
            headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
            g.turn(2600, 0); g.step(25)
    finally:
        g.close()
finally:
    os.remove(path)
s = Image.new("RGB", (1280, 240))
for i, im in enumerate(tiles): s.paste(im, (320 * i, 0))
s.save(os.path.join(TOOLS, "test-results", "vest_check.png"))
