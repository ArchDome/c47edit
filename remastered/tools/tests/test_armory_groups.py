"""Automated headless test: Armory stage 1 - weapon groups copied into a mission that lacked them
(tools/rr_armory_groups.py; feature `armory`; tasks/notes/re-armory.md).

A private C1_2 with every weapon group some mission has (from the clean install's levels). C1_2 loaded directly,
c47menu loaded. For each weapon below: give it (its Items_Group template, as the level start hands over a purchase),
take it from the item menu (the model in 47's hand), fire the guns (c47menu_shots moves), take it away again.
  pass = every weapon was added to the zip, is given, held, and the guns fire; the game lives.
  `--stock`: the stock C1_2 (expected FAIL: the templates are missing).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_checkpoint as tc
import test_quick_items as Q
from test_saves_ammo import fire
import rr_armory_groups as RA

# mutate.py: PLAY_BUILT False = the groups zip is still built and checked, but the STOCK C1_2 is played - the in-game
# checks (given / held / fires) must catch it (the audit's proposal WEAPONS = {} left nothing to judge and passed)
PLAY_BUILT = True
MUTATE = [("const", "PLAY_BUILT", False)]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True
ASI = tc.ASI
FRESH = os.path.join(os.path.dirname(os.path.dirname(TOOLS)), "C47", "Hitman Codename 47 GOG FRESH")
if not os.path.isdir(FRESH): FRESH = r"J:\GameDev\C47\Hitman Codename 47 GOG FRESH"
SRC = os.path.join(FRESH, "C1_Hongkong", "C1_2.zip")
# group -> (model name in hand, fires a shot): the owner's secret weapons + one per donor mission / kind
WEAPONS = {"CloseCombatStungun": ("Stungun", False), "CloseCombatKnifeKitchen": ("KnifeKitchen", False),
           "CloseCombatChineseSword": ("ChineseSword", False),
           "GunDerringer": ("Derringer", True), "GunLugerP08": ("LugerP08", True), "GunSawnOffShotgun": ("SawnOffShotgun", True),
           "RifleKalashnikovAK47": ("KalashnikovAK47", True), "RifleMinigun": ("Minigun", True),
           "RifleBlowgun": ("Blowgun", True)}

BUTTON = {}                                    # group -> its item-menu row (the button's name, e.g. "Stun Gun")

def menu_open(g):
    try: lst, _ = Q.menu(g); return bool(g.p.u32(lst + 0x3c) & 0x100000)
    except (IndexError, OSError): return False

def open_menu(g):
    """PageDown until the item menu is open (its open flag, not a blind toggle); True if open."""
    for _ in range(3):
        if menu_open(g): return True
        g.press("pagedown")
        for _ in range(10):
            g.step(3)
            if menu_open(g): return True
        g.advance(0.5)
    return menu_open(g)

def take(g, row):
    """Open the item menu, step the bar to `row` (the button name), click; the model in 47's hand. If the row never
    comes up, close the menu on its Cancel row (no click on a wrong item) and return None."""
    if not open_menu(g): print("    item menu does not open"); return None
    seen = []
    for _ in range(40):
        try: cur = Q.bar_row(g)[1]
        except (ValueError, IndexError): cur = None
        if cur == row:
            Q.click(g); g.advance(1.0)
            return Q.in_hand(g, g.hero())
        if cur is not None and cur not in seen: seen.append(cur)
        if not menu_open(g): open_menu(g); continue
        g.press("pagedown"); g.step(3)
    print("    row %r never highlighted; rows: %s" % (row, seen))
    for _ in range(40):
        if not menu_open(g): return None
        try: cur = Q.bar_row(g)[1]
        except (ValueError, IndexError): cur = ""
        if "cancel" in cur.lower(): Q.click(g); g.advance(0.5); return None
        g.press("pagedown"); g.step(3)
    return None

def build(path):
    RA.apply_zip(SRC, path, RA.donor_map(FRESH))

def main():
    stock = "--stock" in sys.argv
    if stock: rel = "C1_HongKong/C1_2.zip"; added = []
    else:
        path, rel = headless.cached_level("C1_HongKong", build, key=("armory_groups", 1),
                                          depends=[SRC, os.path.join(TOOLS, "rr_armory_groups.py"), os.path.join(TOOLS, "c47lvl.py")])
        lv = RA.L.open_level(path); added = RA.weapon_groups(lv).keys(); BUTTON.update({w: b.name for w, b in RA.buttons_of(lv).items()})
        rel = rel.replace(os.sep, "/") if PLAY_BUILT else "C1_HongKong/C1_2.zip"
    res = {"zip has them": all(w in added for w in WEAPONS)}
    g = headless.Game(rel, lock=True, timeout=300, cmds=["god 1", "invisible 1"], plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    try:
        tc.run(g, 4.0); tc.keep_alive(g)
        for w, (model, gun) in WEAPONS.items():
            try: tc.give(g, w)
            except Exception as e: print("%-26s give failed: %s" % (w, e)); res[w] = False; continue
            tc.run(g, 0.5)
            inv = {nm: wr for wr, nm, _ in tc.inventory(g)}
            have = next((nm for nm in inv if nm.lower().startswith(model.lower()[:6])), None)
            held = take(g, BUTTON.get(w, w)) if have else None; tc.run(g, 0.5)
            in_hand = bool(held) and held.lower().startswith(model.lower()[:6])
            if have and not in_hand:                       # one retry: the menu / hand can still be busy (aim, reload)
                tc.run(g, 3.0); held = take(g, BUTTON.get(w, w)); tc.run(g, 0.5)
                in_hand = bool(held) and held.lower().startswith(model.lower()[:6])
            shots = fire(g, call, 2) if (gun and in_hand) else 0
            if shots: tc.run(g, 3.0)                       # 47 lowers the gun / reloads: the item menu waits for that
            ok = bool(have) and in_hand and (shots > 0 or not gun)
            print("%-26s in inventory %-18s in hand %-18s shots %d  %s" % (w, have, held, shots, "ok" if ok else "FAIL"))
            res[w] = ok
            if held: take(g, "InvNothing"); tc.run(g, 0.5)     # holster before the item goes away
            if have: tc.take(g, inv[have]); tc.run(g, 0.5)
        res["alive"] = g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("  %-26s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
