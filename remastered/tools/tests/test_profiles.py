"""Automated headless test: player profiles (c47menu profiles.rs; feature `profiles`, default off;
tasks/notes/profiles.md).

Own c47menu.ini: [Profiles] Enabled=1 PickAtStart=0 (the menu route is test_profiles_menu, still to write), the rating
screen on, [ProfileTrophies] C1_2=100000,200000,300000 (any time earns gold).
  1. the module is on (c47menu_profile bit 30).
  2. c47menu_profile_pick("RR Test 1") (as if picked in the stock list): key "RR_Test_1~xxxx", the folder
     <game>\\C47Saves\\<key> exists with profile.ini Name=RR Test 1; C47Saves\\profiles.ini [Last] Key = it.
  3. the real route into C1_2 (test_checkpoint.to_mission), then the mission ends well (c47menu_rating_end_test, as in
     test_rating_screen): c47menu_profile_last -> a record, tier 1 (Gold); times.ini [C1_2] BestMs_<diff> = that time,
     trophies.ini [C1_2] Tier_<diff> = 1; progress.ini [C1_2] SA_<diff> = 1 and the BA_<diff> = 1 written before the
     run is still there (write-once); screenshot test-results/profiles_screen.png (the profile lines under the stats).
  4. cleanup: the test profile folder is removed (only that folder; profiles.ini restored as it was).
Sabotage (tests/mutate.py): [Profiles] Enabled=0. (The old --stock copied main's plugin, which has profiles now: removed, Q6.)
"""
import os, shutil, sys, configparser
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_checkpoint as tc
import rating_targets

RUN_ALONE = True
NAME = "RR Test 1"
MUTATE = [("ini", "c47menu", "Profiles", "Enabled", "0")]   # tests/mutate.py (profiles.rs:429; audit batch 9)
PLUG = os.path.join(TOOLS, "test-results", "profiles_plugin")

def key_for(name):
    """Python mirror of profiles.rs pf_key_for."""
    out, changed, h = [], False, 0x811c9dc5
    for c in name.encode():
        h = ((h ^ c) * 0x01000193) & 0xffffffff
        if len(out) >= 32: changed = True; continue
        ok = chr(c).isascii() and (chr(c).isalnum() or chr(c) in "-_")
        out.append(chr(c) if ok else "_"); changed |= not ok
    if not out: out, changed = list("profile"), True
    s = "".join(out)
    return s + "~%04x" % (h & 0xffff) if changed else s

