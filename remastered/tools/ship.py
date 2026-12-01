"""One command for the whole loop: build -> every automated test -> Nexus package -> install check -> backups
(backup_local.py snapshot of mod/ + backup_to_fork.py push of code/docs).

python ship.py "commit message"            build, test (tests/run_all.py --compile --smoke), package, back up
python ship.py --no-package "message"      skip the PyInstaller package (fast iteration)
python ship.py --no-backup                 everything but the push to ArchDome/c47edit
python ship.py --no-install-check          skip installing the packaged exe on a fresh GOG copy
Stops at the first failing step (nothing untested gets packaged or backed up) and prints a timing summary.
"""
import os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))

def step(name, cmd):
    t = time.time()
    print("== %s: %s" % (name, " ".join(cmd[1:])), flush=True)
    r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip().splitlines()
    dt = time.time() - t
    # on failure: the last lines, minus the test summary's PASS rows (so a FAIL row and its output always show)
    tail = [l for l in out if not l.startswith("PASS ")][-24:] if r.returncode else out[-3:]
    for l in tail: print("   " + l)
    print("   -> %s in %.0f s" % ("OK" if r.returncode == 0 else "FAILED (exit %d)" % r.returncode, dt), flush=True)
    return r.returncode == 0, dt

def unmerged():
    """Files with an unresolved git merge (unmerged index entries) or leftover conflict markers - never ship those."""
    c47 = os.path.dirname(HERE)
    r = subprocess.run(["git", "-C", c47, "diff", "--name-only", "--diff-filter=U"], capture_output=True, text=True)
    bad = [l for l in r.stdout.splitlines() if l.strip()]
    r = subprocess.run(["git", "-C", c47, "grep", "-l", "-E", "^(<<<<<<< |>>>>>>> )"], capture_output=True, text=True)
    return bad + [l for l in r.stdout.splitlines() if l.strip() and l not in bad]

LOCK = os.path.join(HERE, "test-results", "ship.lock")     # scheduled_backup.py skips while this exists

def main():
    os.makedirs(os.path.dirname(LOCK), exist_ok=True)
    open(LOCK, "w").write(str(os.getpid()))
    try: run()
    finally:
        try: os.remove(LOCK)
        except OSError: pass

def run():
    bad = unmerged()
    if bad: sys.exit("ship: unresolved merge / conflict markers in: " + ", ".join(bad))
    msg = next((a for a in sys.argv[1:] if not a.startswith("--")), None)
    py = sys.executable
    # compile the plugins first: build_mod packs whatever .asi files are there (git doesn't hold them), and after a
    # merge of session branches the old DLLs were shipped and tested (2026-11-30: 10 "failures" from stale builds)
    plan = [("plugins", [py, "build_plugins.py"]),
            ("build", [py, "build_mod.py"]),
            ("test", [py, os.path.join("tests", "run_all.py"), "--compile", "--smoke"])]
    if "--no-package" not in sys.argv:
        plan.append(("package", [py, "package_nexus.py"]))
        if "--no-install-check" not in sys.argv:          # the packaged exe on a fresh GOG copy (~80 s)
            plan.append(("install-check", [py, os.path.join("installer", "test_install_cli.py")]))
    if "--no-backup" not in sys.argv:
        plan.append(("local-backup", [py, "backup_local.py"]))     # mod/ game data, kept off GitHub
        plan.append(("backup", [py, "backup_to_fork.py"] + ([msg] if msg else [])))
    times = []
    for name, cmd in plan:
        ok, dt = step(name, cmd); times.append((name, dt))
        if not ok:
            print("\nSTOPPED at %s." % name); sys.exit(1)
    print("\nall done: " + ", ".join("%s %.0f s" % t for t in times) + " (total %.0f s)" % sum(t for _, t in times))

if __name__ == "__main__":
    main()
