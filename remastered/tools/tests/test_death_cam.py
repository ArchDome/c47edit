"""Automated headless test: the shorter death camera (c47menu death.rs dh_frame, ini [Menu] DeathCamSecs; load-speed
lane 2026-12-08: a respawn took ~37 s, ~19 s of it the engine's camera on the body before the respawn prompt).

Real route into C1_2 (as test_death_wait.py), 47 ended the way a fatal hit ends him, then:
  A) DeathCamSecs=4 (the default): the failed end is held (prompt up) within 4-6 s of game time, the engine's
     "Terminatelevel" has not run yet (the hold waits), and Enter then pushes C1_2's laptop within 8 s.
  B) the same with Enter pressed 2 s after the death: held within 3 s. (Until 2026-12-24 Enter at 1 s, held within 2 s: a
     press in the first 1.5 s no longer counts - playtest 042, test_death_grace.py.)
Both runs use GameOverScreen=0: since Q50 a death with no save is not held on the body but goes on to the laptop.
`--stock`: DeathCamSecs=0 (the game's own camera) - expected FAIL (the hold comes at ~19 s).
Prints the seconds of game time from the death to the hold.
"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_death_wait import kill, ASI

RUN_ALONE = True      # real menu route
MUTATE = [("ini", "c47menu", "Menu", "DeathCamSecs", "0")]

def run(secs, enter_at=None):
    d = os.path.join(TOOLS, "test-results", "death_cam_%d" % secs); os.makedirs(d, exist_ok=True)
    asi = os.path.join(d, "c47menu.asi"); shutil.copy2(ASI, asi)
    with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\nWaitAfterDeath=1\nDeathCamSecs=%d\nGameOverScreen=0\n" % secs)
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[asi])
    log = lambda: [l.split(")", 1)[-1].strip() for l in g.take_log()]
    try:
        g.capture_log()
        for s in g.MENU_TO_LEVEL_LIST.split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s); g.advance(0.4)
        for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
        g.advance(4); g.briefing_power(); g.advance(10); log()
        kill(g)
        held_at = None; t = 0.0; terminated = False
        while t < 25.0:
            g.advance(0.25); t += 0.25
            if enter_at is not None and abs(t - enter_at) < 0.01: g.press("enter")
            terminated |= any("Terminatelevel" in l or "_Laptop" in l for l in log())
            if (g.plugin_call(asi, "c47menu_death") >> 8) & 1: held_at = t; break
        cuts = g.plugin_call(asi, "c47menu_death_cuts")
        released = None
        if held_at is not None:
            g.advance(0.5); log(); g.press("enter"); t2 = 0.0
            while t2 < 8.0:
                g.advance(0.5); t2 += 0.5
                if any("_Laptop" in l for l in log()): released = t2; break
        print("DeathCamSecs=%d%s: held %s, cut short %d, ended before the hold %s, Enter -> laptop %s"
              % (secs, " (Enter at %.0f s)" % enter_at if enter_at is not None else "",
                 "at %.2f s" % held_at if held_at is not None else "never (25 s)", cuts, terminated,
                 "after %.1f s" % released if released else "no"))
        return held_at, terminated, released, g.alive()
    finally:
        g.close()

def main():
    if "--stock" in sys.argv:
        held, term, rel, alive = run(0)
        ok = held is not None and held <= 6.0
    else:
        held, term, rel, alive = run(4)
        held2, term2, rel2, alive2 = run(4, enter_at=2.0)
        ok = (held is not None and 3.5 <= held <= 6.0 and not term and rel is not None and alive
              and held2 is not None and 2.0 <= held2 <= 3.0 and not term2 and rel2 is not None and alive2)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
