"""Weekly backup folder (Task Scheduler \\C47\\WeeklyExternalBackup, Sundays 10:00; no AI tokens).

python weekly_backup_folder.py     build the folder now, then show a message box and open it in Explorer

Copies only what can't be rebuilt or re-downloaded into
    J:/GameDev/C47 weekly backup/C47 backup YYYY-MM-DD/
so the owner can drag that one folder onto the external drive. Keeps the newest KEEP folders, deletes older ones.

Left out (rebuildable / reinstallable / scratch): build/, playtest game copies (each playtest's Feedback/ IS copied),
other ioi games/ (except _dumps), backups/ (except the newest zip), tools/re/headless_runs, tools/test-results,
tools/game-driver screenshots, .claude/ (helper worktrees), every junction, _tmp_* and __pycache__, the two downloaded sound libraries in HitmanAudioTool.
Log: tools/test-results/weekly_backup.log
"""
import ctypes, datetime, glob, os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
OUT_ROOT = os.path.join(os.path.dirname(C47), "C47 weekly backup")
KEEP = 2
LOG = os.path.join(HERE, "test-results", "weekly_backup.log")
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)

SKIP_DIRS = [os.path.join(C47, p) for p in (
    "build", "playtests", "other ioi games", "backups", "crashdumps", ".claude",
    os.path.join("tools", "re", "headless_runs"), os.path.join("tools", "test-results"),
    os.path.join("tools", "game-driver"),
    os.path.join("editors", "HitmanAudioTool_v1.0.1", "Hitman Absolution Sound Effects"),
    os.path.join("editors", "HitmanAudioTool_v1.0.1", "Hitman Games Audio"))] + ["__pycache__", "_tmp_*"]
SKIP_FILES = ["_tmp_*", "rrtest_*.zip"]

def log(s):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f: f.write(time.strftime("%Y-%m-%d %H:%M ") + s + "\n")

def robocopy(src, dst, *extra):
    # /XJ: never follow a junction - helper worktrees link the game installs, and following them once made a 216 GB copy
    r = subprocess.run(["robocopy", src, dst, *extra, "/XJ", "/R:1", "/W:1", "/NFL", "/NDL", "/NJH", "/NP"],
                       capture_output=True, text=True, creationflags=NOWIN)
    if r.returncode >= 8: raise RuntimeError("robocopy %s failed (%d): %s" % (src, r.returncode, r.stdout[-400:]))

def build(dest):
    robocopy(C47, dest, "/E", "/XD", *SKIP_DIRS, "/XF", *SKIP_FILES)
    # playtests: only the owner's feedback (notes, F12 snapshots) and the README
    for fb in glob.glob(os.path.join(C47, "playtests", "*", "Feedback")):
        robocopy(fb, os.path.join(dest, os.path.relpath(fb, C47)), "/E")
    robocopy(os.path.join(C47, "playtests"), os.path.join(dest, "playtests"), "README.md")
    dumps = os.path.join(C47, "other ioi games", "_dumps")
    if os.path.isdir(dumps): robocopy(dumps, os.path.join(dest, "other ioi games", "_dumps"), "/E")
    gd = os.path.join(C47, "tools", "game-driver")
    if os.path.isdir(gd): robocopy(gd, os.path.join(dest, "tools", "game-driver"), "/E", "/XF", "*.png", "/XD", "__pycache__")
    zips = sorted(glob.glob(os.path.join(C47, "backups", "mod_*.zip")), key=os.path.getmtime)
    if zips: robocopy(os.path.dirname(zips[-1]), os.path.join(dest, "backups"), os.path.basename(zips[-1]))

def size(path):
    return sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(path) for f in fs)

def main():
    dest = os.path.join(OUT_ROOT, "C47 backup " + datetime.date.today().isoformat())
    try:
        build(dest)
        old = sorted(glob.glob(os.path.join(OUT_ROOT, "C47 backup *")))[:-KEEP]
        for o in old: shutil.rmtree(o, ignore_errors=True)
        gb = size(dest) / 1e9
        log("built %s (%.1f GB), removed %d old" % (dest, gb, len(old)))
        msg = ("Weekly backup: your C47 backup folder is ready (%.1f GB):\n\n%s\n\n"
               "Plug in the external drive and copy that folder onto it." % (gb, dest))
        subprocess.Popen(["explorer", "/select,", dest])
        ctypes.windll.user32.MessageBoxW(None, msg, "C47 weekly external backup", 0x40)
    except Exception as e:
        log("FAILED: %s" % e)
        ctypes.windll.user32.MessageBoxW(None, "Weekly backup folder could not be made:\n\n%s\n\nCopy J:\\GameDev\\C47 "
                                         "by hand this week." % e, "C47 weekly external backup", 0x30)

if __name__ == "__main__":
    main()
