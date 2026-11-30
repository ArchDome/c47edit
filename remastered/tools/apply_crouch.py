"""Add the hold-Ctrl crouch-walk animations to an INSTALLED game folder (owner's playtest copies), built from the
player's own Hitman: Contracts install - Contracts' data is never shipped with the mod.

python apply_crouch.py "<game folder>" [--contracts "<Contracts C02-1_MAIN.ZIP>"]

For every mission level zip (not the laptops): tools/anm_crouch_port.py (expands PackRepeat.ANM with the folder's own
Repeat.ANM, appends RR_Crouch_* to 47's animation set 0, writes a full Pack.ANM) into tools/_tmp_crouch/, checks the
result (set 0 is Skeleton 01 = 47, the 11 new clips decode), then replaces the level zip. The installer's uninstall
restores the originals from its own backup. Never run it on the GOG FRESH copy."""
import glob, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "scratch"))
OUT = os.path.join(HERE, "_tmp_crouch")
NEW = ["RR_Crouch_Ambient", "RR_Crouch_Forward", "RR_Crouch_Backwards", "RR_Crouch_Strafe_Left", "RR_Crouch_Strafe_Right"]

def main():
    args = [a for a in sys.argv[1:]]
    if not args or args[0].startswith("--"): sys.exit(__doc__)
    game = os.path.abspath(args[0])
    if "FRESH" in os.path.basename(game).upper(): sys.exit("never the GOG FRESH copy")
    extra = ["--contracts", args[args.index("--contracts") + 1]] if "--contracts" in args else []
    import zipfile, anm_decode as A
    os.makedirs(OUT, exist_ok=True)
    def has_anm(p):                                    # mission levels only: cutscene / extra zips (_Pre, _End, ...) hold no animations
        try: return any(n.upper().endswith(".ANM") for n in zipfile.ZipFile(p).namelist())
        except Exception: return False
    levels = sorted(p for p in glob.glob(os.path.join(game, "C*_*", "C*_*.zip"))
                    if "laptop" not in os.path.basename(p).lower() and has_anm(p))
    if not levels: sys.exit("no mission levels under %s" % game)
    done = 0
    for lv in levels:
        tmp = os.path.join(OUT, "apply_" + os.path.basename(lv))
        r = subprocess.run([sys.executable, os.path.join(HERE, "anm_crouch_port.py"), lv, tmp, "--game", game] + extra,
                           capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(tmp):
            if "already in set 0" in r.stdout + r.stderr:
                print("%-14s already has the crouch clips" % os.path.basename(lv)); done += 1; continue
            print("%-14s FAILED: %s" % (os.path.basename(lv), (r.stdout + r.stderr).strip().splitlines()[-1:])); continue
        z = zipfile.ZipFile(tmp); anm = A.Anm(z.read("Pack.ANM")); z.close()
        names = [nm for nm, _ in anm.records(0)]
        if "Skeleton 01" not in anm.set_name(0) or not all(n in names for n in NEW):
            print("%-14s SKIPPED: set 0 is %r" % (os.path.basename(lv), anm.set_name(0))); os.remove(tmp); continue
        shutil.copy2(tmp, lv); os.remove(tmp); done += 1
        print("%-14s crouch clips added (%d clips in 47's set)" % (os.path.basename(lv), len(names)))
    print("%d of %d mission levels done" % (done, len(levels)))
    sys.exit(0 if done == len(levels) else 1)

if __name__ == "__main__":
    main()
