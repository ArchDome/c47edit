"""Automated headless test: LaptopSpace (feature laptop_space; c47menu laptop.rs, ls_pure.rs) - on the BRIEFING laptop
Space starts the mission and Esc does nothing (owner 12-25: "if esc is too much of a conflict with the laptop briefing
menu why dont we make it so space bar or another key skips the menu?").

Real route into C1_2 (level list -> its briefing laptop), the c47menu plugin of this checkout with LaptopSpace=1 (the
export switches it on whatever the install's ini says). One game:
  1. The briefing laptop: c47menu_laptop_space says briefing; Esc pressed twice: the laptop stays up (no Pop Scene,
     laptop_up still), the eaten Esc counted; the hint is on screen (a shot).
  2. Space held down: the mission starts (Pop Scene, laptop down) through the stub's own power request (no click:
     c47menu_lap power clicks unchanged); while Space stays held after it the game's polls read it up (masked polls
     counted, the mask bit set); let go: the mask drops.
  3. The mission's laptop (I key, 47 alive): not a briefing; Esc closes it as before.
--stock: LaptopSpace off (export op 3): step 1's Esc starts the mission (expected FAIL at "Esc does nothing").
Muted, hidden desktop. Exit 0 = PASS. NOT RUN yet (written 12-25 while build_mod was frozen).
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc

RUN_ALONE = True                       # real menu route
ASI = tc.ASI
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]
OUT = os.path.join(TOOLS, "test-results", "laptop_space")

def main():
    os.makedirs(OUT, exist_ok=True)
    checks = {}
    g = headless.Game(None, timeout=200, lock=True, own_profile=True, plugins=[ASI], cmds=["god 1", "invisible 1"], laptop_space=True)
    call = lambda n, *a: g.plugin_call(ASI, n, a) or 0
    ls = lambda: call("c47menu_laptop_space", 0)
    up = lambda: call("c47menu_laptop_up") & 1
    try:
        g.capture_log(); g.menu_start_level("C1_2"); g.advance(3); g.take_log()
        call("c47menu_laptop_space", 3 if STOCK else 4); g.advance(1.0)
        v = ls(); print("briefing: laptop_space %#x, laptop up %d" % (v, up()))
        diag = lambda: "scene %r, run %#x, lap clicks %#x, capped %d" % (g.p.cstr(call("c47menu_airport_last"), 64),
                                                                       call("c47menu_laptop_space_run"), call("c47menu_lap"),
                                                                       call("c47menu_laptop_space_dbg") & 0xffff)
        print("   ", diag())
        checks["1: the briefing laptop is seen as one"] = (v & 1 == 1) or STOCK
        g.shot(os.path.join(OUT, "1_hint.png"))
        for _ in range(2): g.press("esc"); g.advance(3.0)
        popped = any("Pop Scene" in l for l in g.take_log())
        print("after 2 x Esc: laptop up %d, popped %s, Esc eaten %d" % (up(), popped, ls() >> 24))
        checks["1: Esc does nothing on the briefing"] = up() == 1 and not popped and (ls() >> 24) >= 2
        clicks0 = call("c47menu_lap") >> 16
        g.key_down("sneak"); g.advance(4.0)
        # a real keyboard repeats a held key (WM_KEYDOWN with bit 30); headless posts one down only - post repeats
        import ctypes
        for _ in range(6):
            ctypes.windll.user32.PostMessageW(g.hwnd, 0x0100, 0x20, 1 | (0x39 << 16) | (1 << 30)); g.advance(0.3)
        g.advance(2.0)
        popped = any("Pop Scene" in l for l in g.take_log())
        d = call("c47menu_laptop_space_dbg")
        print("   the last Space seen by the hook: %#x (seen|brief<<1|console<<2|cut<<3|down<<4|rep<<5|running<<6|up<<7)" % call("c47menu_laptop_space_why"))
        print("Space held: popped %s, laptop up %d, starts %d, mask %d, masked polls %d, power clicks +%d"
              % (popped, up(), (ls() >> 16) & 0xff, (ls() >> 1) & 1, d >> 24, (call("c47menu_lap") >> 16) - clicks0))
        checks["2: Space starts the mission"] = popped and up() == 0 and (ls() >> 16) & 0xff >= 1
        checks["2: no click made for it"] = (call("c47menu_lap") >> 16) == clicks0
        # held on: the mask is up, and its repeats are eaten (d >> 16) - or the game's polls read it up (d >> 24; none
        # in headless: the game reads the posted keys from the messages)
        print("   Space repeats eaten %d, polls masked %d" % ((d >> 16) & 0xff, d >> 24))
        checks["2: a held Space reads up in the mission"] = (ls() >> 1) & 1 == 1 and ((d >> 16) & 0xff > 0 or (d >> 24) > 0)
        g.key_up("sneak"); g.advance(1.0)
        checks["2: let go: the mask drops"] = (ls() >> 1) & 1 == 0
        for _ in range(20):                                   # an intro sequence: until 47 is up
            try: g._hero = 0; g.hero(); break
            except Exception: g.advance(1.0)
        # the mission's laptop: I ([Menu] LaptopInventoryKey 73). In REAL time: lockstep frames stop once the laptop scene
        # is pushed (test_inventory_key), so a laptop opened there reads "not up" and never gets the Esc.
        g.lockstep(False); g.take_log(); u = 0; brief = 1
        # Waits in GAME time (the engine clock the plugin reads, c47menu_laptop_space_run), not wall time: on a busy PC
        # (12-25 night) the game ran 1.5 s in 25 s of wall time, every Esc reached the plugin and became a power click,
        # but the laptop drew no frames to take it (clicks capped), and a wall-clock wait called that a fail.
        # A wall-clock cap (90 s a wait) keeps a game that runs no frames at all from hanging the test.
        gt = lambda: (call("c47menu_laptop_space_run") >> 8) / 10.0
        def wait_game(secs, stop=lambda: False, cap=90.0):
            t0, w0 = gt(), time.time()
            while time.time() - w0 < cap:
                if stop(): return True
                if (gt() - t0) % 6553.6 >= secs: return stop()
                time.sleep(0.25)
            print("   (no %.0f s of game time in %.0f s of wall time)" % (secs, cap)); return stop()
        wait_game(5.0)                                        # the mission runs 5 s first
        for _ in range(4):                                    # the level's intro may hold it off: again until it opens
            g.press("i")
            if wait_game(6.0, up): u = 1; brief = ls() & 1; break
        print("mission laptop (I): up %d, briefing bit %d (laptop_space %#x); %s" % (u, brief, ls(), diag()))
        checks["3: the mission laptop (I) is not a briefing"] = u == 1 and brief == 0
        closed, presses = False, 0
        while u and not closed and presses < 6 and g.alive():
            g.press("esc"); presses += 1
            def popped():
                nonlocal closed
                closed = closed or any("Pop Scene" in l for l in g.take_log()); return closed
            wait_game(4.0, popped)
        print("   Esc closed it: %s (%d presses); %s" % (closed, presses, diag()))
        checks["3: Esc closes the mission laptop"] = closed
        checks["game alive"] = g.alive()
    except (OSError, RuntimeError, TimeoutError) as e:
        print("stopped early:", e); checks["ran to the end"] = False
    finally:
        g.close()
    for k, v in checks.items(): print("  %-48s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
