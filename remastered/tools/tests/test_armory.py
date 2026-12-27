"""Automated headless test: the Armory first cut (c47menu armory.rs; feature `armory`, default off; needs profiles +
rating; tasks/notes/re-armory.md). NORMAL test profiles only (and the cheat profile's name in D, to prove it is left
alone). Own c47menu.ini: [Menu] Rating=1 RatingScreen=1, [Profiles] Enabled=1 PickAtStart=0, [Armory] Enabled=1 + the
mission weapon lists of the TEST install (armory_lists.py). Hitman.sav and the test profiles' folders are restored.

  A. profile "RR Armory 1": C1_2 loaded with giveall, the mission ends well (c47menu_rating_end_test)
     -> armory.ini [Unlocked] GunBeretta92=1 and the rating screen says "Unlocked: ..." (C1_3's laptop + mission have it, its shop doesn't list it).
  B. "RR Armory 1" again: the C1_3 briefing's Equipment page lists "Checkbutton_Beretta 92"; c47menu_armory added >= 1.
  C. "RR Armory 2" (nothing unlocked): the same page has NO Beretta 92 row; added 0.
  D. "Kim Bo Kastekniv" (the devs' cheat profile): C1_2 + giveall, ends well -> no armory.ini in its folder.
`--only A` (etc.) runs one part. Screens: test-results/armory_*.png
"""
import os, shutil, struct, sys, configparser, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_checkpoint as tc
import rating_targets, armory_lists
from test_profiles import key_for
from test_laptop_previews import objects

MUTATE = [("ini", "c47menu", "Armory", "Enabled", "0")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True
PLUG = os.path.join(TOOLS, "test-results", "armory_plugin")
OUT = os.path.join(TOOLS, "test-results")
P1, P2, CHEAT = "RR Armory 1", "RR Armory 2", "Kim Bo Kastekniv"
WANT = "GunBeretta92"
LINES = {}
WANT_ROW = "Beretta 92"                         # the shop row's checkbox is named by the display name

def ini():
    return ("[Menu]\nRating=1\nRatingCircle=1\nRatingScreen=1\nWaitAfterDeath=1\nDifficulty=1\nDifficultyFromProfile=0\n"
            + rating_targets.ini_text() + "[Profiles]\nEnabled=1\nPickAtStart=0\n"
            + armory_lists.ini_text(headless.GAME).replace("\r\n", "\n"))

def game():
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=200, own_profile=True, plugins=[asi])
    return g, asi

def pick(g, asi, name):
    tc.run(g, 1.0)
    return g.plugin_call(asi, "c47menu_profile_pick", (g.remote.alloc(name.encode() + b"\x00"),))

def dbg(g, asi):
    v = g.plugin_call(asi, "c47menu_armory")
    buf = g.remote.alloc(bytes(130)); g.plugin_call(asi, "c47menu_armory_scene", (0, buf)); sc = g.p.cstr(buf, 128)
    g.plugin_call(asi, "c47menu_armory_scene", (1, buf)); tag = g.p.cstr(buf, 8)
    return v, sc, tag

def mission_end(name, shot):
    """C1_2 loaded directly with giveall (the console's giveall only works from the level start), the profile picked
    through the test export, then a good mission end. Returns the armory debug value."""
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, timeout=200, cmds=["god 1", "invisible 1", "giveall"], plugins=[asi])
    try: return _mission_end(g, asi, name, shot)
    finally: g.close()

def _mission_end(g, asi, name, shot):
    print(" pick %s ->" % name, pick(g, asi, name))
    tc.run(g, 3.0)
    g.plugin_call(asi, "c47menu_rating_end_test"); tc.run(g, 1.5)
    g.shot(os.path.join(OUT, "armory_%s.png" % shot))
    v, sc, tag = dbg(g, asi)
    buf = g.remote.alloc(bytes(170)); g.plugin_call(asi, "c47menu_armory_line", (buf,)); line = g.p.cstr(buf, 160)
    print(" armory dbg %#x, rating screen line %r" % (v, line))
    LINES[name] = line
    return v

