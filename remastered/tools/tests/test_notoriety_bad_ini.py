"""Automated headless test: [Notoriety] Max=-1 (a typo in the ini) does not hang the mission end (tasks/notes/bughunt-ai.md
8, branch ai-fix).

The bug: notoriety.rs nt_mission_done clamps the new value with clamp(0, Max); i32::clamp panics when Max < 0 and the
plugin's panic handler is an endless loop - the thread that ends the mission hangs. Fix: nt_init clamps Max (and
SusPerPoint) at >= 0.

As test_notoriety, with [Notoriety] Max=-1: profile "RR Noto 2" picked, value set to 5, real route into C1_2, a guard
killed, c47menu_rating_end_test (the mission ends well) -> the call returns, notoriety [2] (missions recorded) = 1 and the
value is 0 (clamped to Max 0), the game lives.
`--stock`: the pre-fix plugin (C47_PREFIX_ASI, default J:\\GameDev\\C47-wt\\ai-fix-prefix\\c47menu.asi) - expected FAIL
(the end call never returns).
"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_checkpoint as tc
import test_notoriety as TN
from test_profiles import key_for

RUN_ALONE = True
STOCK = "--stock" in sys.argv
MAX = "-1"
MUTATE = [("const", "STOCK", True)]                    # tests/mutate.py: the pre-fix plugin hangs = FAIL
NAME = "RR Noto 2"
PLUG = os.path.join(TOOLS, "test-results", "notoriety_bad_plugin")
PREFIX_ASI = os.environ.get("C47_PREFIX_ASI", r"J:\GameDev\C47-wt\ai-fix-prefix\c47menu.asi")

def main():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(PREFIX_ASI if STOCK else tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write(TN.INI.replace("Max=100\n", "Max=%s\n" % MAX))
    asi = os.path.join(PLUG, "c47menu.asi")
    root = os.path.join(headless.GAME, "C47Saves"); pdir = os.path.join(root, key_for(NAME))
    pini = os.path.join(root, "profiles.ini"); pini_before = open(pini, "rb").read() if os.path.exists(pini) else None
    if os.path.isdir(pdir): shutil.rmtree(pdir)
    g = headless.Game(None, lock=True, timeout=200, own_profile=True, plugins=[asi])
    def call(name, *a):
        try: return g.plugin_call(asi, name, a)
        except KeyError: return None
    def arr(name, n):
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(name.encode() + b"\x00")))
        return struct.unpack("<%di" % n, g.p.read(base, 4 * n)) if base else None
    checks = {}
    try:
        tc.run(g, 1.0)
        picked = call("c47menu_profile_pick", g.remote.alloc(NAME.encode() + b"\x00"))
        call("c47menu_notoriety_set", 5); tc.run(g, 2.0)
        print("pick %r, notoriety %r" % (picked, arr("c47menu_notoriety", 8)))
        tc.to_mission(g); tc.run(g, 3.0)
        cs = tc.chars(g)
        victim = [c for c in cs if c.startswith("RedDragonMember")][0]
        die = g.p.modules()["hitmandlc.dlc"] + (tc.DIE - 0x0fcc0000)
        g.remote.call(die, (), this=cs[victim]); tc.run(g, 3.0)
        try:
            call("c47menu_rating_end_test"); tc.run(g, 1.5)
            returned = True
        except (TimeoutError, OSError) as e:
            print("the mission end did not return: %s" % e); returned = False
        checks["the mission end returns"] = returned
        if returned:
            n2 = arr("c47menu_notoriety", 8)
            print("after the mission: %r" % (n2,))
            checks["recorded, value clamped to 0"] = bool(n2) and n2[2] == 1 and n2[0] == 0
        checks["game alive"] = g.alive()
    finally:
        try: g.close()
        except Exception: pass
        if os.path.isdir(pdir): shutil.rmtree(pdir)
        if pini_before is None:
            if os.path.exists(pini): os.remove(pini)
        else: open(pini, "wb").write(pini_before)
    for k, v in checks.items(): print("%-44s %s" % (k, "ok" if v else "FAIL"))
    ok = len(checks) == 3 and all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
