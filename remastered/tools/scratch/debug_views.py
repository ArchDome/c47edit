"""Scratch: c47menu camera views - plugin state + the two distance immediates and the hook site, before/after V."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[ASI])
try:
    g.advance(2)
    dlc = g.p.modules()["hitmandlc.dlc"]
    def show(tag):
        print(tag, "imm", g.p.read(dlc + 0xfce7152 - 0xfcc0000, 4).hex(), g.p.read(dlc + 0xfce715b - 0xfcc0000, 4).hex(),
              "hook", g.p.read(dlc + 0xfce7ea1 - 0xfcc0000, 8).hex())
    mods = g.p.modules(); print("plugin loaded:", [m for m in mods if "c47menu" in m])
    show("start")
    g.press("v"); g.advance(1); show("after V")
    g.press("v"); g.advance(1); show("after V V")
finally:
    g.close()
