"""Scratch: user's bug 'staying crouched and turning impossible - 47 stands up when the mouse is moved'. Hold sneak
(+ forward) and compare speed: no mouse vs mouse turning every few frames. Sneak ~71 cm/s, walk ~155 cm/s.
Also sneak in place + mouse turn: screenshots (pose). python scratch/sneak_turn.py [--plugins]"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
from PIL import Image
PLUG = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
plugins = [os.path.join(PLUG, n) for n in ("c47hud.asi", "c47turn.asi", "c47menu.asi")] if "--plugins" in sys.argv else []
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins)
u32 = headless.u32
shots = []
try:
    g.advance(2)
    def run(turning, secs=2.0):
        g.key_down("sneak"); g.advance(0.5); g.key_down("forward")
        p0 = np.array(g.hero_pos()); dt = 1 / 30.0; n = int(secs / dt)
        for k in range(n):
            g.step(1)
            if k % 3 == 2: u32.PostMessageW(g.hwnd, 0x0100, 0x57, 1 | (0x11 << 16) | (1 << 30))   # key repeat
            if turning and k % 4 == 0:
                u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
                g.turn(60 if (k // 20) % 2 else -60, 0, steps=1)
        d = float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]]))
        g.key_up("forward"); g.key_up("sneak"); g.advance(0.8)
        return d / secs
    plain = run(False); turning = run(True)
    # walking without sneak, for reference
    p0 = np.array(g.hero_pos()); g.hold("forward", 2.0); walk = float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]])) / 2.0
    print("sneak straight %.0f cm/s, sneak while turning %.0f cm/s, walk %.0f cm/s" % (plain, turning, walk))
    # sneak in place, then mouse turns: pose before / after
    g.key_down("sneak"); g.advance(1.5); shots.append(g.shot())
    for k in range(10):
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.turn(80, 0, steps=1); g.step(3)
    g.step(2); shots.append(g.shot()); g.advance(1.0); shots.append(g.shot())
    g.key_up("sneak")
finally:
    g.close()
s = Image.new("RGB", (960, 240))
for i, im in enumerate(shots): s.paste(im.resize((320, 240)), (320 * i, 0))
s.save(os.path.join(TOOLS, "test-results", "sneak_turn%s.png" % ("_plugins" if plugins else "")))
