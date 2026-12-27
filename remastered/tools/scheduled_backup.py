"""Windows Task Scheduler job (no AI tokens): local snapshot, project_backup.py once a day (Google Drive, M:, F:), push to the fork, skipped while ship.py runs.

python scheduled_backup.py        run both backups now (or skip if a ship is running)
Log: tools/test-results/scheduled_backup.log (last runs appended).
Locks (tools/shiplock.py, Q11): holds test-results/backup.lock for the whole run (a second backup skips; ship.py waits
for it), and checks ship.lock before EACH step - a ship that starts during backup_local stops the push.
"""
import os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shiplock
LOCK = os.path.join(HERE, "test-results", "ship.lock")
BACKUP_LOCK = os.path.join(HERE, "test-results", "backup.lock")
LOG = os.path.join(HERE, "test-results", "scheduled_backup.log")

def log(s):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f: f.write(time.strftime("%Y-%m-%d %H:%M ") + s + "\n")

def run_cmd(cmd):
    """(exit code, last output line)."""
    # pythonw has no console; git under it died with 0xC000013A, so give the children a hidden one
    r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    out = (r.stdout + r.stderr).strip().splitlines()
    return r.returncode, out[-1] if out else ""

def main():
    # our own lock FIRST, then look at the ship's: ship.py takes ship.lock first, then waits on ours - one side
    # always sees the other
    if not shiplock.acquire(BACKUP_LOCK):
        log("skipped: another scheduled backup is running (pid %s)" % shiplock.live_pid(BACKUP_LOCK)); return
    try:
        day = os.path.join(HERE, "test-results", "project_backup.day"); today = time.strftime("%Y-%m-%d")
        due = not os.path.isfile(day) or open(day).read().strip() != today          # once a day; a failed run is tried again 2 h later
        for cmd in ([sys.executable, "backup_local.py"], *([[sys.executable, "project_backup.py", "daily"]] if due else []),
                    [sys.executable, "backup_to_fork.py", "periodic backup: " + time.strftime("%Y-%m-%d %H:%M")]):
            pid = shiplock.live_pid(LOCK)
            if pid:
                log("skipped%s: ship.py is running (pid %s)" % ("" if cmd[1] == "backup_local.py" else " " + cmd[1], pid))
                return
            rc, last = run_cmd(cmd)
            log("%s exit %d: %s" % (cmd[1], rc, last))
            if cmd[1] == "project_backup.py" and rc == 0: open(day, "w").write(today)
    finally:
        shiplock.release(BACKUP_LOCK)

if __name__ == "__main__":
    main()
