"""Automated headless test: Silent / Badass Assassin markers in the level list (c47menu markers.rs; meta progression
phase 2; needs `profiles`, default off).

Own c47menu.ini: [Profiles] Enabled=1 PickAtStart=0. A test profile "RR Test M" is picked (c47menu_profile_pick) with
a progress.ini that has SA on C1_1 (Normal) and C2_1 (Professional), BA on C1_1 (Easy) and C5_2 (Normal). Then the
menus to the level list (Start game -> profile -> list):
  1. the list is found (c47menu_markers[1] >= 12 rows) and drawn ([0] frames > 0),
  2. lit rows: SA 2, BA 2 ([2], [3]),
  3. a screenshot test-results/markers_list.png (for the owner's look: two icons left of each name).
Cleanup: the test profile folder is removed; C47Saves\\profiles.ini restored as it was.
"""
import os, shutil, sys, struct, configparser
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_checkpoint as tc
from test_profiles import key_for

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Profiles", "Enabled", "0")]   # markers draw only with a profile (markers.rs PF_ON; batch 7 notes)
NAME = "RR Test M"
PLUG = os.path.join(TOOLS, "test-results", "markers_plugin")
ASI = os.environ.get("C47_SUS_ASI") or tc.ASI

def main():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Profiles]\nEnabled=1\nPickAtStart=0\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    root = os.path.join(headless.GAME, "C47Saves"); pdir = os.path.join(root, key_for(NAME))
    pini = os.path.join(root, "profiles.ini"); pini_before = open(pini, "rb").read() if os.path.exists(pini) else None
    if os.path.isdir(pdir): shutil.rmtree(pdir)
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[asi])
    call = lambda name, *a: g.plugin_call(asi, name, a)
    checks = {}
    try:
        tc.run(g, 1.0)
        call("c47menu_profile_pick", g.remote.alloc(NAME.encode() + b"\0"))
        os.makedirs(pdir, exist_ok=True)   # (the pick made it; with [Profiles] Enabled=0 it did not: judged below, not a crash)
        with open(os.path.join(pdir, "progress.ini"), "w") as f:
            f.write("[C1_1]\nSA_1=1\nBA_0=1\n[C2_1]\nSA_2=1\n[C5_2]\nBA_1=1\n")
        for s in g.MENU_TO_LEVEL_LIST.split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s); g.advance(0.4)
        call("c47menu_profile_pick", g.remote.alloc(NAME.encode() + b"\0"))   # (the headless player re-picks itself)
        call("c47menu_markers_reread"); g.advance(0.5)
        call("c47menu_profile_pick", g.remote.alloc(NAME.encode() + b"\0")); g.advance(0.1)
        g.shot(os.path.join(TOOLS, "test-results", "markers_list.png"))
        k = g.remote.call(g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"],
                          (g.plugin_handles[asi], g.remote.alloc(b"c47menu_markers\0")))
        d = struct.unpack("<8I", g.p.read(k, 32))
        print("markers dbg %r" % (d,))
        checks["level list found + drawn"] = d[1] >= 12 and d[0] > 0
        checks["SA rows lit 2, BA rows lit 2"] = d[2] == 2 and d[3] == 2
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
