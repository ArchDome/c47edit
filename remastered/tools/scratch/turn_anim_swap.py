"""Scratch: turn on the spot without the stepping turn animation? 47's set-up looks up 'Turn*L*' / 'Turn*R*'
(HitmanDlc 0xfef04c8 / 0xfef04c0, used at 0xfdddf46 / 0xfdddf5b); patched at load to 'Std_Po*' (the standing pose).
Strip of frames while holding TurnLeft (key 1), stock vs patched, plus the rotation turned and 47's position drift."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
from PIL import Image
L_RVA, R_RVA = 0xfef04c8 - 0xfcc0000, 0xfef04c0 - 0xfcc0000
rows = []
for tag in ("stock", "slot copy"):
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"])
    try:
        g.advance(2)
        if tag == "slot copy":                      # Std_Pose slot (+0xae1) over the turn slots (+0x20a9, +0x214d)
            h = g.hero(); std = g.p.read(h + 0xae1, 0xa4)
            g.p.write(h + 0x20a9, std); g.p.write(h + 0x214d, std)
        y0 = g.hero_yaw(); p0 = np.array(g.hero_pos()); frames = []; drift = 0.0
        g.key_down("turnleft")
        for k in range(36):
            g.step(1)
            if k % 3 == 2: headless.u32.PostMessageW(g.hwnd, 0x0100, 0x31, 1 | (0x02 << 16) | (1 << 30))
            drift = max(drift, float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]])))
            if k % 6 == 5: frames.append(g.shot().crop((200, 280, 440, 480)))
        g.key_up("turnleft")
        turned = (g.hero_yaw() - y0 + 540) % 360 - 180
        print("%-8s turned %.0f deg in 36 frames, position drift up to %.1f cm, alive %s" % (tag, turned, drift, g.alive()))
        rows.append(frames)
    finally:
        g.close()
s = Image.new("RGB", (240 * 6, 200 * len(rows)))
for r, fr in enumerate(rows):
    for i, im in enumerate(fr[:6]): s.paste(im, (240 * i, 200 * r))
s.save(os.path.join(TOOLS, "test-results", "turn_anim_swap.png"))
