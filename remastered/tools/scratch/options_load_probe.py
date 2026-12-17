"""Soak A2 2026-12-12 probe (C5_1 F9 NOT DONE, sv_err 9): a load running while the game's Options screen is up (as when
one of the load's briefing Escs landed in the fresh mission). C1_2: F5, Esc (Options), F9 [--late s: F9 first, Esc
s seconds later]. Muted headless, posted keys only."""
import os, sys, struct, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
for p in (TOOLS, os.path.join(TOOLS, "re"), HERE, os.path.join(TOOLS, "tests")): sys.path.insert(0, p)
import headless
import test_checkpoint as tc, test_saves as ts, test_saves_all_levels as al
def arg(n, d): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[tc.ASI], cmds=["giveall"])
    call = lambda n, *a: g.plugin_call(tc.ASI, n, a)
    st = lambda tag: print("  %-12s sv_state %#x sv_err %#x menu_esc %s loads %d" % (tag, call("c47menu_sv_state"), call("c47menu_sv_err"),
                           call("c47menu_sv_menu_esc"), (call("c47menu_sv_dbg") >> 8) & 0xff), flush=True)
    try:
        tc.to_mission(g); tc.wait_limo(g); call("c47menu_sv_set_difficulty", 0)
        g.press("f5"); tc.run(g, 2.0); st("after F5")
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log()
        if "--late" in sys.argv:
            g.press("f9"); tc.run(g, float(arg("--late", "3"))); g.press("esc"); tc.run(g, 0.5); st("F9, Esc")
        else:
            g.press("esc"); tc.run(g, 1.5); st("Esc"); g.press("f9"); tc.run(g, 0.5); st("Esc, F9")
        done = al.wait_load(g, call, loads0, "C1_2", True, [0]) and g.alive()
        st("end"); print("RESULT", "LOADED" if done else "NOT DONE")
    finally:
        g.close()
if __name__ == "__main__": main()
