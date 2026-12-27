"""Automated headless test: the item menu shows each row's quick key in a small square on its left
(c47menu inv_squares.rs; playtest 004, Half-Life 2 style).

Lockstep C1_4 with "giveall", c47menu loaded, PageDown opens the item menu. Read independently: the menu's rows
(name + layout y, test_quick_items.menu). Checks:
  - every row of a weapon class / misc item has a square, none for the holster / cancel rows;
  - each square's digit is the row's class: 1 melee / fibre wire, 2 pistols, 3 SMGs, 4 shotguns, 5 assault rifles,
    6 sniper rifles, 9 binoculars, 0 everything else;
  - the screenshot shows the square's light frame left of the row and its dark inside (pixels at the square).
Screenshot: test-results/key_squares.png. `--stock`: without the plugin (expected to FAIL).
"""
import os, sys, time
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_quick_items import ASI, menu

RUN_ALONE = True                     # the plugin's worker refreshes the rows on the wall clock
MUTATE = [("ini", "c47menu", "Menu", "KeySquares", "0")]   # tests/mutate.py: lib.rs:632 SQ_ON (batch 6 notes)
OUT = os.path.join(TOOLS, "test-results", "key_squares.png")

def expect(name):
    n = name.lower()
    if n.startswith("inv"): return None
    if n.startswith(("closecombat", "shuriken")): return 1
    if n.startswith(("gunsawnoff", "riflefranchi", "riflepersuader")): return 4
    if n.startswith("gun"): return 2
    if n.startswith("sub"): return 3
    if n.startswith(("rifler93", "riflewalther", "rifleblowgun", "suitcasesniper")): return 6
    if n.startswith("rifle"): return 5
    if n.startswith("binoculars"): return 9          # quick key 9 = binoculars (playtest 018)
    return 0

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[] if stock else [ASI])
    ok = False
    try:
        g.advance(1.5)
        g.press("pagedown")
        for _ in range(20): g.step(1); time.sleep(0.02)
        g.shot(OUT)
        _, rows = menu(g)
        sq = []
        if not stock:
            for i in range(40):
                v = g.plugin_call(ASI, "c47menu_square", (i,))
                if not v: break
                sq.append((v >> 16, (v >> 4) & 0xfff, v & 0xf))
        # rows: y relative to the list; squares: absolute layout y - match them in order (holster / cancel rows have
        # no square, so the rows of a class are lined up with the squares sorted by y)
        named = [n for y, n in sorted(rows) if expect(n) is not None]
        extra = [n for y, n in rows if expect(n) is None and n.lower() not in ("invnothing", "invcancel")]
        digits = [d for x, y, d in sorted(sq, key=lambda v: v[1])]
        missing = named[len(digits):] if len(digits) < len(named) else []
        wrong = [(n, d, expect(n)) for n, d in zip(named, digits) if d != expect(n)]
        if len(digits) > len(named): extra.append("%d squares too many" % (len(digits) - len(named)))
        a = np.asarray(Image.open(OUT).convert("RGB")).astype(int)
        px_ok = False
        if sq:
            x, y, _ = sorted(sq, key=lambda v: v[1])[0]
            # inv_squares.rs (playtest 005: the 0.9 x row height squares overlapped): 55 % of the smallest gap between
            # row tops, at most 4 % of the screen height - so neighbours never touch
            ys = sorted(v[1] for v in sq); gaps = [b - c for b, c in zip(ys[1:], ys) if b - c > 2]
            pitch = min([16] + gaps); side = max(8.0, min(pitch * 0.55, a.shape[0] * 0.04))
            x1 = x - side * 0.35; x0 = x1 - side; y0 = y + (16 - side) / 2
            print("row pitch %d, square side %.1f (gap between squares %.1f)" % (pitch, side, pitch - side))
            box = a[int(y0):int(y0 + side), int(x0):int(x1)].reshape(-1, 3)
            light = float(np.mean((box[:, 1] > 150) & (box[:, 0] < box[:, 1]))); dark = float(np.mean(box.sum(1) < 90))
            px_ok = light > 0.15 and dark > 0.3 and pitch - side >= 2
            print("first square at layout (%d, %d): light-green share %.2f, dark share %.2f" % (x, y, light, dark))
        print("rows %d, squares %d; wrong digit %s; missing %s; on holster/cancel %s" % (len(rows), len(sq), wrong, missing, extra))
        ok = bool(sq) and not wrong and not missing and not extra and px_ok and g.alive()
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
