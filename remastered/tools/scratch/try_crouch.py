"""Scratch: crouch when sneaking in place? 47's set-up looks up the sneak idle animation by the pattern
"Sneak_Ambient" (HitmanDlc 0xfdddd23, cached at [esi+0x1001]); overwrite that string AT LOAD with another name and
look: hold sneak, stand still, screenshot (+ third-person side view via the debug camera is not needed: the follow
camera shows his head height).  python scratch/try_crouch.py [NAME ...]   (no name = stock)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from PIL import Image, ImageDraw
OUT = os.path.join(TOOLS, "test-results", "crouch"); os.makedirs(OUT, exist_ok=True)
STR_RVA = 0xfef0634 - 0xfcc0000                     # "Sneak_Ambient\0" (14 bytes)
names = sys.argv[1:] or ["(stock)"]
tiles = []
for nm in names:
    patches = [] if nm == "(stock)" else [("hitmandlc.dlc", STR_RVA, (nm.encode() + b"\0").ljust(14, b"\0")[:14])]
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], patches=patches)
    try:
        g.advance(2)
        g.key_down("sneak"); g.advance(3.0)
        p = os.path.join(OUT, "crouch_%s.png" % nm.replace("*", "x").replace("(", "").replace(")", "")); g.shot(p)
        g.key_up("sneak")
        im = Image.open(p).resize((320, 240)); ImageDraw.Draw(im).text((6, 222), nm, fill=(255, 255, 0)); tiles.append(im)
        print(nm, "alive", g.alive())
    finally:
        g.close()
s = Image.new("RGB", (320 * len(tiles), 240))
for i, im in enumerate(tiles): s.paste(im, (320 * i, 0))
s.save(os.path.join(OUT, "crouch_sheet.png"))
