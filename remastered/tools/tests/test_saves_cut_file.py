"""Automated headless test: a save file that was cut off (a write that stopped half way: disk full, the game ended
mid-save) is not a save - F9 loads the newest GOOD one (tasks/notes/saves-hunt-1224.md).

Before: the lists (F6, F9's newest, the respawn's, the browser) read only the file's head. A cut-off file has a good head,
so it was the "newest save": every F9 answered "That save could not be loaded" (sv_err 4) and a respawn took the plain
mission-failed end, with good older saves right behind it. And a save was written straight under its slot's name.

C1_2, Normal. F5 at spot A, walk away, F5 at spot B (a new slot each, Q51), walk away again. The newest file is cut to
4096 bytes (its head stays whole). F9. Expected: within 90 s a living 47 within 100 cm of A, the cut file counted as
left out (c47menu_sv_short), no "could not be loaded" (sv_msg 9), no .tmp file left by the two saves.
MUTATE: [Saves] SkipCutFiles=0 = as before -> red (F9 picks the cut file).
Muted, hidden desktop, no real mouse. RUN_ALONE (saves folder). Exit 0 = PASS.
"""
import glob, os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Saves", "SkipCutFiles", "0")]
LOG_OK = ["That save could not be loaded"]           # quoted in a check line below
SAVES = os.path.join(headless.GAME, "C47Saves")
ASI = tc.ASI
MSG_FAILED = 9


def sav_files():
    return sorted(glob.glob(os.path.join(SAVES, "**", "m*_*.sav"), recursive=True), key=os.path.getmtime)


def main():
    checks = {}
    shutil.rmtree(SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=[ASI])
    def call(n, *a):
        for _ in range(5):                          # a remote call can time out while a load holds the loader lock
            try: return g.plugin_call(ASI, n, a)
            except TimeoutError: g.step(3)
        return g.plugin_call(ASI, n, a)
    try:
        tc.to_mission(g); tc.wait_ready(g, False); tc.wait_limo(g)
        call("c47menu_sv_set_difficulty", 1)
        g._hero = 0; h = g.hero()
        tc.move(g, h, np.array(g.hero_pos()) + np.array([300.0, 10.0, 150.0])); g.advance(1.0)
        pos_a = np.array(g.hero_pos())
        g.press("f5"); tc.run(g, 2.0)
        tc.move(g, h, pos_a + np.array([-400.0, 10.0, 0.0])); tc.run(g, 1.5)
        pos_b = np.array(g.hero_pos())
        g.press("f5"); tc.run(g, 2.0)
        tc.move(g, h, pos_b + np.array([0.0, 10.0, 300.0])); tc.run(g, 1.0)
        files = sav_files()
        tmps = glob.glob(os.path.join(SAVES, "**", "*.tmp"), recursive=True)
        sizes = [os.path.getsize(f) for f in files]
        print("  saves made %d; files %s; .tmp left %d; A %s, B %s (%.0f cm apart)" % (call("c47menu_sv_dbg") & 0xff,
              [(os.path.basename(f), n) for f, n in zip(files, sizes)], len(tmps), pos_a.round(0), pos_b.round(0),
              float(np.linalg.norm(pos_a - pos_b))))
        checks["two saves written whole, no .tmp left"] = len(files) == 2 and min(sizes, default=0) > 100_000 and not tmps
        if len(files) == 2:
            with open(files[-1], "r+b") as f: f.truncate(4096)
            print("  cut to 4096 bytes: %s" % os.path.basename(files[-1]))
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; short0 = call("c47menu_sv_short")
        g.take_log(); g.press("f9")
        t0 = time.time(); ok_at = None; d = None; msgs = set()
        while time.time() - t0 < 90:
            tc.run(g, 0.5)
            msgs.add(call("c47menu_sv_msg") & 0xff)
            if call("c47menu_sv_state") >> 28 != 0 or call("c47menu_checkpoint") >> 28 != 0: continue
            if ((call("c47menu_sv_dbg") >> 8) & 0xff) == loads0:
                if MSG_FAILED in msgs and time.time() - t0 > 15: break      # refused: nothing more will come
                continue
            try:
                g._hero = 0; hp = g.hero_pos()
            except RuntimeError: continue
            d = float(np.linalg.norm(np.array(hp) - pos_a))
            if d < 100: ok_at = time.time() - t0; break
        err = call("c47menu_sv_err"); short = call("c47menu_sv_short") - short0
        try: g._hero = 0; d_b = float(np.linalg.norm(np.array(g.hero_pos()) - pos_b))
        except RuntimeError: d_b = None
        print("  %s; 47 %s cm from A (%s from B); sv_err %#x, messages seen %s, cut files left out %d, loads %d -> %d" % (
              "back at A in %.1f s" % ok_at if ok_at else "NOT at A", None if d is None else round(d),
              None if d_b is None else round(d_b), err, sorted(msgs), short, loads0, (call("c47menu_sv_dbg") >> 8) & 0xff))
        checks["F9 loaded the older, whole save (47 at A)"] = ok_at is not None
        checks["no 'That save could not be loaded' (sv_msg 9), sv_err not 4"] = MSG_FAILED not in msgs and err != 4
        checks["the cut file was left out of the list"] = short >= 1
    finally:
        g.close()
        shutil.rmtree(SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-70s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
