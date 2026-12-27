"""In game (lockstep, real menu -> laptop -> mission route): ticking / unticking items in the briefing laptop's
shop changes what 47 starts the mission with.  Main menu -> level list -> "Ambush at the Wang Fou Restaurant" (C1_2)
-> laptop pages (Enter) -> Equipment: click the Oyabun knife and the Desert Eagle checkboxes -> Enter starts the
mission.  The profile (Hitman.sav) remembers the loadout, so the test reads each checkbox from the screenshot before
and after (both must flip), restores Hitman.sav afterwards, and checks the mission against the final state.
Mission oracle: the engine log names the ammo of every item 47 starts with ("Inv pic not initialized yet for AmmoX"):
AmmoKnife <=> knife bought, AmmoMagnum <=> Desert Eagle bought.  Screens: test-results/shop_buy_*.png.  exit 0 = pass"""
import os, shutil, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless

OUT = os.path.join(TOOLS, "test-results")
CHECKBOX_X = 150                                         # Equipment page, 640x480 screenshot pixels
# C1_2's list since the syringe is sold in every shop (8d61930e, 2026-12-23); the row under the Eagle is the silenced Beretta
ROWS = {"knife": 130, "wire": 145, "syringe": 160, "loud_silverballer": 175, "desert_eagle": 190, "beretta_sd": 205}

def ticked(g, name):
    p = os.path.join(OUT, "shop_buy_%s.png" % name); g.menu_point(320, 330); g.shot(p)    # cursor off the boxes
    a = np.asarray(Image.open(p).convert("L"), dtype=float)
    out = {}
    for k, y in ROWS.items():
        px, py = g.menu_px(CHECKBOX_X, y, (a.shape[1], a.shape[0]))       # 640x480 menu coords -> this screenshot
        out[k] = a[py - 4:py + 5, px - 4:px + 5].mean() > 100
    return out

def main():
    sav = os.path.join(headless.GAME, "Hitman.sav"); bak = sav + ".rrtest"
    shutil.copy2(sav, bak)
    try:
        g = headless.Game(None, lock=True, timeout=120, own_profile=True)
        try:
            g.capture_log()
            g.menu_start_level("C1_2", laptop_pages=4)                                   # .. Equipment page
            g.advance(2)
            before = ticked(g, "before")
            g.menu_click(CHECKBOX_X, ROWS["knife"]); g.advance(1)
            g.menu_click(CHECKBOX_X, ROWS["desert_eagle"]); g.advance(1)
            after = ticked(g, "after")
            g.take_log(); g.press("enter"); g.advance(10)                               # start the mission
            g.press("pagedown"); g.step(4); g.advance(0.5); g.shot(os.path.join(OUT, "shop_buy_items.png"))
            ammo = sorted(set(l.split("for ")[-1].strip(". \r\n") for l in g.take_log() if "Inv pic not initialized" in l))
        finally:
            g.close()
    finally:
        os.replace(bak, sav)
    flipped = all(after[k] != before[k] for k in ("knife", "desert_eagle"))
    mission = ("AmmoKnife" in ammo) == after["knife"] and ("AmmoMagnum" in ammo) == after["desert_eagle"]
    ok = flipped and mission
    print("knife %s->%s, Desert Eagle %s->%s; mission ammo %s; %s" % (
        before["knife"], after["knife"], before["desert_eagle"], after["desert_eagle"], ammo, "PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
