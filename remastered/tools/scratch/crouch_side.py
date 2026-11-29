"""Scratch: side view of 47 sneaking in place, stock vs the Sneak_Ambient pattern renamed at load (crouch candidates).
47 is turned 90 deg by writing both of his rotation copies, then screenshots follow one and three frames later, before
the follow camera has swung round. Also reads the head-height proxy: the camera target is unchanged, so compare
pictures. python scratch/crouch_side.py [NAME ...]"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from PIL import Image, ImageDraw
OUT = os.path.join(TOOLS, "test-results", "crouch"); os.makedirs(OUT, exist_ok=True)
STR_RVA = 0xfef0634 - 0xfcc0000
names = sys.argv[1:] or ["(stock)", "Hide_Crouch", "Crouch_Ambi*", "Shoot_Pose_Kn*"]
tiles = []
for nm in names:
    patches = [] if nm == "(stock)" else [("hitmandlc.dlc", STR_RVA, (nm.encode() + b"\0").ljust(14, b"\0")[:14])]
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], patches=patches)
    try:
        g.advance(2)
        g.key_down("sneak"); g.advance(3.0)
        h = g.hero()
        m = list(struct.unpack("<9f", g.p.read(h + 0x8c4, 36)))
        # rotate 90 deg about Y: new row0 = old row2, new row2 = -old row0
        r0, r1, r2 = m[0:3], m[3:6], m[6:9]
        new = r2 + r1 + [-x for x in r0]
        g.p.write(h + 0x8c4, struct.pack("<9f", *new))
        g.step(1)
        p = os.path.join(OUT, "side_%s.png" % nm.replace("*", "x").replace("(", "").replace(")", ""))
        g.shot(p)
        g.key_up("sneak")
        im = Image.open(p).resize((320, 240)); ImageDraw.Draw(im).text((6, 222), nm, fill=(255, 255, 0)); tiles.append(im)
    finally:
        g.close()
s = Image.new("RGB", (320 * len(tiles), 240))
for i, im in enumerate(tiles): s.paste(im, (320 * i, 0))
s.save(os.path.join(OUT, "side_sheet.png"))
