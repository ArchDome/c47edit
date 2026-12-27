"""Automated headless test (owner playtest 018: "died with a knife in hand; after the respawn the knife was gone", and
load_diff_202010.txt: 47 with "extra" items after the load): a save must keep EVERY item 47 carries.

C1_4, real route, god, 26 items given (tc.give; the playtest's 3 AK47s, 2 Hardballers etc. - 27 named with the start
loadout, the kitchen knife last), F5, walk off, F9. After the
load 47's inventory (model names, MSG_GETINVENTORYLIST) is the same multiset as at the save - nothing missing (the
knife: picked-up items are at the END of the list; it is in 47's hand at the save, through quick key 1), nothing doubled. Prints c47menu_ck_items (saved item count).
Cause found 2026-12-07: checkpoint.rs MAX_ITEMS = 24 - the save kept the first 24 named items and dropped the rest
(with giveall: CloseCombatKnifeKitchen, the 25th). RUN_ALONE (as test_saves_giveall_uzi, whose helpers it uses).
"""
import os, sys, collections, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "scratch"))
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
from item_msg_probe import inv
import test_quick_items as Q
RUN_ALONE = True
# mutate.py: SV_SKIP 128 = the load does not give 47's items back (checkpoint.rs ck_items, c47menu_sv_skip) -> red at
# "nothing missing"
MUTATE = [("const", "SV_SKIP", 128)]
SV_SKIP = 0
ASI = tc.ASI
lvl = "C1_4"
GIVE = ["CloseCombatChineseSword", "BombCarIgnition", "Binoculars", "GunBeretta92_Silenced", "CloseCombatPianoWire",
        "CloseCombatKnifeOyabun", "CloseCombatKnifeMeatCleaver", "GunDerringer", "SubUzi", "SuitcaseSniper",
        "RifleR93Tactical", "RiflePersuaderWood", "RifleM16A2", "RifleKalashnikovAK47", "GunSawnOffShotgun",
        "GunDeserteagle", "GunBeretta92", "RifleKalashnikovAK47", "RifleKalashnikovAK47", "GunHardBaller",
        "SubUzi", "GunDerringer", "GunBeretta92", "RifleM16A2", "GunDeserteagle", "CloseCombatKnifeKitchen"]
shutil.rmtree(ts.SAVES, ignore_errors=True)
g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
call = lambda name, *a: g.plugin_call(ASI, name, a)
try:
    al.to_level(g, al.ROW[lvl], True); call("c47menu_sv_set_difficulty", 0)
    for i in range(6):
        if not (call("c47menu_sv_state") >> 1) & 1: break
        g.briefing_power(); tc.run(g, 5.0)
    tc.run(g, 2.0)
    for it in GIVE:                                       # what "giveall" gives (picked-up order: the knife last)
        try: tc.give(g, it); tc.run(g, 0.2)
        except Exception as e: print("give", it, e)
    tc.run(g, 2.0)
    held0 = "-"                                           # the knife in hand, as in the playtest (quick key 1 cycles the knives)
    for _ in range(8):
        g.press("1"); Q.settle(g, 1.5)
        lst, row = Q.bar_row(g); print("   quick key 1 -> bar on", row, "menu open" if g.p.u32(lst + 0x3c) & 0x100000 else "menu closed")
        if row.lower().startswith("closecombatknifekitchen"):   # the row: ClosecombatKnifeKitchenKnife
            Q.click(g); tc.run(g, 1.5); break
    g._hero = 0; held0 = Q.in_hand(g, g.hero()); print("in hand at the save:", held0)
    inv0 = collections.Counter(m for _, m in inv(g)); print("inventory at the save (%d): %s" % (sum(inv0.values()), dict(inv0)))
    g.press("f5"); tc.run(g, 1.5)
    print("after F5: state %#x, err %d, saved items %d" % (call("c47menu_sv_state"), call("c47menu_sv_err"), call("c47menu_ck_items") & 0xff))
    g.hold("back", 2.0); tc.run(g, 0.5)
    for _ in range(3):
        if (call("c47menu_sv_state") >> 1) & 1: g.press("esc"); tc.run(g, 2.0)
    if SV_SKIP: call("c47menu_sv_skip", SV_SKIP)
    loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
    g.press("f9"); tc.run(g, 1.0)
    loaded = al.wait_load(g, call, loads0, lvl, True, [0]); print("load done:", loaded)
    for k in range(90):
        g._hero = 0
        try: g.hero(); break
        except RuntimeError:
            if k % 6 == 5: g.press("esc")
            tc.run(g, 1.0)
    tc.run(g, 6.0); g._hero = 0
    inv1 = collections.Counter(m for _, m in inv(g))
    missing = inv0 - inv1; extra = inv1 - inv0
    print("after the load (%d): missing %s, extra %s" % (sum(inv1.values()), dict(missing), dict(extra)))
    print("in hand after the load:", Q.in_hand(g, g.hero()))
    checks = {"knife in hand at the save": held0 == "KnifeKitchen", "load done": loaded, "nothing missing": not missing, "nothing extra / doubled": not extra}
    for k, v in checks.items(): print("%-28s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
finally:
    g.close()
    shutil.rmtree(ts.SAVES, ignore_errors=True)        # the quicksave in the shared test install's C47Saves (was left behind)
