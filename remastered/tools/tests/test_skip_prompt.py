"""Automated headless test: pressing a key during an in-level cutscene shows "Esc to skip" (playtest 006 owner note; c47menu
skip_hint.rs: a stub on the cut sequence's per-frame update counts running-sequence frames, the key / button hook shows the
prompt for 4 s; what Esc does stays the engine's own). Playtest 007: the prompt sits at the bottom left (new white pixels
there, none at the top centre where it used to be).

Test copy of C1_4 as in test_skip_smith_cutscene (the CIA agent's sequence starts 5 s in, ~19 s long). 1 s into it: the plugin
counts sequence frames, no prompt was drawn yet; a key press -> the prompt is drawn (the plugin's frame counter grows) and 6 s
later it is gone again (the counter stands still). `--stock` = the plugin from before this change cannot be loaded here: run
with C47_OLD_ASI=<old c47menu.asi> (expected FAIL: no export).   exit 0 = pass
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless
import test_skip_smith_cutscene as T

RUN_ALONE = True
MENU = os.environ.get("C47_OLD_ASI") or T.PLUGINS[-1]
PLUGINS = T.PLUGINS[:-1] + [MENU]
MUTATE = [("ini", "c47menu", "Menu", "Messages", "0")]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)   # no overlay: the prompt is never drawn

def counts(g):
    v = g.plugin_call(MENU, "c47menu_cutscene")
    return v & 0xffff, v >> 16

def main():
    path, rel = headless.cached_level("C1_HongKong", lambda p: T.build(p, False), key=("skip_smith_cutscene", False, T.NEW_WAIT, T.NEW_END),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), os.path.join(TOOLS, "rr_skip_cutscene.py")])
    ok = False
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=PLUGINS)
        try:
            g.capture_log(); g.advance(0.5)
            t0 = None
            while g.time() < 40.0 and t0 is None:
                g.advance(0.1)
                if any("RRCS start" in l for l in g.take_log()): t0 = g.time()
            g.advance(1.0)
            f0, p0 = counts(g)
            import numpy as np
            before = np.asarray(g.shot().convert("L"), dtype=int)
            g.press("forward"); g.advance(0.3)
            after = np.asarray(g.shot(os.path.join(TOOLS, "test-results", "skip_prompt.png")).convert("L"), dtype=int)
            h, w = after.shape
            def white(a, x0, x1, y0, y1): return int((a[int(h * y0):int(h * y1), int(w * x0):int(w * x1)] > 235).sum())
            bl = white(after, 0.0, 0.3, 0.90, 1.0) - white(before, 0.0, 0.3, 0.90, 1.0)     # bottom left
            tc = white(after, 0.3, 0.7, 0.0, 0.5) - white(before, 0.3, 0.7, 0.0, 0.5)       # where the old prompt was (top centre)
            print("new white pixels: bottom-left %d, top-centre %d" % (bl, tc))
            g.advance(0.7)
            f1, p1 = counts(g)
            end = time.time() + 5.0                      # the prompt lasts 4 s of wall-clock time (the plugin's timer)
            while time.time() < end: g.step(1); time.sleep(0.02)
            _, p2 = counts(g); g.advance(1.0); _, p3 = counts(g)
            print("sequence started %s; running-sequence frames %d; prompt frames: before the key %d, 1 s after %d, "
                  "7 s after %d -> %d" % (t0 is not None, f0, p0, p1, p2, p3))
            ok = t0 is not None and f0 > 0 and p0 == 0 and p1 > 0 and p3 == p2 and bl > 60 and tc < 60
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
