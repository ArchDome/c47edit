"""Automated headless test: after a load the item menu (PageDown) lists 47's items and takes a weapon.

Report (RE session's C1_4 walkthrough, 2026-12-03): after F9 the item menu seemed to hold only "Holster" (InvNothing).
It was the tests' reading: test_quick_items.bar_row read the bar at InventoryList +0xd4, which after a mission
restart (any load) is 0 / NaN in about 2 of 3 runs, while the game's bar object (Inventory_Select) moves and a click
takes the highlighted item. bar_row now reads Inventory_Select.
Route: menu -> C1_4 (row 4) -> laptop -> power, Easy, god mode. The item menu is read fresh, then LOADS times F5 /
walk off / F9. Before the first save 47 is given the piano wire, so the saved menu differs from the fresh one. Checks per load: the load finished, the menu lists the items as saved (not the fresh loadout), and stepping to GunHardBaller + a click puts the Hardballer in his
hand (then he holsters it again with InvNothing).
"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
import test_quick_items as Q

RUN_ALONE = True
# mutate.py: saves off -> red at "load N done"; SV_SKIP 128 = the load gives 47's items back no more (checkpoint.rs
# ck_items, c47menu_sv_skip): he has the fresh loadout -> red at "the menu lists the items as saved" (Q5: the menu used to
# be compared with the FRESH list, so that sabotage stayed green)
MUTATE = [("feature_off", "saves"), ("const", "SV_SKIP", 128)]
SV_SKIP = 0
GIVE = "CloseCombatPianoWire"   # given before the first save (its item-menu row has the same name)
ASI = tc.ASI
LOADS = 3

def menu_items(g):
    """The item menu's rows (PageDown, read the bar on each row, click to close)."""
    seen = []
    for _ in range(12):
        g.press("pagedown"); g.step(3)
        try: b = Q.bar_row(g)[1]
        except Exception as e: b = "ERR %s" % e
        if b not in seen: seen.append(b)
    Q.click(g); g.advance(0.5)
    return seen

def take(g, row):
    """Open the menu, step the bar to `row`, click; returns the model in 47's hand."""
    g.press("pagedown"); g.step(3)
    for _ in range(8):
        if Q.bar_row(g)[1] == row: break
        g.press("pagedown"); g.step(3)
    Q.click(g); g.advance(1.0)
    return Q.in_hand(g, g.hero())

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    checks = {}
    try:
        al.to_level(g, al.ROW["C1_4"], True)
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        tc.run(g, 3.0)
        fresh = menu_items(g)
        print("  fresh item menu %s" % fresh)
        checks["the fresh menu lists weapons"] = len(fresh) >= 3
        # the saved loadout must differ from the fresh one, or a load that gives no items back (the level restart's fresh
        # loadout, SV_SKIP 128) looks right (audit batch 10, lesson 37). C1_4 starts with the Hardballer + ammo only
        # (taking the ammo away leaves the menu as it was: 12-22 run), so 47 gets the piano wire (as test_saves_many_items)
        try: tc.give(g, GIVE); tc.run(g, 1.0)
        except Exception as e: print("  give %s: %s" % (GIVE, e))
        print("  inventory after the give: %s" % [m for _, m, _ in tc.inventory(g)])
        if SV_SKIP: call("c47menu_sv_skip", SV_SKIP)
        saved = menu_items(g)
        print("  item menu before the first save %s" % saved)
        checks["the saved menu differs from the fresh one (%s given)" % GIVE] = GIVE in saved and GIVE not in fresh
        for n in range(1, LOADS + 1):
            g.press("f5"); tc.run(g, 1.5)
            save_pos = np.array(g.hero_pos())
            for k in ("forward", "back"):
                g.hold(k, 2.0); tc.run(g, 0.5)
                if np.linalg.norm(np.array(g.hero_pos()) - save_pos) > 100: break
            loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
            g.take_log(); g.press("f9"); tc.run(g, 0.3)
            done = al.wait_load(g, call, loads0, "C1_4", True, [0])
            checks["load %d done" % n] = done and g.alive()
            if not checks["load %d done" % n]: break
            tc.run(g, 2.0); g._hero = 0
            after = menu_items(g)
            print("  load %d: item menu %s" % (n, after))
            checks["load %d: the menu lists the items as saved" % n] = sorted(after) == sorted(saved)
            checks["load %d: a click takes the Hardballer" % n] = take(g, "GunHardBaller") == "Hardballer"
            take(g, "InvNothing")
    except Exception as e:
        print("  error: %s" % e)
    finally:
        g.close()
    ok = bool(checks) and all(checks.values()) and len(checks) == 2 + 3 * LOADS
    for k, v in checks.items(): print("  %-45s %s" % (k, "ok" if v else "FAIL"))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
