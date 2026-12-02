"""Automated headless test: Q = Holster (playtest 006 owner note "Q drops everything in his hands; behave like Holster in
the inventory"; c47menu items.rs holster_init + window.rs).

C1_4, "giveall", c47menu loaded. A weapon is taken from the item menu (quick key 3 + click: an SMG), then Q (the key
Hitman.cfg maps to EmptyHands): the hands are empty, the weapon is still in the inventory (its row is in the item menu)
and the item menu is closed again - the stock key drops it. `--stock` (no plugin) = expected FAIL.   exit 0 = pass
"""
import os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from test_quick_items import settle, menu, in_hand, click, held

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
RUN_ALONE = True
headless.Game.KEYS.update({"3": (0x33, 0x04)})

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"],
                      plugins=[] if stock else [ASI])
    ok = False
    try:
        g.advance(1.5)
        hero = g.hero()
        g.press("3"); settle(g, 2.0); click(g); g.advance(1.5)
        before = in_hand(g, hero)
        g.press("holster"); settle(g, 2.5); g.advance(1.0)
        after = in_hand(g, hero)
        name, _ = held(g)                      # opens the menu, reads the bar (the item in hand), clicks it
        g.press("pagedown"); g.step(3); lst, rows = menu(g)
        names = [r[1] for r in rows]
        click(g); g.advance(0.5)
        inv = any(before.lower() in n.lower() for n in names)   # the hand's name "Uzi" is the row's "SubUzi"
        print("in hand before Q: %s, after: %s; bar after: %s; weapon still in the inventory: %s" % (
            before, after, name, inv))
        ok = before not in ("-", "InvNothing") and after == "-" and inv
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
