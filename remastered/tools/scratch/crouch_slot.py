"""Scratch: rename "Sneak_Ambient" at load; what does 47's Sneak_Ambient slot (hero + 0x1001) hold, and does his
sneak-still pose change (pixel difference of the 47 area vs stock)?"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
from PIL import Image
OUT = os.path.join(TOOLS, "test-results", "crouch")
STR_RVA = 0xfef0634 - 0xfcc0000
ref = None
for nm in sys.argv[1:] or ["(stock)", "Stand_Rel*", "Hide_Crouch", "Crouch_Ambient"]:
    patches = [] if nm == "(stock)" else [("hitmandlc.dlc", STR_RVA, (nm.encode() + b"\0").ljust(14, b"\0")[:14])]
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], patches=patches)
    try:
        g.advance(2); h = g.hero()
        slot = g.p.read(h + 0x1001, 16)
        g.key_down("sneak"); g.advance(3.0)
        p = os.path.join(OUT, "slot_%s.png" % nm.replace("*", "x").replace("(", "").replace(")", "")); g.shot(p)
        a = np.asarray(Image.open(p).convert("L"), dtype=np.int16)[300:480, 120:520]    # 47's area
        if ref is None: ref = a
        print("%-16s slot %s  pose diff vs stock %.1f" % (nm, slot.hex(), float(np.abs(a - ref).mean())))
    finally:
        g.close()
