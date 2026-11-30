"""Screens: third-person view of 47 running with each key combo (sprint modifier), strip per combo."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from fp_probe import PL
from PIL import Image

def main():
    combos = [c.split("+") for c in (sys.argv[1] if len(sys.argv) > 1 else "left+run,right+run,back+run,forward+run").split(",")]
    plugins = [os.path.join(PL, "c47turn.asi"), os.path.join(PL, "c47menu.asi")]
    out = os.path.join(TOOLS, "test-results", "sprint"); os.makedirs(out, exist_ok=True)
    rows = []
    for mode in combos:
        g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins)
        try:
            g.advance(2); ims = []
            for k in mode: g.key_down(k); g.step(1)
            for i in range(6): g.step(5); ims.append(g.shot().resize((320, 240)))
        finally: g.close()
        s = Image.new("RGB", (320 * len(ims), 240))
        for i, im in enumerate(ims): s.paste(im, (320 * i, 0))
        rows.append(s)
    full = Image.new("RGB", (rows[0].width, 240 * len(rows)))
    for i, r in enumerate(rows): full.paste(r, (0, 240 * i))
    full.save(os.path.join(out, "sprint_strip.png")); print(os.path.join(out, "sprint_strip.png"))
main()
