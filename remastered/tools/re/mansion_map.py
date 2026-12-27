"""C1_4: Lee Hong's mansion, floor by floor, with what each guard sees (a recording of mansion_watch.py).

    python tools/re/mansion_map.py REC.json OUT.png [--at SECONDS] [--title TEXT] [--route ROUTE.json]

Facings come from the running game. levelmap.py's static picture has every man in the mansion turned round by 180
degrees (it reads the object's z row; checked against the walking patrol, 2026-12-25).
Solid red = seen at that moment, light red = seen at some time in the recording, number = share of the time.
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path.insert(0, TOOLS)
import numpy as np
from PIL import Image, ImageDraw
import levelmap as LM

CROP = (-1350, 10550, 1150, 13150)
FLOORS = [("Ground floor", 60, 420, lambda y: 0 < y < 330), ("Top floor", 660, 960, lambda y: 330 <= y)]
FOV, RANGE = 140, 3000


def maps(): return [(t, LM.Map("C1_4", crop=CROP, floor=f, cut=c, mpp=0.02, use_zones=False), on) for t, f, c, on in FLOORS]


def cone(m, g, blk): return LM.los_mask(m.view, blk, g[0], g[2], g[1], RANGE, FOV, g[3], m.G)


def draw(title, m, on, rec, at, route=None):
    v = m.view; img = LM.base_image(v, m.G, m.walls, m.cover, m.water, None).convert("RGBA")
    blk = m.blockers(); now = min(rec, key=lambda r: abs(r["t"] - rec[0]["t"] - at))
    n = np.zeros((v.h, v.w), np.float32); steps = rec[::max(1, len(rec) // 120)]; cache = {}
    for r in steps:                                      # share of the time a spot is in somebody's view
        one = Image.new("L", (v.w, v.h), 0); d = ImageDraw.Draw(one)
        for g in r["g"].values():
            if not on(g[1]): continue
            k = (round(g[0] / 10), round(g[2] / 10), round(g[3] / 5))
            if k not in cache: cache[k] = cone(m, g, blk)
            d.polygon(cache[k], fill=1)
        n += np.asarray(one)
    n /= len(steps)
    red = np.zeros((v.h, v.w, 4), np.uint8); red[..., 0] = 255; red[..., 1] = 60; red[..., 2] = 40; red[..., 3] = (n * 150).astype(np.uint8)
    img = Image.alpha_composite(img, Image.fromarray(red, "RGBA"))
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov); f = LM.font(17, True)
    for name, g in now["g"].items():
        if not on(g[1]): continue
        d.line(cone(m, g, blk), fill=(200, 20, 10, 230), width=2)
    for name in now["g"]:
        tr = [v.px(r["g"][name][0], r["g"][name][2]) for r in rec if on(r["g"][name][1])]
        if len(tr) > 1: d.line(tr, fill=(255, 220, 60, 230), width=3)
    for name, g in now["g"].items():
        if not on(g[1]): continue
        LM.draw_char(d, v, g, g[3], (80, 160, 255) if name == "LeeHong" else (255, 50, 50), r=8); x, y = v.px(g[0], g[2])
        LM.draw_text(d, (x + 10, y - 9), name.replace("Panic", ""), f)
    if route:
        pts = [v.px(p[1], p[3]) for p in route if on(p[2])]
        if len(pts) > 1: d.line(pts, fill=(60, 230, 255, 255), width=5)
    LM.draw_text(d, (12, 10), title, LM.font(28, True), fill=(255, 220, 60))
    return Image.alpha_composite(img, ov).convert("RGB")


def main():
    a = sys.argv; opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    rec = json.load(open(a[1])); route = json.load(open(opt("--route"))) if "--route" in a else None
    ims = [draw((opt("--title", "") + "  " + t).strip(), m, on, rec, float(opt("--at", 20)), route) for t, m, on in maps()]
    out = Image.new("RGB", (sum(i.width for i in ims) + 20, ims[0].height), (12, 16, 20)); x = 0
    for i in ims: out.paste(i, (x, 0)); x += i.width + 20
    out.save(a[2]); print(a[2], out.size)


if __name__ == "__main__": main()
