"""Draw 47's legs from test_foot_stance's bone dumps (model space: x sideways, y up, z along him), side view and front view,
one row per stop, stock (FootStance=0) next to mod (FootStance=1) for the same stop.
    python tools/re/draw_legs.py [stop ...]      e.g. "005 +0 20"; default: every stop that is BAD in stock
Writes tools/test-results/foot_stance/legs_side_front.png. Left leg blue, right leg orange; dots = toes.
"""
import json, os, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
D = os.path.join(TOOLS, "test-results", "foot_stance")
CHAIN = {"L": ["Pelvis", "LThigh", "LCalf", "LFoot", "LToe"], "R": ["Pelvis", "RThigh", "RCalf", "RFoot", "RToe"]}
COL = {"L": (70, 140, 255), "R": (255, 150, 40)}
S, W, H = 2.2, 200, 300                                   # px per cm, panel size

def panel(bones, axis, title):
    im = Image.new("RGB", (W, H), (24, 24, 24)); d = ImageDraw.Draw(im)
    toe = min(bones["LToe"][1], bones["RToe"][1])
    pt = lambda p: (W / 2 + p[axis] * S, H - 20 - (p[1] - toe) * S)
    d.line([(0, H - 20), (W, H - 20)], fill=(90, 90, 90))
    for side, ch in CHAIN.items():
        d.line([pt(bones[n]) for n in ch], fill=COL[side], width=3)
        x, y = pt(bones[ch[-1]]); d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=COL[side])
    d.text((4, 4), title, fill=(230, 230, 230))
    return im

def main():
    st = {r["stop"]: r for r in json.load(open(os.path.join(D, "stock_legs.json")))}
    md = {r["stop"]: r for r in json.load(open(os.path.join(D, "mod_legs.json")))}
    stops = sys.argv[1:] or [s for s, r in st.items() if r["gap"] > 5 and s in md]
    rows = []
    for s in stops:
        cells = []
        for tag, src in (("before", st), ("after", md)):
            r = src.get(s)
            if r is None: cells += [Image.new("RGB", (W, H)), Image.new("RGB", (W, H))]; continue
            cells.append(panel(r["bones"], 2, "%s %s side  gap %.1f" % (tag, s, r["gap"])))
            cells.append(panel(r["bones"], 0, "%s front" % tag))
        rows.append(cells)
    out = Image.new("RGB", (W * 4, H * len(rows)))
    for y, cells in enumerate(rows):
        for x, c in enumerate(cells): out.paste(c, (x * W, y * H))
    p = os.path.join(D, "legs_side_front.png"); out.save(p); print(p, len(rows), "stops")

if __name__ == "__main__":
    main()
