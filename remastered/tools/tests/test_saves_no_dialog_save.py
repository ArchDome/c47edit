"""Automated headless test: no saving during a dialog or a cut sequence (owner decision 2026-12-03,
tasks/notes/saves-design-v2.md section 6; c47menu saves.rs scene_busy).

Real route into C1_4, Easy, god mode. The quicksave file (C47Saves/m<level>_99.sav) is watched.
  1. The Madam is switched to her Dialog state (C1_4_Madame.Dialog): F5 -> no file written, the message is
     "Cannot save now" (MSG 15), the refusal counted. She is switched back to Idle: F5 -> the file is written
     (message "Quicksaved", MSG 12).
  2. The same with Lei Ling's ladder cut sequence state (C1_4_Lei.CutSeq_Ladder), then back to WaitForCustomers.
`--stock`-style negative check: a build without scene_busy saves in both busy moments (expected FAIL).
"""
import glob, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_alert as ta
import test_saves_all_levels as al

RUN_ALONE = True
# mutate.py: saves off -> no refusal message (15) and no quicksave file -> red. scene_busy itself (saves.rs:424) has
# no switch of its own, so this only proves the checks see the saves code at all
MUTATE = [("feature_off", "saves")]
ASI = tc.ASI

def quick_mtime():
    fs = ts.quick_saves()
    return max((os.path.getmtime(f) for f in fs), default=0.0)

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1", "invisible 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    checks = {}
    try:
        al.to_level(g, al.ROW["C1_4"], True)
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        tc.run(g, 2.0)
        cs = tc.chars(g)
        for tag, who, busy, calm in (("dialog", "BrothelMadame", "C1_4_Madame.Dialog", "C1_4_Madame.Idle"),
                                     ("cut sequence", "Concubine", "C1_4_Lei.CutSeq_Ladder", "C1_4_Lei.WaitForCustomers")):
            ta.set_state(g, cs[who], busy); tc.run(g, 1.0)
            print("%s: %s in %s" % (tag, who, ta.state(g, cs[who])))
            m0 = quick_mtime(); b0 = call("c47menu_sv_blocked")
            g.press("f5"); tc.run(g, 1.5)
            msg = call("c47menu_sv_msg") & 0xff
            print("  F5 while busy: file written %s, message %d, refusals %d" % (quick_mtime() > m0, msg, call("c47menu_sv_blocked") - b0))
            checks["%s: F5 saves nothing" % tag] = quick_mtime() == m0
            checks["%s: 'Cannot save now'" % tag] = msg == 15 and call("c47menu_sv_blocked") > b0
            ta.set_state(g, cs[who], calm); tc.run(g, 2.0)
            m1 = quick_mtime()
            g.press("f5"); tc.run(g, 1.5)
            msg = call("c47menu_sv_msg") & 0xff
            print("  F5 after it (%s): file written %s, message %d" % (ta.state(g, cs[who]), quick_mtime() > m1, msg))
            checks["%s over: F5 saves" % tag] = quick_mtime() > m1 and msg == 12
    except Exception as e:
        print("  error: %s" % e)
    finally:
        g.close()
        shutil.rmtree(ts.SAVES, ignore_errors=True)    # the quicksaves in the shared test install's C47Saves (were left behind)
    ok = len(checks) == 6 and all(checks.values())
    for k, v in checks.items(): print("  %-40s %s" % (k, "ok" if v else "FAIL"))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
