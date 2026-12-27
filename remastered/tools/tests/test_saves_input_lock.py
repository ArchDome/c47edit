"""The player's game input is locked while a load runs (c47menu load_lock.rs; owner, playtest 020: "lock game input
during a load (no pause etc.)", "I'd want to be able to start moving right away once I load back in").
C1_2, own profile, Normal: F5, then F9. While the lock is on, the test (as the player) holds W and presses F9, F5, Esc,
P, Tab, 2, a click, mouse moves, the wheel and Alt+Shift (an Alt combo; see player_input). Expected:
  - the lock comes on within 3 s of F9 and goes off when the load is done (47 back at the saved spot) - no tail;
  - none of the player's input reached the game: no second load (one load counted, the F9 / F5 refusal counter unchanged),
    no menu open after the load, the game's key poll (System.dll GetAsyncKeyState, called by the test) answers "up" for
    the held W while locked and "down" after, the swallowed counter grew;
  - Alt combos (WM_SYSKEYDOWN with Alt) passed;
  - W held through the load: 47 walks >= 50 cm within 1.5 s of the unlock (held keys re-sent);
  - after the load F5 saves again ("Quicksaved").
Muted, off-screen (hidden desktop), posted keys only, no mouse. RUN_ALONE (saves folder). Exit 0 = PASS.
"""
import os, sys, time, shutil, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import numpy as np
import headless
import test_checkpoint as tc
from pe_util import Bin

RUN_ALONE = True
# mutate.py: [Saves] InputLock=0 (saves.rs:158 -> load_lock.rs LK_ON; the test only calls c47menu_lk_set under
# --lock-off) -> red at "locked within 3 s of F9" and the swallow checks
MUTATE = [("ini", "c47menu", "Saves", "InputLock", "0")]
ASI = tc.ASI
MSG_QUICK = 12
headless.Game.KEYS["p"] = (0x50, 0x19)
NOINPUT = "--no-input" in sys.argv
INPUT = ([a.split("=", 1)[1] for a in sys.argv if a.startswith("--input=")] or ["all"])[0]   # diagnosis: keys / mouse / alt only      # diagnosis: the load under the lock without any player input