def shop_rows(g, asi, name, shot):
    print(" pick %s ->" % name, pick(g, asi, name))
    g.menu_start_level("C1_3")
    rows = []
    for page in range(8):                            # until the Equipment page is up (a checkbox shown: flag 0x100000 at +0x3c)
        cb = [(p, nm[12:]) for p, nm in objects(g) if nm.startswith("Checkbutton_")]
        rows = [nm for p, nm in cb]
        if any(g.p.u32(p + 0x3c) & 0x100000 for p, nm in cb): break
        g.press("enter"); g.advance(1.5)
    g.menu_point(320, 330); g.advance(0.5); g.shot(os.path.join(OUT, "armory_%s.png" % shot))
    v, sc, tag = dbg(g, asi)
    print(" rows %s\n armory dbg %#x scene %r tag %r" % (sorted(rows), v, sc, tag))
    return rows, v, tag

def main():
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else "ABCD"
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write(ini())
    root = os.path.join(headless.GAME, "C47Saves")
    dirs = [os.path.join(root, key_for(n)) for n in (P1, P2, CHEAT)]
    keep = {}
    for d in dirs:                                   # a real profile folder of that name is kept aside, restored after
        if os.path.isdir(d): keep[d] = d + ".armorytest"; shutil.move(d, keep[d])
    pini = os.path.join(root, "profiles.ini"); pini_before = open(pini, "rb").read() if os.path.exists(pini) else None
    sav = os.path.join(headless.GAME, "Hitman.sav"); sav_before = open(sav, "rb").read() if os.path.exists(sav) else None
    checks = {}
    try:
        if "A" in only:
            print("A: unlock at the mission end")
            mission_end(P1, "A_end")
            cp = configparser.ConfigParser(); cp.optionxform = str; cp.read(os.path.join(dirs[0], "armory.ini"))
            got = dict(cp.items("Unlocked")) if cp.has_section("Unlocked") else {}
            print(" armory.ini:", sorted(got))
            checks["A: %s unlocked for profile 1" % WANT] = got.get(WANT) == "1"
            checks["A: 'Unlocked: ...' on the rating screen"] = LINES.get(P1, "").startswith("Unlocked: ")
        if "B" in only:
            print("B: profile 1's C1_3 shop")
            g, asi = game()
            try: rows, v, tag = shop_rows(g, asi, P1, "B_shop")
            finally: g.close()
            checks["B: C1_3 shop lists %s" % WANT] = WANT_ROW in rows and (v & 0xff) >= 1 and tag == "C1_3"
        if "C" in only:
            print("C: profile 2 (nothing unlocked)")
            if os.path.isdir(dirs[1]): shutil.rmtree(dirs[1])
            g, asi = game()
            try: rows, v, tag = shop_rows(g, asi, P2, "C_shop")
            finally: g.close()
            checks["C: no %s row, nothing added" % WANT] = bool(rows) and not WANT_ROW in rows and (v & 0xff) == 0
        if "D" in only:
            print("D: the cheat profile")
            v = mission_end(CHEAT, "D_end")
            checks["D: cheat profile - no armory.ini, seen as cheat"] = not os.path.exists(os.path.join(dirs[2], "armory.ini")) and bool(v >> 30 & 1) and LINES.get(CHEAT) == ""
    finally:
        for d in dirs:
            if os.path.isdir(d): shutil.rmtree(d)
            if d in keep: shutil.move(keep[d], d)
        if pini_before is None:
            if os.path.exists(pini): os.remove(pini)
        else: open(pini, "wb").write(pini_before)
        if sav_before is not None: open(sav, "wb").write(sav_before)
    for k, v in checks.items(): print("%-52s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()) and bool(checks); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
