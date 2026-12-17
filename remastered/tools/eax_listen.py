"""Owner's listening helper for the EAX reverb variants of Lee Hong's basement (C1_4). Works on the TEST install (build/Hitman Codename 47 TEST).
  python tools/eax_listen.py build            (re)build the variants stock default a b c from the install's current C1_4 (first run saves it as C1_4.zip.eax_orig)
  python tools/eax_listen.py use b            put variant b into the install (a restart of the mission is enough; load the game, go to the basement)
  python tools/eax_listen.py restore          put the original C1_4 back
Variants: see tasks/notes/water-splash-eax.md (listening guide)."""
import os, sys, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "re"))
import headless
LV = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
ORIG = LV + ".eax_orig"
AB = os.path.join(HERE, "test-results", "eax_ab")

def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd in ("build", "use") and not os.path.exists(ORIG): shutil.copy2(LV, ORIG)
    if cmd == "build":
        subprocess.check_call([sys.executable, os.path.join(HERE, "eax_ab.py"), "C1_4", "stock", "default", "a", "b", "c"])
        # eax_ab reads the install's current level: make sure it read the ORIGINAL, not a variant left there
    elif cmd == "use" and len(sys.argv) > 2:
        src = os.path.join(AB, "C1_4_%s.zip" % sys.argv[2])
        if not os.path.exists(src): raise SystemExit("no %s: run build first" % src)
        shutil.copy2(src, LV); print("C1_4 =", sys.argv[2])
    elif cmd == "restore" and os.path.exists(ORIG):
        shutil.copy2(ORIG, LV); print("original C1_4 back")
    else:
        print(__doc__)

if __name__ == "__main__":
    main()
