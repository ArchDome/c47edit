"""Automated headless test: a load's replay is not logged as play (playtest.rs pt_rebase; tasks/notes/saves-hunt-1224.md).

The session log (Feedback\\session_*.jsonl, [Menu] PlaytestDebug=1) writes a "kill" line when a character that was alive
at the last scan is dead now, and "47 hit" when his health is lower than a frame ago. A load restarts the mission, and
a second or more after the fresh 47 appeared its replay kills the saved dead again and writes the saved health: the log
took those for new kills and a hit.

C1_4, Easy, god. Two lobby guards die the shot way (as test_saves_dead); 47's health is set to 90. The log must hold both
kills (control). F5, walk off, F9. Expected in the log lines written after the F9: no "kill" line, no "47 hit" line;
the plugin counted its baselines (c47menu_pt_rebases).
MUTATE: [Saves] LogRebase=0 = as before -> red (the two kills again).
Muted, hidden desktop, no real mouse. RUN_ALONE (saves folder, Feedback folder). Exit 0 = PASS.
"""
import glob, json, os, shutil, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
import test_saves_ragdoll as rgt

from test_saves_alert import state

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Saves", "LogRebase", "0")]
LEVEL = "C1_4"


def main():
    d = os.path.join(TOOLS, "test-results", "log_rebase"); os.makedirs(d, exist_ok=True)
    asi = os.path.join(d, "c47menu.asi"); shutil.copy2(tc.ASI, asi)
    with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\nPlaytestDebug=1\n")
    feed = os.path.join(headless.GAME, "Feedback"); shutil.rmtree(feed, ignore_errors=True)
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1", "invisible 1"], lock=True, timeout=240, own_profile=True, plugins=[asi])
    call = lambda name, *a: g.plugin_call(asi, name, a)
    checks = {}
    def lines():
        out = []
        for p in glob.glob(os.path.join(feed, "session_*.jsonl")):
            for l in open(p, encoding="latin-1"):
                try: out.append(json.loads(l))
                except ValueError: pass                       # the line being written now
        return out
    kills = lambda ls: [l["d"] for l in ls if l.get("e") == "kill"]
    hits = lambda ls: [l["d"] for l in ls if "47 hit" in str(l.get("d", ""))]
    try:
        al.to_level(g, al.ROW[LEVEL], True)
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        tc.run(g, 3.0)
        cs = tc.chars(g); p47 = np.array(g.char_pos(g.hero()))
        guards = sorted((float(np.linalg.norm(np.array(g.char_pos(t)) - p47)), nm, t) for nm, t in cs.items()
                        if (state(g, t) or "").split(".")[-1] in ("Guard", "Patrol") and not al.dead(g, t))
        who = [nm for dd, nm, t in guards[:2]]
        for nm in who: rgt.ragdoll_kill(g, cs[nm], (0.0, 0.0, 0.0))
        g.p.write(g.hero() + 0x3024, struct.pack("<i", 90))
        tc.run(g, 6.0)
        l0 = lines(); k0 = kills(l0)
        print("killed %s; log lines %d, kill lines %s, hit lines %s" % (who, len(l0), k0, hits(l0)))
        checks["control: the log holds the two kills"] = len(k0) == 2
        g.press("f5"); tc.run(g, 2.0)
        g.hold("back", 1.5); tc.run(g, 0.5)
        n0 = len(lines()); r0 = call("c47menu_pt_rebases")
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9")
        checks["load done"] = bool(al.wait_load(g, call, loads0, LEVEL, True, False))
        tc.run(g, 8.0)
        l1 = lines()[n0:]; k1 = kills(l1); h1 = hits(l1)
        print("after the F9: %d new log lines, kinds %s; kill lines %s; hit lines %s; baselines asked %d; dead restored %d" % (
              len(l1), sorted(set(str(l.get("e")) for l in l1 if "e" in l)), k1, h1, call("c47menu_pt_rebases") - r0,
              (call("c47menu_checkpoint") >> 16) & 0xff))
        checks["the log was running after the load (new lines)"] = len(l1) > 0
        checks["no kill line for the replay's re-kills"] = not k1
        checks["no '47 hit' line for the replay's health write"] = not h1
    finally:
        g.close()
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-60s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
