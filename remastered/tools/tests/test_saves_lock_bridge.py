"""Automated headless test: two races in the load's input lock (c47menu load_lock.rs; QUEUE Q20 + Q38, Antigravity's
2026-12-22 concurrency review J7).

Needs the owner's Hitman: Contracts install for the crouch clips (as test_crouch: a private C1_2 with them ported in by
tools/anm_crouch_port.py) - without it the test SKIPs (exit 0, says so). Lockstep, C1_2, c47menu + c47turn with the
test install's shipped inis.
  1. Q20, the bridge: saves.rs sets lk_bridge (tick | 1) when it hands the load to the game thread. load_running read
     it unsigned, so in the same even tick (GetTickCount steps ~16 ms) now - br = -1 = "not bridged" and the lock
     dropped for a moment. c47menu_lk_bridge(4): for 2 s the worker sets the real bridge again at the end of each
     pass (as saves.rs's sv_tick, which runs after lk_tick) and counts its unlocks (5 reads them). 3 rounds: locked,
     0 unlocks. MUTATE [Saves] LockBridgeFix=0.
  2. Q38, the unlock's crouch release: Ctrl held, locked (the bridge), Ctrl's repeats and key-up swallowed - the crouch
     is still on under the lock. c47menu_lk_race(400): crouch_release waits 400 ms between its "Ctrl not held" read and
     the release. Unlock, and while it waits the player presses Ctrl again (and holds it). He must be crouched after
     1 s. On the worker (the old path) the release's key-up came after his press and cancelled it.
     MUTATE [Saves] UnlockOnGameThread=0.
  3. Q58, keys still in the window's queue at the unlock: F5 pressed under the lock while the game thread is not
     pumping (between two frames), then the lock goes off, then the game runs on. The F5 belongs to the load: it must
     be swallowed (before: it reached the saves; so did an F9 = a second load, and an Esc = the pause menu over the
     loaded mission). An F5 pressed after the unlock reaches the saves as always (shows the check can see one).
     Read from c47menu_sv_f5 (0 = no F5 / F9 came yet). Professional: such an F5 writes no save.
     MUTATE [Saves] UnlockSwallowQueue=0.
exit 0 = pass."""
import os, shutil, struct, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_crouch as tcr

headless.Game.KEYS["f5"] = (0x74, 0x3F)
RUN_ALONE = False
MUTATE = [("ini", "c47menu", "Saves", "LockBridgeFix", "0"), ("ini", "c47menu", "Saves", "UnlockOnGameThread", "0"),
          ("ini", "c47menu", "Saves", "UnlockSwallowQueue", "0")]
ROUNDS = 3
RACE_MS = 400

