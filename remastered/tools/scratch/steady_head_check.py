"""Scratch: c47turn SteadyHead on vs off (plugin copy + ini). 47 turns on the spot 36 frames (key 1); per frame the
head's horizontal position on screen (centroid of skin-coloured pixels in the 47 area); sway = its spread (std, px).
Strips saved side by side."""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
from PIL import Image
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47turn.asi")
u32 = headless.u32
rows = []
for on in (0, 1):
    d = os.path.join(TOOLS, "test-results", "steadyhead_%d" % on); os.makedirs(d, exist_ok=True); shutil.copy2(ASI, d)
    with open(os.path.join(d, "c47turn.ini"), "w") as f: f.write("[Turn]\nSteadyHead=%d\n" % on)
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[os.path.join(d, "c47turn.asi")])
    try:
        g.advance(2)
        xs = []; frames = []
        g.key_down("turnleft")
        for k in range(36):
            g.step(1)
            if k % 3 == 2: u32.PostMessageW(g.hwnd, 0x0100, 0x31, 1 | (0x02 << 16) | (1 << 30))
            im = g.shot(); a = np.asarray(im.convert("RGB"), dtype=np.int16)[300:420, 200:440]
            skin = (a[:, :, 0] > 150) & (a[:, :, 1] > 90) & (a[:, :, 1] < 170) & (a[:, :, 2] < 120) & (a[:, :, 0] - a[:, :, 2] > 60)
            ys, xx = np.nonzero(skin)
            if len(xx) > 50: xs.append(float(xx.mean()))
            if k % 6 == 5: frames.append(im.crop((200, 280, 440, 480)))
        g.key_up("turnleft")
        print("SteadyHead=%d: head x spread %.1f px over %d frames (range %.1f), alive %s" % (on, np.std(xs), len(xs), max(xs) - min(xs), g.alive()))
        rows.append(frames)
    finally:
        g.close()
s = Image.new("RGB", (240 * 6, 200 * 2))
for r, fr in enumerate(rows):
    for i, im in enumerate(fr[:6]): s.paste(im, (240 * i, 200 * r))
s.save(os.path.join(TOOLS, "test-results", "steady_head.png"))
