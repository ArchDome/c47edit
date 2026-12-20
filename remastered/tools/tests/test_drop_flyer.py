"""Automated headless test: FIXES "Can't drop the flyer" - the C1_4 BrothelInvitation (the bartender's flyer).
C1_4 (c47menu loaded), no sound. 47 picks the flyer up with the engine's own MSG_PICKUPITEM (the walk through the
bar is not needed: walk_c1_4 s_flyer cannot reach the bartender headless without calibration), the item menu is
stepped to the flyer, the click takes it in hand, then the drop key (G).
Pass = it is in 47's inventory and in hand before; after G: gone from the inventory, not in hand, the flyer's world
position (wrapper +8 plus its parent's) within 300 cm of 47 sideways and 150 cm vertically (lying near his feet, not
fallen through the floor) 4 s after the drop.
"""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "scratch"))
import headless, walklib
import test_quick_items as Q
from world_items_probe import wrappers
from item_msg_probe import send, inv
RUN_ALONE = True

def flyer(g):
    return [w for w in wrappers(g) if "BrothelInvitation" in w[2]]

def main():
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[Q.ASI], sound=False)
    try:
        g.advance(3); g.press("esc"); g.advance(1)
        hero = g.hero(); fl = flyer(g)
        assert fl, "no BrothelInvitation wrapper in C1_4"
        send(g, "MSG_PICKUPITEM", fl[0][8]); g.advance(3)
        names = [m for _, m in inv(g)]; print("inventory after pickup:", names)
        class F: pass
        f = F(); f.g = g; held = "-"
        for _ in range(30):
            g.press("pagedown"); g.step(3)
            try: bar = walklib.Walk.item_bar(f)
            except Exception: bar = None
            if bar and "invit" in str(bar).lower(): Q.click(g); g.advance(1.0); held = Q.in_hand(g, hero); break
        print("in hand:", held)
        g.press("drop"); g.advance(4.0)
        names2 = [m for _, m in inv(g)]; held2 = Q.in_hand(g, hero); print("after G: inventory", names2, "in hand", held2)
        h = np.array(g.hero_pos()); ok_pos = False
        for o, holder, model, pname, pos, ppos, mpos, mparn, ref in flyer(g):
            p = np.array(pos, float) + np.array(ppos, float)
            print("flyer at", [round(v) for v in p], "47 at", [round(v) for v in h])
            ok_pos = ok_pos or (np.linalg.norm((p - h)[[0, 2]]) < 300 and abs(p[1] - h[1]) < 150)
        ok = ("BrothelInvitation" in names and held == "BrothelInvitation" and "BrothelInvitation" not in names2
              and held2 != "BrothelInvitation" and ok_pos)
        print("PASS" if ok else "FAIL"); return 0 if ok else 1
    finally: g.close()

if __name__ == "__main__": sys.exit(main())
