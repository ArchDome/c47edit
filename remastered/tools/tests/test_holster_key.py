"""Automated headless test: Q = Holster (playtest 006 owner note "Q drops everything in his hands; behave like Holster in
the inventory"; c47menu items.rs holster_init + window.rs; fp_hands.rs HolsterTwoHanded).

C1_4, "giveall", c47menu loaded. A weapon is taken from the item menu, then Q (the key Hitman.cfg maps to EmptyHands):
  key 3  an SMG (one-handed): the hands are empty;
  key 6  the R93 (two-handed): the game's own Holster move (owner 2026-12-06, the design, ini HolsterTwoHanded=0 - the
         default): the right hand (slot B) is free and the R93 is carried in the left (slot A, type 2/3/8), also after a
         second Q; `--two-handed` (HolsterTwoHanded=1): the hands are empty;
and the weapon is still in the inventory (its row is in the item menu) - the stock key drops it. Q never opens the item
menu (ini HolsterDirect=1: the hero's own Holster is called; c47menu_holster_direct counts them). Hand types are
c47menu_hands[6] / [7] (B / A, 7 = empty). `--stock` (no plugin) = expected FAIL.   exit 0 = pass
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from test_quick_items import settle, menu, in_hand, click, held
from test_suspicion import sym

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
RUN_ALONE = True
# HolsterDirect=0: Q goes through the item menu again (fp_hands.rs FH_DIRECT); no_plugin: the test FAILs (not KeyError)
MUTATE = [("ini", "c47menu", "Menu", "HolsterDirect", "0"), ("no_plugin", "c47menu")]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)
headless.Game.KEYS.update({"3": (0x33, 0x04), "6": (0x36, 0x07)})

def hand_types(g, asi):
    """(B, A) item types from c47menu_hands[6] / [7] (fp_hands.rs, every frame); 7 = empty."""
    if asi is None: return (7, 7)
    return tuple(int(v) for v in struct.unpack("<2f", g.p.read(sym(g, asi, "c47menu_hands") + 24, 8)))

def main():
    stock = "--stock" in sys.argv; two = "--two-handed" in sys.argv
    asi = None if stock else ASI
    if two:
        from test_fp_always_aim import plugin_dir
        asi = plugin_dir("holster2", [("HolsterTwoHanded", "1")])
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"],
                      plugins=[asi] if asi else [])
    ok = True
    try:
        g.advance(1.5)
        if asi and asi not in g.plugin_handles:       # (tests/mutate.py no_plugin: FAIL by the verdict, not a KeyError)
            print("c47menu not loaded: FAIL"); ok = False; raise SystemExit
        hero = g.hero()
        for key in ("3", "6"):
            g.press(key); settle(g, 2.0); click(g); g.advance(1.5)
            before = in_hand(g, hero); tb0, ta0 = hand_types(g, asi)
            lst0, _ = menu(g)                      # Q must not open the item menu (owner, playtest 010; HolsterDirect)
            d0 = g.p.u32(sym(g, asi, "c47menu_holster_direct")) if asi else 0
            g.press("holster"); shown = 0
            for _ in range(20): g.step(1); shown += bool(g.p.u32(lst0 + 0x3c) & 0x100000)
            settle(g, 2.5); g.advance(1.0)
            d1 = g.p.u32(sym(g, asi, "c47menu_holster_direct")) if asi else 0
            print("key %s: direct holsters %d, item menu shown in %d of 20 frames after Q" % (key, d1 - d0, shown))
            ok = ok and (asi is None or (d1 - d0 == 1 and shown == 0))
            after = in_hand(g, hero); tb, ta = hand_types(g, asi)
            name, _ = held(g)                      # opens the menu, reads the bar (the item in hand), clicks it
            g.press("pagedown"); g.step(3); lst, rows = menu(g)
            names = [r[1] for r in rows]
            click(g); g.advance(0.5)
            inv = any(before.lower() in n.lower() for n in names)   # the hand's name "Uzi" is the row's "SubUzi"
            rifle = tb0 in (2, 8)                  # the stock Holster moves types 2 / 8 to the left hand (fp_hands.rs)
            stock_move = rifle and not two
            good = (tb == 7 and ta in (2, 3, 8)) if stock_move else (after == "-" and tb == 7 and ta == 7)
            print("key %s: in hand before Q: %s (types B %d A %d), after: %s (B %d A %d); bar after: %s; still in the inventory: %s -> %s" % (
                key, before, tb0, ta0, after, tb, ta, name, inv, "ok" if good else "BAD"))
            ok = ok and before not in ("-", "InvNothing") and good and inv
            if stock_move and good:                # a second Q leaves the rifle in the left hand (not dropped)
                g.press("holster"); settle(g, 2.5); g.advance(1.0)
                tb, ta = hand_types(g, asi); print("  second Q: B %d A %d" % (tb, ta)); ok = ok and ta in (2, 3, 8)
    except SystemExit:
        pass
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
