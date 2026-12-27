"""Automated headless test: 47's own laptop, opened in the mission, is not a new mission for the rating (c47menu rating.rs rt_draw,
mission_key_pure.rs; tasks/notes/rating-laptop.md).

The laptop's scene starts the game clock again. rt_draw took every step back of that clock for another copy of the mission (a load /
restart), so each look at the laptop started the count anew - and the rating panel, which is left out on the laptop a mission STARTS
with ("no frames of the mission's UI since this copy began"), was never drawn on the one 47 opens himself.
C1_2 by the real route, one game:
  1. the briefing laptop: no panel (c47menu_rating_get(12) stands);
  2. 5 s into the mission, I: the laptop comes up, the panel is drawn on it (12 grows), c47menu_rating_backs unchanged;
  3. Esc: the mission's clock goes on, backs unchanged, the level still known (14);
  4. F11 F11 is still a new mission: the play time (11) starts again.
Picture: tools/test-results/rating_laptop.png.
C47_OLD_ASI=<c47menu.asi from before>: expected FAIL (2 and 3).   exit 0 = pass
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_checkpoint as tc
from test_quick_restart import f10 as f11

RUN_ALONE = True                        # real menu route, the laptop in real time
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "rating_laptop_plugin" + ("_old" if os.environ.get("C47_OLD_ASI") else ""))
ASI = os.path.join(PLUG, "c47menu.asi")

def main():
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(os.environ.get("C47_OLD_ASI") or tc.ASI, ASI)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nRating=1\nRatingCircle=1\nLaptopInventoryKey=73\n")
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI]); checks = {}      # (no console commands, no capture_log: they switch the debug panel on, the same counter)
    def call(n, *a):
        for _ in range(8):
            try: return g.plugin_call(ASI, n, a)
            except TimeoutError:
                time.sleep(0.3)
        return None
    rate = lambda i: call("c47menu_rating_get", i) or 0
    clock = lambda: struct.unpack("<d", g.p.read(g.sysinterface() + 0x37c5, 8))[0]
    lap = lambda: (call("c47menu_laptop_up") or 0) & 1
    def wait(secs, cond=lambda: False):
        """Real time."""
        t0 = time.time()
        while time.time() - t0 < secs:
            if cond(): return True
            time.sleep(0.2)
        return bool(cond())
    try:
        g.menu_start_level("C1_2"); g.advance(3)
        p0 = rate(12); g.advance(2); p1 = rate(12)
        print("briefing: laptop up %d, panel frames %d -> %d" % (lap(), p0, p1))
        checks["1 the briefing laptop: no panel"] = p0 == p1
        t0 = time.time()
        while time.time() - t0 < 60:                              # into the mission, as test_checkpoint does it
            g.press("esc"); g.advance(3.0)
            if not lap():
                try: g._hero = 0; g.hero(); break
                except Exception: pass
        tc.run(g, 5.0)
        b0, tag0, c0, t_play = call("c47menu_rating_backs"), rate(14), clock(), rate(11)
        # real time from here (test_laptop_space). g.lock too: with it g.press grants 5 frames and the game stands still after them
        g.lockstep(False); g.lock = False; up = 0
        for _ in range(4):
            g.press("i"); up = int(wait(6, lap))
            if up: break
        ran = wait(20, lambda: 1.5 < clock() < c0)                                      # its scene runs
        ca, q0 = clock(), rate(12); wait(1.5); q1 = rate(12)
        print("  its scene runs: %s; 1.5 s of real time = %.2f s on its clock" % (ran, clock() - ca)); c1, b1 = clock(), call("c47menu_rating_backs")
        try: g.shot(os.path.join(OUT, "rating_laptop%s.png" % ("_old" if os.environ.get("C47_OLD_ASI") else "")))
        except Exception as e: print("  no picture:", e)
        print("the laptop: up %d, clock %.1f -> %.1f, panel frames %d -> %d, restarts %s -> %s" % (up, c0, c1, q0, q1, b0, b1))
        checks["2 the laptop opened, its clock from 0"] = up == 1 and ran and c1 < c0
        checks["2 the rating panel is on it"] = q1 > q0
        checks["2 not a new mission"] = b1 == b0
        closed = False; presses = 0
        for _ in range(4):                                        # closed = the mission's own clock runs again
            presses += 1; g.press("esc"); closed = wait(10, lambda: clock() > c0 and not lap())
            if closed: break
        g.lock = True; g.lockstep(True); tc.run(g, 1.0)
        if call("c47menu_clock_held"):                            # an Esc too many: the pause menu
            print("  the pause menu is up after %d Esc: closed again" % presses); g.press("esc"); tc.run(g, 1.0)
        tc.run(g, 2.0)
        b2, tag2 = call("c47menu_rating_backs"), rate(14)
        print("closed %s, clock %.1f, restarts %s, level %08x -> %08x, play time %.1f -> %.1f s" % (closed, clock(), b2, tag0, tag2, t_play / 10, rate(11) / 10))
        checks["3 closed, nothing started again"] = closed and b2 == b0 and tag2 == tag0 != 0
        pa = rate(11); tc.run(g, 6.0); before = rate(11)
        checks["3 the play time goes on"] = 45 <= before - pa <= 75 and pa >= t_play
        print("  %d Esc; play time over 6 s more: %.1f -> %.1f s" % (presses, pa / 10, before / 10)); f11(g); tc.run(g, 1.0); f11(g); t0 = time.time(); esc = 0; fresh = False
        while time.time() - t0 < 100 and not fresh:
            tc.run(g, 0.5)
            try: g._hero = 0; g.hero(); fresh = 1.0 < clock() < c0 and not call("c47menu_clock_held") and time.time() - t0 > 6 and not lap()
            except Exception: fresh = False
            if not fresh and time.time() - t0 > 12 and time.time() - esc > 5: g.press("esc"); esc = time.time()
        tc.run(g, 1.0); after = rate(11)
        print("F11 F11: fresh %s, play time %.1f -> %.1f s" % (fresh, before / 10, after / 10))
        checks["4 a restart still starts the count again"] = fresh and after < before - 30
    except (OSError, RuntimeError, TimeoutError) as e:
        print("stopped early:", repr(e)); checks["ran to the end"] = False
    finally:
        g.close()
    for k, v in checks.items(): print("  %-48s %s" % (k, "ok" if v else "FAIL"))
    ok = len(checks) >= 6 and all(checks.values())
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
