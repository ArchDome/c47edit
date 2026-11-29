"""Scratch: quick item keys in every level (giveall): 3, 3, 4, 4, 6, 6 -> item in hand after each, menu closed."""
import os, sys, glob
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import held, menu, settle, ASI
levels = sorted(os.path.relpath(p, headless.GAME).replace("\\", "/") for p in glob.glob(os.path.join(headless.GAME, "C*", "C?_?.zip")))
if len(sys.argv) > 1: levels = [l for l in levels if any(a in l for a in sys.argv[1:])]
cat = {"3": lambda n: n.lower().startswith(("closecombat", "poisoninjection", "stun")),
       "4": lambda n: n.startswith("Gun") and n != "GunSawnOffShotgun",
       "6": lambda n: n.startswith(("Sub", "Rifle")) or n == "GunSawnOffShotgun"}
for rel in levels:
    try:
        g = headless.Game(rel, lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
    except Exception as e:
        print("%-32s START FAIL %s" % (rel, e)); continue
    try:
        g.advance(2); g.press("esc"); g.advance(2)            # intro cutscene levels
        out = []; bad = False
        for k in ["3", "3", "4", "4", "6", "6"]:
            g.press(k); settle(g, 2.0)
            g.advance(2.0)                                      # let 47 finish swapping items before checking

            lst, _ = menu(g); closed = not g.p.u32(lst + 0x3c) & 0x100000
            n, _ = held(g)
            qv = g.plugin_call(ASI, "c47menu_quick"); fast = bool(qv & 0x40000000)
            if os.environ.get("QDBG"): n = n + "{row %d of %d}" % ((qv >> 8) & 0x3f, qv & 0xff)
            n = n + ("" if fast else "[stepped]")
            good = closed and (cat[k](n) or n == "InvNothing")
            bad |= not good
            out.append("%s:%s%s" % (k, n, "" if good else "(!)"))
        print("%-32s %s %s" % (rel, "OK " if not bad and g.alive() else "BAD", " ".join(out)))
    except Exception as e:
        import traceback; traceback.print_exc(); g.shot(os.path.join(TOOLS, "test-results", "quick_fail_%s.png" % os.path.basename(rel)[:-4]))
    finally:
        g.close()
