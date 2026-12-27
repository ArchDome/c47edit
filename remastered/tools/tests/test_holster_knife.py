"""Automated headless test: the kitchen knife picked up in C1_3 stays in 47's inventory when he holsters it (owner,
playtest 010: "the knife picked up in the kitchen disappears when I holster it"; c47menu fp_hands.rs HolsterDirect).

C1_3, c47menu. 47 is moved next to each world item named "knife" or "kitchen" (the knife's wrapper is C1-3_Kitchen), the pickup message runs
(MSG_PICKUPITEM, as test_holster_after_pickup), then Q: his hands are empty AND the knife still has a row in the item
menu. The level is the TEST build's C1_3 run through tools/rr_inventory_rows.py (feature inventory_rows: the knife gets
an item menu row; a temp copy C1_HongKong/rrinv_C1_3.zip, removed after). `--stock`: the level as it is (no row: the
knife is lost - expected FAIL). `--list`: print the level's world items and stop.   exit 0 = pass
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "scratch"))
import headless
from test_quick_items import settle, menu, in_hand, click
from test_holster_key import hand_types

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
RUN_ALONE = True
STOCK = "--stock" in sys.argv   # the CLEAN install's C1_3 (no rr_inventory_rows knife row): expected FAIL. (Until the batch 5
                                # audit --stock played the TEST install's C1_3, which the build already gives the row
                                # (inventory_rows = yes): it passed - no feature-off at all)
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)

def main():
    import shutil
    sys.path.insert(0, TOOLS); import rr_inventory_rows
    lvl = "C1_HongKong/C1_3.zip"
    out = os.path.join(TOOLS, "test-results", "inventory_rows"); os.makedirs(out, exist_ok=True)
    z = os.path.join(out, "C1_3.zip")
    if STOCK:
        shutil.copy2(os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH", lvl), z)
    else:
        print(rr_inventory_rows.apply_zip(os.path.join(headless.GAME, lvl), z) or "no rows added")
    lvl = "C1_HongKong/rrinv_C1_3.zip"; shutil.copy2(z, os.path.join(headless.GAME, lvl))
    try: run(lvl)
    finally:
        if lvl.endswith("rrinv_C1_3.zip"): os.remove(os.path.join(headless.GAME, lvl))

def run(lvl):
    g = headless.Game(lvl, lock=True, cmds=["god 1", "invisible 1"], plugins=[ASI])
    ok = False
    try:
        import test_checkpoint as tc
        from world_items_probe import wrappers
        from item_msg_probe import send
        g.advance(2)
        h = g.hero()
        items = [w for w in wrappers(g) if w[3] != "ROOT"]
        if "--list" in sys.argv:
            for w in items: print(w[3], w[4])
            sys.exit(0)
        knives = [w for w in items if "knife" in w[3].lower() or "kitchen" in w[3].lower()]   # its wrapper: "C1-3_Kitchen"
        print("knife items:", [w[3] for w in knives])
        for tgt in knives[:3]:
            tc.move(g, h, np.array(tgt[4], dtype=float) + np.array([0.0, 5.0, 60.0])); g.advance(0.8)
            send(g, "MSG_PICKUPITEM", tgt[8]); g.advance(3.0)
            grabbed = in_hand(g, h)
            if grabbed in ("-", "InvNothing"): print("%s: not picked up" % tgt[3]); continue
            g.press("pagedown"); g.step(3); _, rows0 = menu(g)
            g.shot(os.path.join(TOOLS, "test-results", "inventory_rows", "menu_knife_row.png"))
            click(g); g.advance(0.8)
            print("item menu before Q: %s; in hand %s" % ([r[1] for r in rows0], in_hand(g, h)))
            g.press("holster"); settle(g, 2.5); g.advance(1.0)
            after = in_hand(g, h); tb, ta = hand_types(g, ASI)
            g.press("pagedown"); g.step(3); lst, rows = menu(g)
            g.shot(os.path.join(TOOLS, "test-results", "inventory_rows", "menu_after_q.png"))
            names = [r[1] for r in rows]
            click(g); g.advance(0.5)
            kept = any("knife" in n.lower() for n in names)
            print("%s: picked up %s; after Q %s (B %d A %d); item menu rows %s" % (tgt[3], grabbed, after, tb, ta, names))
            ok = after == "-" and tb == 7 and ta == 7 and kept
            break
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
