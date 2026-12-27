"""Automated test: attract-mode demo recordings are shipped (feature attract_demos, tools/rr_demos.py).

Static: every recording in mod/assets/demos/<level dir>/DemoN.rec is in build/release at the same path (the game reads
<game folder>/<level dir>/DemoN.rec). With no recordings yet this checks nothing else and passes ("none yet").
Live check: NOT WRITTEN YET, so once recordings exist this test FAILS ("live check missing") instead of passing on the
static check alone - shipping demos must not get a green light nobody earned. Plan for it (game, headless, no level):
leave the main menu idle; the menu's DemoModeControl should load the first playlist level and play the recording back
- a level scene must come up within DEMO_WITHIN_S (120 s) with no input, then the counter (options int
lDemomodeCounter) must have moved on. Open before writing it: the menu-idle trigger time and how to detect "demo
playing" (sysinterface+0x38f1 = fixed-timestep playback mode, tools/re/HEADLESS.md) need a first look in game.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import rr_demos

REL = os.path.join(C47, "build", "release")
DEMO_WITHIN_S = 120     # the planned live limit (see the docstring); used by the live check once it exists

def main():
    have = rr_demos.available()
    if not have:
        print("ok   no recordings in mod/assets/demos yet (nothing to ship)"); print("PASS"); return 0
    bad = [p for p in have if not os.path.isfile(os.path.join(REL, p))
           or os.path.getsize(os.path.join(REL, p)) != os.path.getsize(os.path.join(rr_demos.SRC, p))]
    print("%-4s %d recording(s) shipped %s" % ("ok" if not bad else "FAIL", len(have), ", ".join(bad)))
    print("FAIL live check missing: recordings exist, but the demo-plays-within-%d-s check (docstring) is not written yet"
          % DEMO_WITHIN_S)
    print("FAIL"); return 1

if __name__ == "__main__":
    sys.exit(main())
