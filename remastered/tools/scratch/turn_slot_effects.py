"""Scratch: side effects of copying the Std_Pose slot over 47's turn slots (head stays upright when turning on the
spot). With c47turn (steady_turn) loaded: turn drift, turning with a pistol drawn, turning while sneaking, then
walking off; screenshots strips per case (stock vs copy)."""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import numpy as np
from PIL import Image
from test_quick_items import settle
PLUG = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
u32 = headless.u32
rows = []
for tag in ("stock", "slot copy"):
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"],
                      plugins=[os.path.join(PLUG, "c47turn.asi"), os.path.join(PLUG, "c47menu.asi")])
    try:
        g.advance(2); h = g.hero()
        if tag == "slot copy":
            std = g.p.read(h + 0xae1, 0xa4); g.p.write(h + 0x20a9, std); g.p.write(h + 0x214d, std)
        frames = []; out = []
        def turn(label, extra=None):
            p0 = np.array(g.hero_pos()); drift = 0.0
            if extra: g.key_down(extra); g.advance(0.5)
            g.key_down("turnleft")
            for k in range(30):
                g.step(1)
                if k % 3 == 2: u32.PostMessageW(g.hwnd, 0x0100, 0x31, 1 | (0x02 << 16) | (1 << 30))
                drift = max(drift, float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]])))
                if k == 14: frames.append(g.shot().crop((160, 200, 480, 480)))
            g.key_up("turnleft")
            if extra: g.key_up(extra)
            g.advance(0.5)
            out.append("%s drift %.1f cm" % (label, drift))
        turn("unarmed")
        g.press("4"); settle(g, 1.5); g.advance(2.0)                     # silenced pistol drawn
        turn("pistol")
        turn("sneaking", "sneak")
        p0 = np.array(g.hero_pos()); g.hold("forward", 1.0)
        out.append("walk off %.0f cm" % float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]])))
        frames.append(g.shot().crop((160, 200, 480, 480)))
        print("%-9s %s, alive %s" % (tag, ", ".join(out), g.alive()))
        rows.append(frames)
    finally:
        g.close()
s = Image.new("RGB", (320 * 4, 280 * 2))
for r, fr in enumerate(rows):
    for i, im in enumerate(fr): s.paste(im, (320 * i, 280 * r))
s.save(os.path.join(TOOLS, "test-results", "turn_slot_effects.png"))
