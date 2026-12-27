"""The nightly QA's build + full test run, holding tools/test-results/ship.lock the whole time, as ship.py does
(tasks/routines/c47-nightly-qa.md step 2-3; 2026-12-23: the old "60 min with no game running" gate never cleared
because sessions kept starting tests, and the nightly was skipped).

    python tools/nightly_run.py YYYYMMDD [--dry-run] [--game-wait S]      (from J:\\GameDev\\C47)

1. Take ship.lock (tools/shiplock.py: atomic, a dead holder's lock is taken over). A live holder (a ship) -> skip.
   From here every other session's game test waits (headless.py _Slots.acquire waits while the lock exists).
2. Wait at most GAME_WAIT_S (15 min) for the games already running to end - never ends one. Still running after that:
   only test games (an exe under a checkout's build\\Hitman Codename 47 TEST) -> go on (run_all's game slots keep
   them apart); any other hitman.exe (the owner playing, a playtest) -> skip.
3. C47_SHIP_RUN=1 (this run's own tests do not wait for the lock it holds), C47_LOW_PRIO=1, PYTHONPATH as the routine:
   build_plugins.py > test-results/build_plugins_D.log, build_mod.py > build_mod_D.log, then
   tests/run_all.py > test-results/nightly_D.txt (from tools/).
4. The lock is released in a finally block (also on an error or Ctrl+C).
--dry-run: steps 1, 2 and 4 only, printing what step 3 would run (with C47_SHIP_LOCK=<scratch path> and
--game-wait 0 it touches nothing shared).
Exit: 0 = the suite ran (its result is in nightly_D.txt), 2 = skipped (reason printed: "skipped: ..."), 3 = a build
step failed (its log's last 20 lines printed).
"""
import os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import shiplock

LOCK = os.environ.get("C47_SHIP_LOCK", os.path.join(HERE, "test-results", "ship.lock"))   # (headless.py reads the same variable)
GAME_WAIT_S = 15 * 60
GAME_POLL_S = 30
PYPATH = "J:/GameDev/mind palace/tools;J:/GameDev/C47/tools/re"

def games():
    """Executable paths of the running hitman.exe processes (a path may be '' when Windows does not tell)."""
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "Get-CimInstance Win32_Process -Filter \"Name='hitman.exe'\" | ForEach-Object { 'P:' + [string]$_.ExecutablePath }"],
                         capture_output=True, text=True, timeout=60).stdout
    return [l.strip()[2:] for l in out.splitlines() if l.strip().startswith("P:")]   # one line per process, 'P:' + path

def is_test_game(path):
    p = path.replace("/", "\\").lower()
    return "\\build\\hitman codename 47 test\\" in p

def wait_games(limit_s):
    """None = go on; else the reason to skip."""
    t0 = time.time(); told = False
    while True:
        g = games()
        if not g: return None
        if time.time() - t0 >= limit_s:
            other = [p for p in g if not is_test_game(p)]
            if other: return "a game that is not a test is running (%s): the owner may be playing" % ", ".join(p or "<path unknown>" for p in other)
            print("nightly: %d test game(s) still running after %d s: going on (run_all's slots wait for them)" % (len(g), limit_s), flush=True)
            return None
        if not told: print("nightly: waiting up to %d s for %d running game(s) to end (none is ended)" % (limit_s, len(g)), flush=True); told = True
        time.sleep(GAME_POLL_S)

def tail(path, n=20):
    try: return "".join(open(path, errors="replace").readlines()[-n:])
    except OSError: return "(no log)"

def main():
    args = [a for a in sys.argv[1:]]
    day = next((a for a in args if a.isdigit() and len(a) == 8), None)
    if not day: sys.exit("usage: python tools/nightly_run.py YYYYMMDD [--dry-run] [--game-wait S]")
    dry = "--dry-run" in args
    wait_s = float(args[args.index("--game-wait") + 1]) if "--game-wait" in args else GAME_WAIT_S
    res = os.path.join(HERE, "test-results")
    if not shiplock.acquire(LOCK):
        print("skipped: ship.lock is held by a live process (pid %s): a ship is running" % shiplock.live_pid(LOCK)); return 2
    try:
        print("nightly: holding %s (pid %d); other sessions' game tests wait from now" % (LOCK, os.getpid()), flush=True)
        why = wait_games(wait_s)
        if why: print("skipped: " + why); return 2
        env = dict(os.environ, C47_SHIP_RUN="1", C47_LOW_PRIO="1", PYTHONPATH=PYPATH)
        steps = [("build_plugins", [sys.executable, os.path.join(HERE, "build_plugins.py")], HERE, os.path.join(res, "build_plugins_%s.log" % day)),
                 ("build_mod", [sys.executable, os.path.join(HERE, "build_mod.py")], HERE, os.path.join(res, "build_mod_%s.log" % day)),
                 ("run_all", [sys.executable, os.path.join("tests", "run_all.py")], HERE, os.path.join(res, "nightly_%s.txt" % day))]
        for name, cmd, cwd, log in steps:
            if dry: print("dry run: would run %s > %s (cwd %s, C47_SHIP_RUN=1)" % (" ".join(cmd), log, cwd)); continue
            print("nightly: %s > %s" % (name, log), flush=True)
            with open(log, "w") as f:
                r = subprocess.run(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT)
            if name != "run_all" and r.returncode:
                print("nightly: %s failed (exit %d); last lines of %s:\n%s" % (name, r.returncode, log, tail(log))); return 3
        return 0
    finally:
        shiplock.release(LOCK)
        print("nightly: released %s" % LOCK, flush=True)

if __name__ == "__main__":
    sys.exit(main())
