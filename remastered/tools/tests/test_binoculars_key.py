"""Automated headless test: 9 = binoculars (owner, playtest 018; c47menu quick slot 8, Quick8Key=57 / Quick8=Binoculars*).

C1_4 with "giveall" and c47menu loaded with its built-in defaults (no ini next to it): 9 works like the other quick
keys - the item menu opens with the bar on Binoculars, the hands unchanged; a click takes them (in hand: Binoculars)
and the menu closes. Then, without binoculars (a fresh game, no giveall: 47 starts with none), 9 does nothing: the
menu never opens (c47menu_quick_none counts the dropped key). Helpers from test_quick_items.
`--stock`: without the plugin (expected to FAIL).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_quick_items as Q

MUTATE = [("ini", "c47menu", "Menu", "Quick8Key", "0")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True        # wall-clock plugin timing (as test_quick_items)
headless.Game.KEYS.update({"9": (0x39, 0x0A)})

def main():
    stock = "--stock" in sys.argv
    ok = False; res = {}
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"],
                      plugins=[] if stock else [Q.ASI])
    try:
        g.advance(1.5)
        hero = g.hero()
        hands0 = Q.in_hand(g, hero)
        g.press("9"); Q.settle(g, 2.0)
        try: lst, row = Q.bar_row(g)
        except ValueError: lst, row = Q.menu(g)[0], None      # no rows shown: 9 opened nothing (a FAIL, not a crash)
        is_open = bool(g.p.u32(lst + 0x3c) & 0x100000)
        hands1 = Q.in_hand(g, hero)
        Q.click(g); g.advance(1.5)
        closed = not g.p.u32(lst + 0x3c) & 0x100000
        took = Q.in_hand(g, hero)
        print("9 -> menu %s, bar on %s, hands %s -> %s; click -> in hand %s, menu %s" % (
              "open" if is_open else "closed", row, hands0, hands1, took, "closed" if closed else "OPEN"))
        res["with"] = is_open and row == "Binoculars" and hands1 == hands0 and took == "Binoculars" and closed
    finally:
        g.close()
    if not stock:
        g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[Q.ASI])
        try:
            g.advance(1.5)
            n0 = g.plugin_call(Q.ASI, "c47menu_quick_none", ()) & 0xffff
            g.press("9"); seen = False
            for _ in range(10):
                Q.settle(g, 0.15); lst, _ = Q.menu(g); seen |= bool(g.p.u32(lst + 0x3c) & 0x100000)
            n1 = g.plugin_call(Q.ASI, "c47menu_quick_none", ()) & 0xffff
            print("no binoculars: 9 -> menu %s, keys dropped %d" % ("OPENED" if seen else "never opened", n1 - n0))
            res["without"] = not seen and n1 == n0 + 1
        finally:
            g.close()
    ok = res.get("with") and res.get("without")
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
