"""Scratch: hold Ctrl in every mission level of a crouch-applied copy (default PLAYTEST NEW) and check the
sneak-forward slot then holds RR_Crouch_Forward (by name: clip records hold it inline) and is restored on release."""
import os, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
os.environ.setdefault("C47_GAME", os.path.join(C47, "Hitman Codename 47 PLAYTEST NEW"))
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
ASI = os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi")
LEVELS = ["C0_Training/C0_1", "C1_HongKong/C1_1", "C1_HongKong/C1_2", "C1_HongKong/C1_3", "C1_HongKong/C1_4",
          "C2_RotterdamHarbor/C2_1", "C2_RotterdamHarbor/C2_2", "C3_BudapestHotel/C3_1", "C4_ColombianRainForest/C4_1",
          "C4_ColombianRainForest/C4_2", "C4_ColombianRainForest/C4_3", "C5_Sanitarium/C5_1", "C5_Sanitarium/C5_2"]

def check(lv):
    try:
        g = headless.Game(lv + ".zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[ASI])
    except Exception as e:
        return lv, "START FAIL %s" % e
    try:
        g.advance(2); g.press("esc"); g.advance(1); h = g.hero(); before = g.p.u32(h + 0x2711)
        g.key_down("ctrl"); g.step(3); held = g.p.cstr(g.p.u32(h + 0x2711), 30)
        g.key_up("ctrl"); g.step(3); back = g.p.u32(h + 0x2711) == before
        return lv, ("OK" if held == "RR_Crouch_Forward" and back else "FAIL") + "  held %r, restored %s" % (held, back)
    except Exception as e:
        return lv, "ERROR %s" % e
    finally:
        g.close()

with ThreadPoolExecutor(4) as ex:
    res = list(ex.map(check, LEVELS))
for lv, r in res: print("%-28s %s" % (lv, r))
print("%d of %d OK" % (sum(r.startswith("OK") for _, r in res), len(res)))
