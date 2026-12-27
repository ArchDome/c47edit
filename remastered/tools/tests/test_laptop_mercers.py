"""Automated headless test: the laptop shows "MERCERS" instead of "CREDIT" for money (tools/rr_laptop_mercers.py,
feature mercers_label; playtest 004).

The label is painted into the laptop frame picture LaptopFrame_03 (no text key: the laptop looks up none), so the
shown label is read from a screenshot: the real menu route to C1_2's briefing laptop, Enter x4 = the Equipment
(shop) page, then the label box (x 109..183, y 429..442 of the 640x480 laptop) is compared with
  - the same box of the frame picture as built (MERCERS) and
  - the same box of the stock frame (CREDIT; the clean install's C1_2_Laptop.zip).
Pass = the screen matches MERCERS much better than CREDIT, and every built laptop (build/<release>/C*/*_Laptop.zip)
has the new label (static check of the picture). `--stock`: the test install's laptop replaced by the clean one for
the run (expected to FAIL).
"""
import glob, os, shutil, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless
import c47spk as S, rr_laptop_mercers as M

RUN_ALONE = True                    # real menu route
STOCK = "--stock" in sys.argv   # the clean C1_2 laptop (CREDIT) for the run
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 6 notes)
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
OUT = os.path.join(TOOLS, "test-results", "laptop_mercers")
x0, y0, x1, y1 = M.BOX

def frame_box(zpath):
    lv = S.Level(zpath)
    o = [o for o in lv.objects if o.name == M.NAME and o.classname == "ZWINOBJ"][0]
    pal, idx = M.decode(o.get("Squares"), 640, 480)
    return pal[idx][y0:y1, x0:x1].astype(float)

def main():
    stock = STOCK
    os.makedirs(OUT, exist_ok=True)
    lap = os.path.join(headless.GAME, "C1_HongKong", "C1_2_Laptop.zip")
    new_box, old_box = frame_box(lap), frame_box(os.path.join(FRESH, "C1_HongKong", "C1_2_Laptop.zip"))
    saved = None
    if stock:
        saved = lap + ".rrtest"; shutil.copy2(lap, saved); shutil.copy2(os.path.join(FRESH, "C1_HongKong", "C1_2_Laptop.zip"), lap)
    try:
        g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True)
        try:
            g.menu_start_level("C1_2", laptop_pages=4); g.advance(3)
            p = os.path.join(OUT, ("stock_" if stock else "") + "shop.png"); g.shot(p)
        finally:
            g.close()
    finally:
        if saved: shutil.copy2(saved, lap); os.remove(saved)
    shot = np.asarray(Image.open(p).convert("RGB")).astype(float)
    ox, oy = (shot.shape[1] - 640) // 2, (shot.shape[0] - 480) // 2
    box = shot[oy + y0:oy + y1, ox + x0:ox + x1]
    Image.fromarray(box.astype(np.uint8)).resize(((x1 - x0) * 6, (y1 - y0) * 6), Image.NEAREST).save(os.path.join(OUT, ("stock_" if stock else "") + "label.png"))
    e_new = float(np.abs(box - new_box).mean()); e_old = float(np.abs(box - old_box).mean())
    print("label box on screen vs MERCERS picture: mean abs diff %.1f; vs stock CREDIT: %.1f" % (e_new, e_old))
    built = sorted(glob.glob(os.path.join(headless.GAME, "C*", "*_Lap[tT]op.zip")))
    bad = [os.path.basename(z) for z in built if np.abs(frame_box(z) - new_box).mean() > 1.0]
    print("built laptops: %d, without the new label: %s" % (len(built), bad or "none"))
    ok = e_new < 6 and e_old > 2 * e_new and len(built) >= 11 and not bad
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
