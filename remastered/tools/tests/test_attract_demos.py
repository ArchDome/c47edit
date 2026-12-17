"""Automated test: attract-mode demo recordings are shipped (feature attract_demos, tools/rr_demos.py).

Static: every recording in mod/assets/demos/<level dir>/DemoN.rec is in build/release at the same path (the game reads
<game folder>/<level dir>/DemoN.rec). With no recordings yet this checks nothing else and passes ("none yet").
Live (only when recordings exist; needs the game): start the game to the main menu (headless, no level) and leave it
idle; the menu's DemoModeControl should load the first playlist level and play the recording back - assert a level
scene comes up within 120 s with no input, then that the counter (options int lDemomodeCounter) moved on. Not written
as code yet: the menu-idle trigger time and how to detect "demo playing" (sysinterface+0x38f1 = fixed-timestep playback
mode, tools/re/HEADLESS.md) need a first look in game.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import rr_demos

REL = os.path.join(C47, "build", "release")

def main():
    have = rr_demos.available()
    if not have:
        print("ok   no recordings in mod/assets/demos yet (nothing to ship)"); print("PASS"); return 0
    bad = [p for p in have if not os.path.isfile(os.path.join(REL, p))
           or os.path.getsize(os.path.join(REL, p)) != os.path.getsize(os.path.join(rr_demos.SRC, p))]
    print("%-4s %d recording(s) shipped %s" % ("ok" if not bad else "FAIL", len(have), ", ".join(bad)))
    print("PASS" if not bad else "FAIL"); return 0 if not bad else 1

if __name__ == "__main__":
    sys.exit(main())
