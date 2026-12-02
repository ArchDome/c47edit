"""One command for the whole loop: build -> sanity check -> every automated test -> Nexus package -> install check
-> backups (backup_local.py snapshot of mod/ + backup_to_fork.py push of code/docs).

python ship.py "commit message"            build, sanity, test (tests/run_all.py --compile --smoke), package, back up
python ship.py --no-package "message"      skip the PyInstaller package (fast iteration)
python ship.py --no-backup                 everything but the push to ArchDome/c47edit
python ship.py --no-install-check          skip installing the packaged exe on a fresh GOG copy
python ship.py --full                      no shortcuts: every step and every test runs (see below)
Stops at the first failing step (nothing untested gets packaged or backed up) and prints a timing summary.

Shortcuts (off with --full):
  - Tests: run_all.py --skip-unchanged - a test whose inputs (tests/testdeps.py) are identical to its last pass is
    skipped; the skipped ones are listed. After a failure, the next ship runs only what failed or changed.
  - Resume: test-results/ship_state.json remembers the steps that finished for the working tree's git tree hash
    (tracked + untracked files, plus mod/handmade sizes/mtimes). A re-run with the SAME tree (e.g. after a flaky
    failure, or a fix outside the repo) starts at the step that failed; any change to the tree runs every step again.
Live progress: test-results/status.json (shipstatus.py).
"""
import hashlib, json, os, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import shipstatus
STATE = os.path.join(HERE, "test-results", "ship_state.json")
# steps that are only worth skipping on resume: the rest (backups) always run
RESUMABLE = ("plugins", "build", "sanity", "test", "package", "install-check")

def step(name, cmd):
    t = time.time()
    print("== %s: %s" % (name, " ".join(cmd[1:])), flush=True)
    r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip().splitlines()
    dt = time.time() - t
    # on failure: the last lines, minus the test summary's PASS rows (so a FAIL row and its output always show)
    tail = [l for l in out if not l.startswith("PASS ")][-24:] if r.returncode else out[-3:]
    if name == "test" and not r.returncode:              # say what the shortcut left out
        tail = [l for l in out if l.startswith("skipped ")][:1] + tail
    for l in tail: print("   " + l)
    print("   -> %s in %.0f s" % ("OK" if r.returncode == 0 else "FAILED (exit %d)" % r.returncode, dt), flush=True)
    return r.returncode == 0, dt

def unmerged():
    """Files with an unresolved git merge (unmerged index entries) or leftover conflict markers - never ship those."""
    r = subprocess.run(["git", "-C", C47, "diff", "--name-only", "--diff-filter=U"], capture_output=True, text=True)
    bad = [l for l in r.stdout.splitlines() if l.strip()]
    r = subprocess.run(["git", "-C", C47, "grep", "-l", "-E", "^(<<<<<<< |>>>>>>> )"], capture_output=True, text=True)
    return bad + [l for l in r.stdout.splitlines() if l.strip() and l not in bad]

def tree_hash():
    """git tree hash of the working tree as it is (tracked + untracked, .gitignore respected) - via a throw-away
    copy of the index, so the real index and HEAD are untouched - plus mod/handmade (game data, not in git:
    sizes + mtimes). None if git fails (then nothing resumes)."""
    try:
        gitdir = subprocess.run(["git", "-C", C47, "rev-parse", "--git-dir"], capture_output=True, text=True).stdout.strip()
        idx = os.path.join(gitdir if os.path.isabs(gitdir) else os.path.join(C47, gitdir), "index")
        tmpdir = os.path.join(HERE, "test-results"); os.makedirs(tmpdir, exist_ok=True)   # J:, never C: (AGENTS rule 1)
        fd, tmp = tempfile.mkstemp(prefix="ship_index_", dir=tmpdir); os.close(fd)
        try:
            if os.path.exists(idx): shutil.copy2(idx, tmp)          # its stat cache keeps `git add -A` fast
            env = dict(os.environ, GIT_INDEX_FILE=tmp)
            subprocess.run(["git", "-C", C47, "add", "-A"], env=env, capture_output=True, check=True)
            tree = subprocess.run(["git", "-C", C47, "write-tree"], env=env, capture_output=True, text=True,
                                  check=True).stdout.strip()
        finally:
            try: os.remove(tmp)
            except OSError: pass
        h = hashlib.sha1(tree.encode())
        for r, ds, fs in os.walk(os.path.join(C47, "mod", "handmade")):
            for f in sorted(fs):
                try: st = os.stat(os.path.join(r, f)); h.update(("%s %d %d\n" % (os.path.relpath(os.path.join(r, f), C47).lower(), st.st_size, st.st_mtime_ns)).encode())
                except OSError: pass
        return "%s+%s" % (tree[:12], h.hexdigest()[:12])
    except Exception:
        return None