def main():
    saves = os.path.join(headless.GAME, "C47Saves"); shutil.rmtree(saves, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=[ASI])
    call = lambda n, *a: g.plugin_call(ASI, n, a)
    b = Bin(ASI); lk_addr = g.p.modules()["c47menu.asi"] - b.base + b.exports["c47menu_lk"]
    lk = lambda: struct.unpack("<8I", g.p.read(lk_addr, 32))
    sb = Bin(os.path.join(headless.GAME, "system.dll"))
    slot = g.p.modules()["system.dll"] + [va for va, (d, fn) in sb.imports.items() if fn == "GetAsyncKeyState"][0] - sb.base
    def poll(vk):                                  # the game's own key poll, as it would answer now (bit 15 = down)
        return g.remote.call(struct.unpack("<I", g.p.read(slot, 4))[0], (vk,)) & 0x8000 != 0
    polls = []
    u32 = headless.u32
    checks = {}
    try:
        tc.to_mission(g); tc.wait_ready(g, False); tc.wait_limo(g)
        call("c47menu_sv_set_difficulty", 1)
        g._hero = 0; h = g.hero()
        tc.move(g, h, np.array(g.hero_pos()) + np.array([300.0, 10.0, 150.0])); g.advance(1.0)
        save_pos = np.array(g.hero_pos())
        g.press("f5"); tc.run(g, 1.5)
        checks["F5 before: Quicksaved"] = call("c47menu_sv_msg") & 0xff == MSG_QUICK
        tc.move(g, h, save_pos + np.array([-600.0, 10.0, 0.0])); g.advance(1.0)
        l0 = (call("c47menu_checkpoint") >> 8) & 0xff
        busy0 = call("c47menu_sv_msg") >> 8
        if "--lock-off" in sys.argv: call("c47menu_lk_set", 0)     # diagnosis: the same load without the lock
        k0 = lk(); print("   lock counters before:", k0)
        g.press("f9"); t0 = time.time()
        while time.time() - t0 < 3 and not call("c47menu_lk_state") & 1: tc.run(g, 0.1)
        t_lock = time.time() - t0
        checks["locked within 3 s of F9"] = call("c47menu_lk_state") & 1 == 1
        if "--no-hold" not in sys.argv: g.key_down("forward")    # held through the whole load
        def player_input():
            if INPUT in ("all", "keys"):
                # (only while still locked: the QuitLevel load takes ~5 s, and an F9 right after it is a real new load)
                for k in ("f9", "f5", "esc", "p", "map", "turnright"):
                    if not call("c47menu_lk_state") & 1: return
                    s0 = call("c47menu_sv_state") >> 28; f0 = call("c47menu_sv_f9_n") & 0xff; g.key_down(k); l1 = call("c47menu_lk_state") & 1
                    g.step(5); g.key_up(k); g.step(1); g.advance(0.1)
                    if s0 >= 3 or not l1: print("   %.2f s: %s pressed at the end of the load: sv_loading %d, locked right after the post %d, F9 loads %d -> %d, menu %d" % (
                        time.time() - t0, k, s0, l1, f0, call("c47menu_sv_f9_n") & 0xff, call("c47menu_sv_state") >> 1 & 1))
            if INPUT in ("all", "mouse"):
                g.turn(200, 40); g.click(); g.advance(0.1)
                u32.PostMessageW(g.hwnd, 0x020A, 120 << 16, 0); g.advance(0.1)              # wheel
            if INPUT in ("all", "alt"):
                # Alt+Shift (WM_SYSKEYDOWN / UP of Shift with the Alt bit): Alt combos pass. Not a posted Alt+Tab
                # (Windows never sends that to a game - it switches windows - and a posted one runs the game's own
                # alt-tab pause) and not Alt alone (its key-up puts the window into menu mode until the next real key,
                # which a hidden test window never gets: the game thread waits there, lock or not)
                u32.PostMessageW(g.hwnd, 0x0104, 0x10, 1 | (0x2A << 16) | (1 << 29)); g.advance(0.05)
                u32.PostMessageW(g.hwnd, 0x0105, 0x10, 1 | (0x2A << 16) | (1 << 29) | (3 << 30)); g.advance(0.1)
        rounds = 0; t_unlock = None; t_done = None; p_unlock = None; last = None; last_probe = None; brief0 = None; manual = 0; last_manual = 0
        # lockstep: frames run only while the test steps them, the plugin's load route on wall-clock time (its OK click:
        # down, up 250 ms later) - few remote calls per step, or a click fell between two frames (test artifact)
        t_full = 0; st = None
        while time.time() - t0 < 90:
            locked = call("c47menu_lk_state") & 1
            if time.time() - t_full >= 1.0:
                t_full = time.time()
                st = (locked, call("c47menu_sv_state"), (call("c47menu_checkpoint") >> 8) & 0xff,
                      call("c47menu_checkpoint") >> 28, call("c47menu_rs") & 0xf, call("c47menu_rs_skips"),
                      call("c47menu_ck_why"), call("c47menu_ck_briefs"), call("c47menu_ck_cutskip"))
                if st[1:] != (last or (None,))[1:]: print("   %.1f s: locked %d, sv_state 0x%x, loads %d, ck phase %d, rs %d, rs presses %d, ck why 0x%x, briefs %d, cut skips %d" % ((time.time() - t0,) + st)); last = st
                # the plugin's own briefing press is unreliable in headless runs (test_saves_c1_4 MANUAL, test_checkpoint
                # power_briefing): a player taps Esc when the laptop hangs - it passes the lock while the laptop is up
                if st[3] == 2 and locked:
                    if brief0 is None: brief0 = st[7]
                    if st[7] - brief0 >= 4 and manual < 3 and time.time() - last_manual > 3:
                        if manual == 0:                # what the game shows there (a hang's buttons)
                            buf = g.remote.alloc(bytes(512)); nb = call("c47menu_shown_buttons", buf, 512)
                            print("   buttons shown: %d %s" % (nb, g.p.read(buf, 512).split(bytes(1))[0]))
                        g.press("esc"); manual += 1; last_manual = time.time(); print("   %.1f s: the briefing laptop hangs - Esc (as the player)" % (time.time() - t0))
                if locked:
                    pr = call("c47menu_lk_probe", 0x57)
                    if pr != last_probe: print("   %.1f s: W probe swallowed %d, held %d, can post %d, window %d" % (time.time() - t0, pr & 1, pr >> 1 & 1, pr >> 2 & 1, pr >> 3 & 1)); last_probe = pr
                    if len(polls) < 3 and time.time() - t0 > 1: polls.append(poll(0x57))   # W held: must read "up"
            busy = locked if "--lock-off" not in sys.argv else (st is None or st[1] >> 28 != 0 or st[3] != 0 or st[4] != 0 or time.time() - t0 < 3)
            if busy:
                if not NOINPUT and rounds < 4 and time.time() - t0 > 0.5 + 0.7 * rounds: player_input(); rounds += 1
                tc.run(g, 0.25); continue
            t_unlock = time.time() - t0; g._hero = 0
            try: p_unlock = np.array(g.hero_pos())
            except RuntimeError as e: print("   unlocked with no 47:", e)
            break
        d = call("c47menu_checkpoint")
        if ((d >> 8) & 0xff) > l0: t_done = t_unlock
        k1 = lk(); print("   lock counters while it ended:", k1)
        walked = None
        if p_unlock is not None:
            tc.run(g, 1.5); g._hero = 0
            walked = float(np.linalg.norm(np.array(g.hero_pos()) - p_unlock))
        # the held keys are re-sent on the game thread when it pumps the unlock's marker (load_lock.rs, Q38): count them
        # after the walk's frames, not at the unlock
        k2 = lk()
        after = poll(0x57)                         # W still held, lock off: the real answer again
        g.key_up("forward"); tc.run(g, 1.0)
        at_spot = None if p_unlock is None else float(np.linalg.norm(p_unlock - save_pos))
        print("   locked %.1f s after F9, unlocked %s s after F9 (%d input rounds); 47 %s cm from the saved spot at the unlock,"
              " then walked %s cm in 1.5 s" % (t_lock, None if t_unlock is None else "%.1f" % t_unlock, rounds,
              None if at_spot is None else round(at_spot), None if walked is None else round(walked)))
        try:
            q = call("c47menu_ql_stats") & 0xffffffff
            f9 = call("c47menu_sv_f9_n"); print("   F9 quickloads started: %d (%d while locked)" % (f9 & 0xff, f9 >> 8 & 0xff))
            print("   QuitLevel restart: started %d, old 47 gone %d (after %d ms), fallbacks to the kill %d" % (q & 0xff, q >> 8 & 0xff, q >> 20, q >> 16 & 0xf))
        except Exception as e: print("   QuitLevel stats:", e)
        # W held: its re-send at the unlock makes 47 walk before the test reads him (--no-hold checks the spot to 50 cm)
        checks["unlocked when the load was done"] = t_done is not None and at_spot is not None and at_spot < (50 if "--no-hold" in sys.argv else 300)
        checks["player input during the lock: swallowed"] = rounds >= 2 and k1[0] - k0[0] >= 10
        checks["no second load / F9 never reached saves"] = (call("c47menu_sv_msg") >> 8) == busy0 and k1[4] - k0[4] == 1 \
            and ((call("c47menu_checkpoint") >> 8) & 0xff) == l0 + 1
        print("   the game's W poll while locked: %s, after the unlock (still held): %s" % (polls, after))
        checks["polling answered 'up' while locked"] = k1[6] & 1 == 1 and len(polls) >= 1 and not any(polls) and after   # loads got faster: 1 sample may be all that fits
        checks["Alt combos passed"] = k1[1] > k0[1]
        checks["W held through the load: walks at once"] = walked is not None and walked >= 50 and k2[5] - k0[5] >= 1
        tc.run(g, 2.0)
        st = call("c47menu_sv_state")
        checks["no menu open after the load"] = st & 2 == 0 and call("c47menu_lk_state") & 1 == 0 and lk()[4] == k1[4]
        g.press("f5"); tc.run(g, 1.5)
        checks["F5 after: Quicksaved"] = call("c47menu_sv_msg") & 0xff == MSG_QUICK
    finally:
        g.close(); shutil.rmtree(saves, ignore_errors=True)
    for k, v in checks.items(): print("  %s %s" % ("ok  " if v else "FAIL", k))
    ok = len(checks) == 10 and all(checks.values())
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
