"""Automated headless test: F9 while 47 is dying (playtest 022 checks, test_throw_repeat run 2, C1_2: 47 died right as F9
went in; the game took its death route - pop, then the level's _Laptop, no _Pre - and the load sat on the death laptop
for 130 s with no 47).

C1_2, F5, walk away, F9 down and 47 dies (as restart.rs kills him: health 0, vfunc 0x920) in the same frame as QuitLevel's keys, or one later (by then the old 47 is gone: no kill) - the gap
between QuitLevel's keys and the game acting on them (a fresh game per case; F9 on a 47 already dead is refused).
Expected each time: within 60 s a living 47 within 100 cm of the saved spot, no laptop / menu up.
Prints checkpoint.rs's death-route count (c47menu_ck_ql_death) and restart.rs's QuitLevel stats.
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc

RUN_ALONE = True      # F5 writes the quicksave into the shared test install's C47Saves (was not RUN_ALONE and left it there)
# mutate.py: [Menu] CheckpointLoadKey=0 = no quicksave keys at all (lib.rs:645 needs both keys) -> F9 starts no QuitLevel,
# the test kills 47 and nothing brings him back -> red. Setup-level only: the death-route fix (checkpoint.rs CK_QL_DEATH)
# has no switch; saves off would leave checkpoint.rs's own F5 / F9 on the same restart route (green: lesson 6)
MUTATE = [("ini", "c47menu", "Menu", "CheckpointLoadKey", "0")]
SAVES = os.path.join(headless.GAME, "C47Saves")
ASI = tc.ASI
CASES = [1, 2]                                      # QuitLevel started, then 47 dies (n - 1) frames later (a fresh game each)

def run_case(steps, checks):
    shutil.rmtree(SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=[ASI])
    timeouts = [0]
    def call(n, *a):
        # a remote call can time out under lockstep while the load holds the loader lock (022 build: case 2's plain
        # load); retry after a frame, as test_throw_repeat does - the game counts as frozen only if frames stop too
        for _ in range(5):
            try: return g.plugin_call(ASI, n, a)
            except TimeoutError:
                timeouts[0] += 1; g.step(3)                # (step() raises if no frame comes: a frozen game)
        return g.plugin_call(ASI, n, a)
    def die(h):                                    # restart.rs rs_kill: health 0, then 47's vfunc 0x920(1)
        g.p.write(h + 0x3024, struct.pack("<i", 0))
        g.remote.call(struct.unpack("<I", g.p.read(struct.unpack("<I", g.p.read(h, 4))[0] + 0x920, 4))[0], (1,), this=h)
    name = "47 dies %d frame(s) after QuitLevel" % (steps - 1)
    try:
        tc.to_mission(g); tc.wait_ready(g, False); tc.wait_limo(g)
        call("c47menu_sv_set_difficulty", 1)
        g._hero = 0; h = g.hero()
        tc.move(g, h, np.array(g.hero_pos()) + np.array([300.0, 10.0, 150.0])); g.advance(1.0)
        save_pos = np.array(g.hero_pos())
        g.press("f5"); tc.run(g, 1.5)
        tc.move(g, h, save_pos + np.array([-400.0, 10.0, 0.0])); tc.run(g, 1.0)
        q0 = call("c47menu_ql_stats") & 0xff
        g.key_down("f9")
        for k in range(200):                        # until QuitLevel has sent its keys (the game blocked between frames)
            g.step(1); time.sleep(0.01)
            if call("c47menu_ql_stats") & 0xff != q0: break
        g.key_up("f9")
        if steps > 1: g.step(steps - 1)
        g._hero = 0
        try: same = g.hero() == h
        except RuntimeError: same = False
        print("  QuitLevel started after %d frames; 47 %s when the kill comes" % (k + 1, "still there" if same else "already gone (no kill)"))
        if same: die(h)
        t0 = time.time(); ok_at = None; d = None; scenes = []; g.take_log()
        while time.time() - t0 < 90:
            tc.run(g, 0.5)
            scenes += ["%.1f %s" % (time.time() - t0, l.strip()[-40:]) for l in g.take_log() if "cene" in l]
            if call("c47menu_sv_state") >> 28 != 0: continue
            try:
                g._hero = 0; hp = g.hero_pos()
            except RuntimeError: continue
            d = float(np.linalg.norm(np.array(hp) - save_pos))
            if d < 100: ok_at = time.time() - t0; break
        print("%-30s: %s; 47 %s cm from the saved spot; death route taken %d, QuitLevel stats %#x, ck_why %#x, rs %#x" % (
              name, "back in %.1f s" % ok_at if ok_at else "NOT BACK in 90 s", None if d is None else round(d),
              call("c47menu_ck_ql_death"), call("c47menu_ql_stats"), call("c47menu_ck_why"), call("c47menu_rs")))
        print("  remote-call timeouts %d (game frames still ran)" % timeouts[0])
        print("  scenes:", scenes[-8:], "checkpoint %#x, buttons up: %s" % (call("c47menu_checkpoint"), call("c47menu_ck_repower")))
        checks["%s: 47 back at the saved spot" % name] = ok_at is not None
    finally:
        g.close()
        shutil.rmtree(SAVES, ignore_errors=True)

def main():
    checks = {}
    only = [int(a.split("=", 1)[1]) for a in sys.argv if a.startswith("--case=")]   # diagnosis: one case
    for n in (only or CASES): run_case(n, checks)
    for k, v in checks.items(): print("  %-50s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