def main():
    if not os.path.exists(tcr.CONTRACTS):
        print("SKIP: no Hitman: Contracts install to port the crouch clips from (%s)" % tcr.CONTRACTS); sys.exit(0)
    path, rel = headless.cached_level("C1_HongKong", tcr.build, key=("crouch", 1),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip"), os.path.join(TOOLS, "anm_crouch_port.py")])
    from test_fp_jitter import plugin_set
    plugins, tmp = plugin_set(None)
    menu = [p for p in plugins if p.lower().endswith("c47menu.asi")][0]
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=plugins)
    checks = {}
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        call = lambda n, *a: g.plugin_call(menu, n, a)
        locked = lambda: call("c47menu_lk_state") & 1
        crouch_on = lambda: (call("c47menu_crouch") >> 24) & 1
        def wait(want, frames=200):
            for _ in range(frames):
                if locked() == want: return True
                g.step(1); time.sleep(0.01)
            return locked() == want
        # ---- part 1: the bridge holds the lock
        drops = []; locks = []
        for _ in range(ROUNDS):
            call("c47menu_lk_bridge", 4)               # the worker keeps the bridge set for 2 s (the game must run: step)
            t0 = time.time(); seen = False; d = None
            while time.time() - t0 < 6:
                g.step(1); time.sleep(0.01); seen = seen or locked() == 1
                d = call("c47menu_lk_bridge", 5)
                if d != (1 << 32) - 1: break
            drops.append(d); locks.append(seen)
            wait(0); g.step(3)
        print("  part 1: unlocks while the bridge was held, per 2 s round: %s (0 = none; %d = still running); locked seen %s" % (drops, (1 << 32) - 1, locks))
        checks["1: the bridge holds the lock (no unlock in %d x 2 s)" % ROUNDS] = all(locks) and all(d == 0 for d in drops)
        # ---- part 2: a crouch pressed while the unlock's release waits
        g.key_down("ctrl"); g.step(3); on1 = crouch_on()
        rel0 = call("c47menu_lk_bridge", 9)
        def lstep(n):
            for _ in range(n): call("c47menu_lk_bridge", 1); g.step(1)
        call("c47menu_lk_bridge", 1); got_lock = wait(1)
        for _ in range(3):                             # the held key's auto-repeat: swallowed
            call("c47menu_lk_bridge", 1); headless.u32.PostMessageW(g.hwnd, 0x0100, 0x11, 1 | (0x1D << 16) | (1 << 30)); lstep(2)
        call("c47menu_lk_bridge", 1); g.key_up("ctrl"); lstep(3)
        on_locked = crouch_on(); still = locked()
        call("c47menu_lk_race", RACE_MS)
        call("c47menu_lk_bridge", 0); time.sleep(0.1)  # the worker unlocks (and on the old path starts its release)
        press = threading.Timer(0.15, lambda: g.key_down("ctrl")); press.start()
        t0 = time.time()
        while time.time() - t0 < 1.2: g.step(1); time.sleep(0.01)
        press.join()
        g.step(5); unlocked = not locked(); on2 = crouch_on(); rel1 = call("c47menu_lk_bridge", 9)
        call("c47menu_lk_race", 0)
        g.key_up("ctrl"); g.step(5); on3 = crouch_on()
        print("  part 2: Ctrl held -> crouch %d; locked %s, key-up swallowed (crouch under the lock %d, still locked %d);"
              " unlocked %s, Ctrl pressed again %d ms into the release's wait -> crouch %d (releases %d); let go -> crouch %d"
              % (on1, got_lock, on_locked, still, unlocked, 150 + 100, on2, rel1 - rel0, on3))
        checks["2: set-up: crouch on under the lock with Ctrl let go"] = on1 == 1 and got_lock and on_locked == 1 and still == 1
        checks["2: Ctrl pressed during the unlock's release: still crouched"] = unlocked and on2 == 1
        checks["2: let go: crouch off"] = on3 == 0
        # ---- part 3: an F5 from under the lock, pumped after it
        call("c47menu_sv_set_difficulty", 2); f5 = lambda: call("c47menu_sv_f5")
        g.step(20); f0 = f5()
        call("c47menu_lk_bridge", 1); got3 = wait(1)
        call("c47menu_lk_bridge", 1); sw0 = call("c47menu_lk_state") >> 8
        g.key_down("f5"); g.key_up("f5")               # posted only: no frame runs
        still3 = locked(); call("c47menu_lk_bridge", 0)
        t0 = time.time()
        while time.time() - t0 < 2 and locked(): time.sleep(0.01)
        off3 = not locked(); sw1 = call("c47menu_lk_state") >> 8
        g.step(30); f1 = f5(); sw2 = call("c47menu_lk_state") >> 8
        g.press("f5"); g.step(10); f2 = f5()
        print("  part 3: locked %s, F5 posted (still locked %d), unlocked %s before a frame ran (swallowed so far %d); then"
              " sv_f5 %d (before %d), swallowed %d; F5 after the unlock -> sv_f5 %d" % (got3, still3, off3, sw1 - sw0, f1, f0, sw2 - sw0, f2))
        checks["3: set-up: F5 queued under the lock, pumped after it"] = got3 and still3 == 1 and off3 and sw1 == sw0 and f0 == 0
        checks["3: the queued F5 is swallowed"] = f1 == 0 and sw2 - sw0 >= 1
        checks["3: an F5 after the unlock reaches the saves"] = f2 != 0
    finally:
        g.close()
        if tmp: shutil.rmtree(tmp, ignore_errors=True)
    for k, v in checks.items(): print("  %s %s" % ("ok  " if v else "FAIL", k))
    ok = len(checks) == 7 and all(checks.values())
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
