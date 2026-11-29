"""Scratch: over-the-shoulder framing. For each DIST,SIDE,RAISE: dev DLL ini, V once, shot standing + walking.
python scratch/try_shoulder.py 100,45,15 120,50,25 ..."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from PIL import Image, ImageDraw
OUT = os.path.join(TOOLS, "test-results", "fps")
DLL = os.path.join(TOOLS, "..", "plugins", "c47menu", "target", "i686-pc-windows-gnu", "release", "c47menu.dll")
tiles = []
for a in sys.argv[1:]:
    d, s, r = map(int, a.split(","))
    open(DLL[:-4] + ".ini", "w").write("[Menu]\nShoulderDistance=%d\nShoulderSide=%d\nShoulderDrop=%d\n" % (d, s, r))
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[DLL], res=os.environ.get("RES", "640x480"))
    try:
        g.advance(2); g.press("v"); g.advance(2)
        for tag in ("stand", "walk"):
            if tag == "walk": g.hold("forward", 0.8)
            p = os.path.join(OUT, "sh_%d_%d_%d_%s.png" % (d, s, r, tag)); g.shot(p)
            im = Image.open(p).resize((320, 240)); ImageDraw.Draw(im).text((6, 222), "%s d%d s%d r%d" % (tag, d, s, r), fill=(255, 255, 0))
            tiles.append(im)
    finally:
        g.close()
os.remove(DLL[:-4] + ".ini")
sheet = Image.new("RGB", (640, 240 * len(sys.argv[1:])))
for i, im in enumerate(tiles): sheet.paste(im, (320 * (i % 2), 240 * (i // 2)))
sheet.save(os.path.join(OUT, "shoulder_sheet.png")); print("ok")
