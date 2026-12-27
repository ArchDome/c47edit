"""Automated headless test: Q (Holster) works right after picking an item up off the ground (playtest 009: "When I pick
up an item off the ground, holster with Q stops working: it just reselects the item I grabbed"; c47menu items.rs,
fp_hands.rs HolsterTwoHanded).

C1_2, c47menu. 47 stands next to a world item, the pickup message (MSG_PICKUPITEM, as test_pickup_head_follow) runs, the
pickup finishes (the grabbed item is in his hand), then Q:
  one-handed item  his hands are empty;
  two-handed item  (type 2 / 8 in the right hand, slot B) the game's own Holster move (owner 2026-12-06, the design, ini
                   HolsterTwoHanded=0 - the default): the right hand is free and the item is carried in the left (slot A);
                   `--two-handed` (HolsterTwoHanded=1): the hands are empty.
Hand types are c47menu_hands[6] / [7] (B / A, 7 = empty). `--stock` = without the plugin (Q drops it: expected FAIL).
exit 0 = pass
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "scratch"))
import headless
from test_quick_items import settle, menu, in_hand, click, held
from test_holster_key import hand_types

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
RUN_ALONE = True
MUTATE = [("no_plugin", "c47menu")]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)

def main():
    stock = "--stock" in sys.argv; two = "--two-handed" in sys.argv
    asi = None if stock else ASI
    if two:
        from test_fp_always_aim import plugin_dir
        asi = plugin_dir("holster2", [("HolsterTwoHanded", "1")])
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[asi] if asi else [])
    ok = False
    try:
        import test_checkpoint as tc
        from world_items_probe import wrappers
        from item_msg_probe import send
        g.advance(2)
        if asi and asi not in g.plugin_handles:       # (tests/mutate.py no_plugin: FAIL by the verdict, not a KeyError)
            raise SystemExit("c47menu not loaded: FAIL")
        h = g.hero()
        items = [w for w in wrappers(g) if w[3] != "ROOT"]
        res = []
        for tgt in items[:4]:
            tc.move(g, h, np.array(tgt[4], dtype=float) + np.array([0.0, 5.0, 60.0])); g.advance(0.8)
            before = in_hand(g, h)
            send(g, "MSG_PICKUPITEM", tgt[8]); g.advance(3.0)
            grabbed = in_hand(g, h); tb0, ta0 = hand_types(g, asi)
            g.press("holster"); settle(g, 2.5); g.advance(1.0)
            after = in_hand(g, h); tb, ta = hand_types(g, asi)
            if tb0 in (2, 8) and not two:      # stock move (types 2 / 8): right hand free, the item in the left
                good = tb == 7 and ta in (2, 3, 8)
            else:
                good = after == "-" and tb == 7 and ta == 7
            print("item %s: in hand before %s, after pickup %s (B %d A %d), after Q %s (B %d A %d) -> %s" % (
                tgt[3], before, grabbed, tb0, ta0, after, tb, ta, "ok" if good else "BAD"))
            res.append((grabbed, good))
            if grabbed not in ("-", "InvNothing") and good: break
        # a pickup that put something in his hand must be holstered by Q (or, for a rifle, moved to the left hand)
        tested = [r for r in res if r[0] not in ("-", "InvNothing")]
        ok = bool(tested) and all(r[1] for r in tested)
    except SystemExit as e:
        print(e)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
