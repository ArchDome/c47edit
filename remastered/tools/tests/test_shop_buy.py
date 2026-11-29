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
from test_menu_click import TO_LEVEL_LIST, ROW_Y

OUT = os.path.join(TOOLS, "test-results")
RUN_ALONE = True        # run_all: after the parallel batch (under 7+ concurrent games the laptop misses the clicks)
CHECKBOX_X = 150                                         # Equipment page, 640x480 screenshot pixels
ROWS = {"knife": 130, "wire": 145, "loud_silverballer": 160, "desert_eagle": 175, "silverballer": 190}

def ticked(g, name):
    p = os.path.join(OUT, "shop_buy_%s.png" % name); g.menu_point(320, 330); g.shot(p)    # cursor off the boxes
    a = np.asarray(Image.open(p).convert("L"), dtype=float)
    return {k: a[y - 4:y + 5, CHECKBOX_X - 4:CHECKBOX_X + 5].mean() > 100 for k, y in ROWS.items()}

def main():
    sav = os.path.join(headless.GAME, "Hitman.sav"); bak = sav + ".rrtest"
    shutil.copy2(sav, bak)
    try:
        g = headless.Game(None, lock=True, timeout=120)
        try:
            g.capture_log()
            for s in TO_LEVEL_LIST.split(","):
                if s.startswith("w"): g.advance(float(s[1:]))
                else: g.press(s)
            g.menu_click(120, ROW_Y(2)); g.step(10); g.press("enter"); g.advance(10)   # C1_2 -> its laptop
            for _ in range(4): g.press("enter"); g.advance(1.5)                         # briefing .. Equipment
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
