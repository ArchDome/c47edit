"""Probe: test_checkpoint's set-up, then F5 - what the saves plugin reports (quicksave not written, 2026-12-02)."""
import os, sys, glob, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, test_checkpoint as tc, numpy as np
g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=[tc.ASI])
call = lambda n, *a: g.plugin_call(tc.ASI, n, a)
try:
    tc.to_mission(g)
    print("state %#x dbg %#x" % (call("c47menu_sv_state"), call("c47menu_sv_dbg")))
    tc.give(g, "SubUzi"); g.advance(0.5)
    g.press("f5"); tc.run(g, 0.5)
    print("after F5 0.5s: state %#x dbg %#x shots %#x" % (call("c47menu_sv_state"), call("c47menu_sv_dbg"), call("c47menu_sv_shots")))
    tc.run(g, 2.0)
    print("after 2.5s: state %#x dbg %#x shots %#x files %s" % (call("c47menu_sv_state"), call("c47menu_sv_dbg"), call("c47menu_sv_shots"),
          glob.glob(os.path.join(headless.GAME, "C47Saves", "*"))))
    g.press("f5"); tc.run(g, 2.0)
    print("2nd F5: state %#x dbg %#x shots %#x" % (call("c47menu_sv_state"), call("c47menu_sv_dbg"), call("c47menu_sv_shots")))
finally:
    g.close()
