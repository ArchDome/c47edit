"""Add the Hitman: Contracts takedown animations (syringe, fibre wire, knife, meat cleaver pairs) to an INSTALLED game
folder, built from the player's own Hitman: Contracts install - Contracts' data is never shipped with the mod
(feature `takedown_anims`, default off; tasks/notes/nonlethal.md).

python apply_takedowns.py "<game folder>" [--contracts "<Contracts C02-1_MAIN.ZIP>"] [--pairs syringe,wire,knife,cleaver]

For every mission level zip (not the laptops): tools/anm_takedown_port.py (expands PackRepeat.ANM with the folder's own
Repeat.ANM, appends RR_* clips to 47's set and the guards' Skeleton 07 set, writes a full Pack.ANM) into
tools/_tmp_takedown/, its static checks must pass, then the level zip is replaced. Levels that already have the clips
are left alone. The installer's uninstall restores the originals from its backup. Never run it on the GOG FRESH copy.
The installer does the same (c47rr_install.py takedown_step). Playing them: c47menu takedown.rs ([Takedowns] Enabled=1)."""
import glob, os, shutil, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "_tmp_takedown")

def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("--"): sys.exit(__doc__)
    game = os.path.abspath(args[0])
    if "FRESH" in os.path.basename(game).upper(): sys.exit("never the GOG FRESH copy")
    extra = []
    for opt in ("--contracts", "--pairs"):
        if opt in args: extra += [opt, args[args.index(opt) + 1]]
    os.makedirs(OUT, exist_ok=True)
    def has_anm(p):
        try: return any(n.upper().endswith(".ANM") for n in zipfile.ZipFile(p).namelist())
        except Exception: return False
    levels = sorted(p for p in glob.glob(os.path.join(game, "C*_*", "C*_*.zip"))
                    if "laptop" not in os.path.basename(p).lower() and has_anm(p))
    if not levels: sys.exit("no mission levels under %s" % game)
    done = 0
    for lv in levels:
        tmp = os.path.join(OUT, "apply_" + os.path.basename(lv))
        r = subprocess.run([sys.executable, os.path.join(HERE, "anm_takedown_port.py"), lv, tmp, "--game", game] + extra,
                           capture_output=True, text=True)
        out = r.stdout + r.stderr
        if r.returncode != 0 or not os.path.exists(tmp):
            if "already in" in out: print("%-14s already has the takedown clips" % os.path.basename(lv)); done += 1; continue
            print("%-14s FAILED: %s" % (os.path.basename(lv), out.strip().splitlines()[-1:])); continue
        shutil.copy2(tmp, lv); os.remove(tmp); done += 1
        print("%-14s takedown clips added" % os.path.basename(lv))
    print("%d of %d mission levels done" % (done, len(levels)))
    sys.exit(0 if done == len(levels) else 1)

if __name__ == "__main__":
    main()
