"""Scratch: first person (camera distance 0): does vertical mouse pitch the view? Big moves up and down + shots."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from PIL import Image
OUT = os.path.join(TOOLS, "test-results", "fps")
PREF = 0x0fcc0000; imm = struct.pack("<f", 0.0)
patches = [("hitmandlc.dlc", 0xfce7152 - PREF, imm), ("hitmandlc.dlc", 0xfce715b - PREF, imm)]
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], patches=patches)
try:
    g.advance(3)
    shots = []
    for tag, dy in (("level", 0), ("up", -600), ("up_more", -600), ("down", 1200), ("down_more", 600)):
        if dy: g.turn(0, dy); g.step(20)
        p = os.path.join(OUT, "pitch_%s.png" % tag); g.shot(p); shots.append(p)
    s = Image.new("RGB", (400 * len(shots), 300))
    for i, p in enumerate(shots): s.paste(Image.open(p).resize((400, 300)), (400 * i, 0))
    s.save(os.path.join(OUT, "pitch_sheet.png"))
finally:
    g.close()
