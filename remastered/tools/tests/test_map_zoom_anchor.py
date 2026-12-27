"""Automated headless test: the laptop map's wheel zoom heads for the mouse, also with the widescreen fix
(c47menu laptop.rs map_anchor; playtest 003: "zoom heads into a corner").

Runs WIDE (C47_WIDE=1: h1w + 1280x720, the owner's setup) unless `--43`. C1_2 briefing laptop, Enter x3 = the map.
  1. cursor on the LEFT part of the map viewport, wheel up x3 -> screenshot L; wheel down x8 (fully out: the engine
     re-centres the view there)
  2. cursor on the RIGHT part, wheel up x3 -> screenshot R
Zooming about a point keeps that point still, so L and R show the map shifted by about (scale - 1) x (cursor
distance) - ~120 px for 3 notches (x1.63) and 200 px apart. The shift between L and R is measured over the (blurred)
map viewport. Before the fix the zoom point was leftover memory: both zooms ended in the same
corner (shift ~0). `--stock`: no plugin (expected to FAIL: the wheel does nothing).
"""
import os, sys
import numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
if "--43" not in sys.argv: os.environ["C47_WIDE"] = "1"
import headless
from test_map_zoom import find_location, zoom, wheel, ASI

RUN_ALONE = True      # menu route by keys and cursor (see HEADLESS.md)
MUTATE = [("ini", "c47menu", "Menu", "LaptopKeys", "0"), ("no_plugin", "c47menu")]   # lib.rs:377
OUT = os.path.join(TOOLS, "test-results", "map_zoom_anchor")
VIEW = (140, 135, 598, 412)            # map viewport, 640x480 laptop coordinates
LEFT, RIGHT = (269, 274), (469, 274)
CENTRE = (369, 274)

def crop(g, path):
    im = Image.open(path).convert("L")
    (x0, y0), (x1, y1) = g.menu_px(VIEW[0], VIEW[1], im.size), g.menu_px(VIEW[2], VIEW[3], im.size)
    # blurred: the map's scanline pattern would otherwise dominate the match
    return np.asarray(im.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(4)), dtype=np.float64), (x1 - x0) / 458.0

def shift(a, b):
    """(dx, dy) that best lines a up with b (mean squared difference over the overlap, 2 px steps)."""
    best = None
    for dx in range(-240, 241, 2):
        for dy in range(-40, 41, 2):
            x0, x1 = max(0, dx), min(a.shape[1], a.shape[1] + dx); y0, y1 = max(0, dy), min(a.shape[0], a.shape[0] + dy)
            if x1 - x0 < a.shape[1] // 3: continue
            e = float(np.mean((a[y0:y1, x0:x1] - b[y0 - dy:y1 - dy, x0 - dx:x1 - dx]) ** 2))
            if best is None or e < best[0]: best = (e, dx, dy)
    return best[1], best[2]


def main():
    os.makedirs(OUT, exist_ok=True)
    stock = "--stock" in sys.argv
    wide = os.environ.get("C47_WIDE") == "1"
    tag = ("wide_" if wide else "43_") + ("stock_" if stock else "")
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True, plugins=[] if stock else [ASI])
    ok = False
    try:
        g.menu_start_level("C1_2"); g.advance(3)
        for _ in range(3): g.press("enter"); g.advance(3)     # Mission -> Target -> Location (map)
        p = find_location(g)
        assert p is not None, "StateLocation not found (map page not up?)"
        z0 = zoom(g, p)
        shots = []
        for name, pt in (("left", LEFT), ("right", RIGHT)):
            g.menu_point(*pt); g.advance(0.3)
            wheel(g, 3); zi = zoom(g, p)
            path = os.path.join(OUT, tag + name + ".png"); g.shot(path); shots.append(path)
            print("cursor %-5s %s: distance %.0f -> %.0f" % (name, pt, z0, zi))
            wheel(g, -8)
        (a, k), (b, _) = crop(g, shots[0]), crop(g, shots[1])
        dx, dy = shift(a, b)
        s = z0 / max(zi, 1.0)
        want = (s - 1.0) * (RIGHT[0] - LEFT[0]) * k               # screenshot px
        print("zoom x%.2f; map shift between the two zooms: dx %d dy %d px (expected about +-%.0f, 0)" % (s, dx, dy, want))
        ok_in = zi < z0 * 0.8 and abs(abs(dx) - want) < want * 0.35 and abs(dy) < want * 0.2
        # 3. zoom OUT (playtest 005: one notch back and one forward must return to the exact start view, which a
        # still point under the cursor gives; the 004 mirrored point did not): zoom in x4 at the viewport centre, then
        # the cursor left / right and wheel down x2. The point under the cursor stays put, so the view moves AWAY from
        # the cursor: the shift between the two must have the OPPOSITE sign to zooming in (test_map_zoom: round trip)
        outs = []
        for name, pt in (("left", LEFT), ("right", RIGHT)):
            g.menu_point(*CENTRE); g.advance(0.3); wheel(g, 4)
            g.menu_point(*pt); g.advance(0.3); wheel(g, -2); zo = zoom(g, p)
            path = os.path.join(OUT, tag + "out_" + name + ".png"); g.shot(path); outs.append(path)
            print("zoom out, cursor %-5s: distance %.0f" % (name, zo))
            wheel(g, -8)
        (a2, _), (b2, _) = crop(g, outs[0]), crop(g, outs[1])
        dxo, dyo = shift(a2, b2)
        print("zoom out: map shift between the two: dx %d dy %d px (zoom in gave dx %d; opposite sign = the point under the cursor stays)"
              % (dxo, dyo, dx))
        ok_out = abs(dxo) >= 20 and (dxo > 0) != (dx > 0) and abs(dyo) < abs(dxo) * 0.5
        print("zoom in follows the mouse %s, zoom out keeps the cursor point still %s" % (ok_in, ok_out))
        ok = ok_in and ok_out and g.alive()
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