def main():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nRating=1\nRatingCircle=1\nRatingScreen=1\nWaitAfterDeath=1\n" + rating_targets.ini_text()
                + "[Profiles]\nEnabled=1\nPickAtStart=0\n[ProfileTrophies]\nC1_2=100000,200000,300000\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    root = os.path.join(headless.GAME, "C47Saves"); key = key_for(NAME); pdir = os.path.join(root, key)
    pini = os.path.join(root, "profiles.ini"); pini_before = open(pini, "rb").read() if os.path.exists(pini) else None
    if os.path.isdir(pdir): shutil.rmtree(pdir)
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[asi])
    def call(name, *a):
        try: return g.plugin_call(asi, name, a)
        except KeyError: return None
    checks = {}
    try:
        tc.run(g, 1.0)
        st = call("c47menu_profile", 0)
        checks["module on"] = st is not None and (st >> 30) & 1 == 1
        r = call("c47menu_profile_pick", g.remote.alloc(NAME.encode() + b"\0"))
        cp = configparser.ConfigParser(); cp.read(os.path.join(pdir, "profile.ini"))
        lp = configparser.ConfigParser(); lp.read(pini)
        print("pick %r -> %r; folder %s" % (NAME, r, os.path.isdir(pdir)))
        checks["folder + profile.ini + [Last]"] = (r == 1 and os.path.isdir(pdir) and cp.get("Profile", "Name", fallback="") == NAME
                                                  and lp.get("Last", "Key", fallback="") == key)
        # Silent Assassin progress (2026-12-12): three other missions already SA in this profile; C1_2 ends clean
        os.makedirs(pdir, exist_ok=True)    # no pick (module off: the check above failed) - seed anyway, so the run ends in its verdict
        with open(os.path.join(pdir, "times.ini"), "w") as f:
            f.write("".join("[%s]\nBestRating_1=0\n" % m for m in ("C1_1", "C2_1", "C4_3")) + "[C3_1]\nBestRating_1=2\n")
        # progress.ini (meta progression phase 1): Badass already earned on C1_2 on every difficulty - this clean run
        # (no kills: not Badass) must not take it back
        with open(os.path.join(pdir, "progress.ini"), "w") as f: f.write("[C1_2]\nBA_0=1\nBA_1=1\nBA_2=1\n")
        tc.to_mission(g); tc.run(g, 3.0)
        # the engine's strCurrentProfile (the headless copy's own player) re-picks itself every 30 frames; pick ours again right before the end
        call("c47menu_profile_pick", g.remote.alloc(NAME.encode() + b"\0"))
        lc = call("c47menu_rating_end_test"); tc.run(g, 1.5)
        t, b = call("c47menu_profile_last", 0) or 0, call("c47menu_profile_last", 1) or 0
        print("end %#x; time %d ms, best %d ms, tier %d, record %d" % (lc or 0, t, b & 0x0fffffff, (b >> 28) & 7, b >> 31))
        sa = call("c47menu_profile_last", 2) or 0
        fl = configparser.ConfigParser(); fl.read(os.path.join(pdir, "flags.ini"))
        print("Silent Assassin missions %d, first SA %d; flags.ini %s" % (sa & 0xff, sa >> 8 & 1, dict(fl.items("Flags")) if fl.has_section("Flags") else {}))
        checks["SA progress 4/12 + first-SA tip"] = sa & 0xff == 4 and sa >> 8 & 1 == 1 and fl.get("Flags", "FirstSilentAssassin", fallback="") == "1"
        g.shot(os.path.join(TOOLS, "test-results", "profiles_screen.png"))
        checks["record + gold"] = t > 0 and (b >> 31) == 1 and (b >> 28) & 7 == 1
        ti = configparser.ConfigParser(); ti.read(os.path.join(pdir, "times.ini"))
        tr = configparser.ConfigParser(); tr.read(os.path.join(pdir, "trophies.ini"))
        best = [v for k, v in ti.items("C1_2")] if ti.has_section("C1_2") else []
        tiers = [v for k, v in tr.items("C1_2")] if tr.has_section("C1_2") else []
        print("times.ini C1_2 %s; trophies.ini C1_2 %s" % (dict(ti.items("C1_2")) if best else {}, dict(tr.items("C1_2")) if tiers else {}))
        pr = configparser.ConfigParser(); pr.read(os.path.join(pdir, "progress.ini"))
        dk = next((k[len("bestms_"):] for k, _ in (ti.items("C1_2") if best else []) if k.startswith("bestms_")), "?")
        print("progress.ini C1_2 %s (difficulty %s)" % (dict(pr.items("C1_2")) if pr.has_section("C1_2") else {}, dk))
        checks["progress.ini: SA earned, Badass kept"] = (pr.get("C1_2", "SA_" + dk, fallback="") == "1"
                                                         and pr.get("C1_2", "BA_" + dk, fallback="") == "1")
        checks["times.ini + trophies.ini written"] = any(k.startswith("bestms_") for k, _ in (ti.items("C1_2") if best else [])) and "1" in tiers
        g.press("enter"); tc.run(g, 1.0)
    finally:
        g.close()
        if os.path.isdir(pdir): shutil.rmtree(pdir)
        if pini_before is None:
            if os.path.exists(pini): os.remove(pini)
        else: open(pini, "wb").write(pini_before)
    for k, v in checks.items(): print("%-40s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()) and bool(checks); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