def load_state(tree):
    try: st = json.load(open(STATE))
    except (OSError, ValueError): return []
    return st.get("done", []) if tree and st.get("tree") == tree else []

def save_state(tree, done):
    if not tree: return
    try:
        tmp = STATE + ".tmp"; json.dump({"tree": tree, "done": done, "t": time.strftime("%Y-%m-%d %H:%M:%S")}, open(tmp, "w"))
        os.replace(tmp, STATE)
    except OSError: pass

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
    full = "--full" in sys.argv
    py = sys.executable
    # compile the plugins first: build_mod packs whatever .asi files are there (git doesn't hold them), and after a
    # merge of session branches the old DLLs were shipped and tested (2026-11-30: 10 "failures" from stale builds)
    plan = [("plugins", [py, "build_plugins.py"]),
            ("build", [py, "build_mod.py"]),
            # 15 s: C1_4 with every plugin under the crash catcher - a plugin faulting every frame fails here, not
            # 2 hours into a crawling suite (2026-12-02: rating.rs)
            ("sanity", [py, os.path.join("re", "sanity.py")]),
            ("test", [py, os.path.join("tests", "run_all.py"), "--compile", "--smoke"] + ([] if full else ["--skip-unchanged"]))]
    if "--no-package" not in sys.argv:
        plan.append(("package", [py, "package_nexus.py"]))
        if "--no-install-check" not in sys.argv:          # the packaged exe on a fresh GOG copy (~80 s)
            plan.append(("install-check", [py, os.path.join("installer", "test_install_cli.py")]))
    if "--no-backup" not in sys.argv:
        plan.append(("local-backup", [py, "backup_local.py"]))     # mod/ game data, kept off GitHub
        plan.append(("backup", [py, "backup_to_fork.py"] + ([msg] if msg else [])))
    tree = tree_hash()
    done = [] if full else load_state(tree)
    # resume only from the front: once a step runs, every later step runs too (its inputs may have changed)
    resume = []
    for name, _ in plan:
        if name in done and name in RESUMABLE and not (name == "build" and not os.path.isdir(os.path.join(C47, "build", "release"))):
            resume.append(name)
        else: break
    if resume: print("resuming (same tree %s): %s already done" % (tree, ", ".join(resume)), flush=True)
    shipstatus.update("ship", started=time.strftime("%Y-%m-%d %H:%M:%S"), tree=tree, steps_done=list(resume),
                      steps=[n for n, _ in plan], result="running", step=None)
    times = []; finished = list(resume)
    for name, cmd in plan:
        if name in resume: continue
        shipstatus.update("ship", step=name)
        ok, dt = step(name, cmd); times.append((name, dt))
        if not ok:
            save_state(tree, finished)
            shipstatus.update("ship", step=None, result="FAILED at %s" % name)
            print("\nSTOPPED at %s." % name + (" Re-run without changes to resume here." if tree else "")); sys.exit(1)
        finished.append(name); save_state(tree, finished)
        shipstatus.update("ship", steps_done=list(finished))
    shipstatus.update("ship", step=None, result="OK")
    print("\nall done: " + ", ".join("%s %.0f s" % t for t in times) + " (total %.0f s)" % sum(t for _, t in times))

if __name__ == "__main__":
    main()
