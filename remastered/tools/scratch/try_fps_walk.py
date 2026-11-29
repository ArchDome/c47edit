"""Scratch: first person (drop from the ini next to the dev DLL) while walking, running, turning, sneaking: any of
47's own body in view? 8 frames into one sheet."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from PIL import Image
OUT = os.path.join(TOOLS, "test-results", "fps")
ASI = os.path.join(TOOLS, "..", "plugins", "c47menu", "target", "i686-pc-windows-gnu", "release", "c47menu.dll")
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[ASI])
try:
    g.advance(2); g.press("v"); g.advance(2)
    shots = []
    def snap(tag):
        p = os.path.join(OUT, "walk_%s.png" % tag); g.shot(p); shots.append(p)
    g.hold("forward", 0.6); snap("walk1"); g.hold("forward", 0.4); snap("walk2")
    g.key_down("run"); g.hold("forward", 0.6); snap("run"); g.key_up("run")
    g.turn(-500); g.step(10); snap("turn")
    g.hold("left", 0.5); snap("strafe")
    g.hold("back", 0.5); snap("back")
    g.key_down("sneak"); g.step(30); g.hold("forward", 0.6); snap("sneak"); g.key_up("sneak")
    g.step(30); snap("stand")
    s = Image.new("RGB", (320 * 4, 240 * 2))
    for i, p in enumerate(shots): s.paste(Image.open(p).resize((320, 240)), (320 * (i % 4), 240 * (i // 4)))
    s.save(os.path.join(OUT, "walk_sheet.png"))
finally:
    g.close()
