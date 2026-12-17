"""Scratch (a2, draw distance step 1): first person (c47menu F1) at the F12 010 spot so 47 doesn't hide the end of
C1_4's street; yaw sweep YAW0 + (-SPAN..+SPAN, STEP) -> test-results/fp_sweep/<tag>_y<d>.png and a contact sheet.
python scratch/probe_fp_sweep.py [--pos x,y,z] [--yaw0 deg] [--step 2] [--span 20] [--tag t]
"""
import os, sys, math, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
from PIL import Image

OUT = os.path.join(TOOLS, "test-results", "fp_sweep"); os.makedirs(OUT, exist_ok=True)
def arg(name, dflt): return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else dflt
POS = tuple(float(v) for v in arg("--pos", "-190.1,-6.0,-175.3").split(","))
YAW0 = float(arg("--yaw0", "-177.7")); STEP = int(arg("--step", "2")); SPAN = int(arg("--span", "20")); TAG = arg("--tag", "s")

def place(g, pos, yaw):
    h = g.hero(); c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    bm = g.remote.alloc(struct.pack("<9f", c, 0, s, 0, 1, 0, -s, 0, c) + bytes(16))
    bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h)

def main():
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, timeout=300, cmds=["god 1", "invisible 1"], plugins=[tc.ASI] + ([os.environ["GFX"]] if os.environ.get("GFX") else []))
    shots = []
    try:
        tc.run(g, 3.0)
        place(g, POS, YAW0); tc.run(g, 1.0)
        g.press("f1"); tc.run(g, 2.0)
        for d in range(-SPAN, SPAN + 1, STEP):
            place(g, POS, YAW0 + d); tc.run(g, 1.0)
            p = os.path.join(OUT, "%s_y%+d.png" % (TAG, d)); g.shot(p); shots.append((d, p))
            print("yaw %+d hero %s" % (d, [round(v) for v in g.hero_pos()]), flush=True)
    finally:
        g.close()
    ims = [Image.open(p).convert("RGB").resize((320, 240)) for _, p in shots]
    cols = 4; rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (320 * cols, 240 * rows))
    for i, im in enumerate(ims): sheet.paste(im, (320 * (i % cols), 240 * (i // cols)))
    sheet.save(os.path.join(OUT, "%s_sheet.png" % TAG))

if __name__ == "__main__":
    main()
