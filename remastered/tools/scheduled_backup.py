"""Windows Task Scheduler job (no AI tokens): local snapshot + push to the fork, skipped while ship.py runs.

python scheduled_backup.py        run both backups now (or skip if a ship is running)
Log: tools/test-results/scheduled_backup.log (last runs appended).
"""
import os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
LOCK = os.path.join(HERE, "test-results", "ship.lock")
LOG = os.path.join(HERE, "test-results", "scheduled_backup.log")

def alive(pid):
    r = subprocess.run(["tasklist", "/FI", "PID eq %d" % pid, "/NH", "/FO", "CSV"], capture_output=True, text=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return any(l.split('","')[1:2] == [str(pid)] for l in r.stdout.splitlines())

def log(s):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f: f.write(time.strftime("%Y-%m-%d %H:%M ") + s + "\n")

def main():
    if os.path.exists(LOCK):
        try: pid = int(open(LOCK).read().strip() or 0)
        except (OSError, ValueError): pid = 0
        if pid and alive(pid): log("skipped: ship.py is running (pid %d)" % pid); return
    for cmd in ([sys.executable, "backup_local.py"],
                [sys.executable, "backup_to_fork.py", "periodic backup: " + time.strftime("%Y-%m-%d %H:%M")]):
        # pythonw has no console; git under it died with 0xC000013A, so give the children a hidden one
        r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        out = (r.stdout + r.stderr).strip().splitlines()
        log("%s exit %d: %s" % (cmd[1], r.returncode, out[-1] if out else ""))

if __name__ == "__main__":
    main()
