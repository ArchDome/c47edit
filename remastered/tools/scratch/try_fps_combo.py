"""Scratch: first-person camera placement. For each FORWARD,DROP pair: write the dev DLL's ini, walk / run / strafe /
sneak, then draw the Silverballer and fire; 12 frames per pair into fps/combo_<f>_<d>.png.
python scratch/try_fps_combo.py 15,10 20,15 ..."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from headless import u32, wintypes, ctypes
from PIL import Image
OUT = os.path.join(TOOLS, "test-results", "fps")
ASI = os.path.join(TOOLS, "..", "plugins", "c47menu", "target", "i686-pc-windows-gnu", "release", "c47menu.dll")

def run(fwd, drop, axis=5):
    if fwd >= 0: open(ASI[:-4] + ".ini", "w").write("[Menu]\nFirstPersonForward=%d\nFirstPersonDrop=%d\nFirstPersonAxis=%d\n"
                                       % (fwd, drop, axis))
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall"], plugins=[ASI])
    shots = []
    try:
        g.advance(2); g.press("v"); g.advance(2)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
        def snap():
            p = os.path.join(OUT, "c%d_%d.png" % (axis, len(shots))); g.shot(p); shots.append(p)
        g.hold("forward", 0.6); snap(); g.hold("forward", 0.4); snap()
        g.key_down("run"); g.hold("forward", 0.6); snap(); g.key_up("run")
        g.hold("left", 0.5); snap(); g.hold("back", 0.5); snap()
        g.key_down("sneak"); g.step(30); g.hold("forward", 0.6); snap(); g.key_up("sneak"); g.step(30)
        for _ in range(3): g.press("pagedown"); g.step(3)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
        snap(); g.hold("forward", 0.6); snap()
        u32.PostMessageW(g.hwnd, 0x0201, 1, c)
        for _ in range(4): g.step(4); snap()
        u32.PostMessageW(g.hwnd, 0x0202, 0, c)
    finally:
        g.close()
    s = Image.new("RGB", (320 * 4, 240 * 3))
    for i, p in enumerate(shots): s.paste(Image.open(p).resize((320, 240)), (320 * (i % 4), 240 * (i // 4)))
    out = os.path.join(OUT, "combo_%d_%d_a%d.png" % (fwd, drop, axis)); s.save(out); print(out)

for a in sys.argv[1:]:
    v = list(map(int, a.split(","))); run(*v)
