"""One command for the whole loop: build -> sanity check -> every automated test -> Nexus package -> install check
-> backups (backup_local.py snapshot of mod/ + backup_to_fork.py push of code/docs).

python ship.py "commit message"            build, sanity, test (tests/run_all.py --compile --smoke), package, back up
python ship.py --no-package "message"      skip the PyInstaller package (fast iteration)
python ship.py --no-backup                 everything but the push to ArchDome/c47edit
python ship.py --no-install-check          skip installing the packaged exe on a fresh GOG copy
python ship.py --full                      no shortcuts: every step and every test runs (see below)
python ship.py --serial                    the test step after package / install-check instead of beside them
Stops at the first failing step (nothing untested gets packaged or backed up) and prints a timing summary.

Shortcuts (off with --full):
  - Tests: run_all.py --skip-unchanged - a test whose inputs (tests/testdeps.py) are identical to its last pass is
    skipped; the skipped ones are listed. After a failure, the next ship runs only what failed or changed.
  - Resume: test-results/ship_state.json remembers the steps that finished for the working tree's git tree hash
    (tracked + untracked files, plus mod/handmade sizes/mtimes). A re-run with the SAME tree (e.g. after a flaky
    failure, or a fix outside the repo) starts at the step that failed. A tree that differs only in notes / docs /
    test scripts / playtest presets (non_build()) keeps the build steps and reruns only the test step; any other
    change runs every step again.
  - The test step runs in the background beside package + install-check (they use no game slots).
Live progress: test-results/status.json (shipstatus.py).
"""
import hashlib, json, os, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import shipstatus
STATE = os.path.join(HERE, "test-results", "ship_state.json")
# steps that are only worth skipping on resume: the rest (backups) always run
RESUMABLE = ("lint", "plugins", "launcher", "build", "sanity", "test", "package", "install-check")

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
        # the handmade part must NOT include the git tree: changed_paths() tells "only git files changed" by an equal
        # handmade part (2026-12-03: it was seeded with the tree, so every git change looked like a handmade change
        # and nothing ever resumed or was reused)
        h = hashlib.sha1()
        for r, ds, fs in os.walk(os.path.join(C47, "mod", "handmade")):
            for f in sorted(fs):
                try: st = os.stat(os.path.join(r, f)); h.update(("%s %d %d\n" % (os.path.relpath(os.path.join(r, f), C47).lower(), st.st_size, st.st_mtime_ns)).encode())
                except OSError: pass
        return "%s+%s" % (tree[:12], h.hexdigest()[:12])
    except Exception:
        return None

def non_build(path):
    """A path whose change can't change what plugins / build / sanity / package / install-check make or check: notes
    and docs, the test scripts (the test step's own skip-unchanged handles them), playtest presets. Conservative:
    everything else - all of mod/, plugins/, tools/ - counts as a build input."""
    p = path.replace("\\", "/")
    if p.startswith("mod/"): return False
    # tools/presets/: playtest presets and the files they take from (no build / package script reads them)
    return (p.startswith(("tasks/", "video/", "playtests/", "tools/tests/", "tools/presets/"))
            or p in ("tools/ship.py", "tools/make_playtest.py", "tools/playtest_preset.py", "tools/shipstatus.py")
            or p.lower().endswith(".md")
            or ("/" not in p and p.lower().endswith(".txt")))   # the owner's root notes (IDEAS INBOX.txt, ...)

def changed_paths(old, new):
    """Paths that differ between two tree_hash() values, or None when that can't be told (other mod/handmade data,
    unknown tree object)."""
    if not old or not new or old.split("+")[1:] != new.split("+")[1:]: return None
    r = subprocess.run(["git", "-C", C47, "diff", "--name-only", "--no-renames", old.split("+")[0], new.split("+")[0]],
                       capture_output=True, text=True)
    return [l for l in r.stdout.splitlines() if l.strip()] if r.returncode == 0 else None

def load_state(tree, verbose=True):
    """Steps already done for this tree. A different tree whose changes are all non_build() keeps the done steps
    except the test step (which then runs only the changed tests)."""
    try: st = json.load(open(STATE))
    except (OSError, ValueError): return []
    if not tree: return []
    if st.get("tree") == tree: return st.get("done", [])
    ch = changed_paths(st.get("tree"), tree)
    if ch is None or not all(non_build(p) for p in ch): return []
    if verbose: print("only notes / tests / presets changed since the last ship (%d files: %s) - build steps kept"
                      % (len(ch), ", ".join(ch[:4]) + (" ..." if len(ch) > 4 else "")), flush=True)
    return [s for s in st.get("done", []) if s != "test"]

def save_state(tree, done):
    if not tree: return
    try:
        tmp = STATE + ".tmp"; json.dump({"tree": tree, "done": done, "t": time.strftime("%Y-%m-%d %H:%M:%S")}, open(tmp, "w"))
        os.replace(tmp, STATE)
    except OSError: pass

LOCK = os.path.join(HERE, "test-results", "ship.lock")     # scheduled_backup.py skips while this exists
BACKUP_LOCK = os.path.join(HERE, "test-results", "backup.lock")   # held by scheduled_backup.py while it backs up
BACKUP_WAIT_S = 30 * 60      # a scheduled backup (local snapshot + push) takes minutes; longer means it hangs
BACKUP_POLL_S = 5

def main():
    # atomic: a second ship (or one started while this one runs) refuses instead of overwriting the lock (Q11);
    # a lock whose holder pid is gone is taken over (shiplock.py)
    import shiplock
    if not shiplock.acquire(LOCK):
        sys.exit("ship: another ship is running (pid %s holds %s)" % (shiplock.live_pid(LOCK), LOCK))
    try:
        # a scheduled backup that started before this lock existed may still be pushing: let it finish first
        if not shiplock.wait_free(BACKUP_LOCK, BACKUP_WAIT_S, poll=BACKUP_POLL_S,
                                  on_wait=lambda pid: print("ship: waiting for the scheduled backup (pid %s)" % pid, flush=True)):
            sys.exit("ship: the scheduled backup (pid %s) still holds %s after %d s" % (shiplock.live_pid(BACKUP_LOCK), BACKUP_LOCK, BACKUP_WAIT_S))
        run()
    finally:
        shiplock.release(LOCK)

def run():
    bad = unmerged()
    if bad: sys.exit("ship: unresolved merge / conflict markers in: " + ", ".join(bad))
    msg = next((a for a in sys.argv[1:] if not a.startswith("--")), None)
    full = "--full" in sys.argv
    py = sys.executable
    os.environ["C47_SHIP_RUN"] = "1"      # the ship's own game tests (children inherit this) do not wait for the ship lock
    # compile the plugins first: build_mod packs whatever .asi files are there (git doesn't hold them), and after a
    # merge of session branches the old DLLs were shipped and tested (2026-11-30: 10 "failures" from stale builds)
    plan = [("lint", [py, "lint_plugins.py", "--quiet"]),          # 2 s, static: array sizes, duplicate ids, bare percents, NULs, markers
            ("plugins", [py, "build_plugins.py"]),
            ("launcher", [py, "build_launcher.py"]),               # before build_mod: it ships this exe as Setup.exe (seconds when unchanged)
            ("build", [py, "build_mod.py"]),
            # 15 s: C1_4 with every plugin under the crash catcher - a plugin faulting every frame fails here, not
            # 2 hours into a crawling suite (2026-12-02: rating.rs)
            ("sanity", [py, os.path.join("re", "sanity.py")]),
            ]
    # package + install check run BEFORE the long test step: packaging bugs (a missing bundled file, module or model)
    # showed up only after a 60 min suite, three times on 2026-12-02/03; now they fail in the first 10 minutes
    if "--no-package" not in sys.argv:
        plan.append(("package", [py, "package_nexus.py"]))
        if "--no-install-check" not in sys.argv:          # the packaged exe on a fresh GOG copy (~80 s)
            plan.append(("install-check", [py, os.path.join("installer", "test_install_cli.py")]))
    plan.append(("test", [py, os.path.join("tests", "run_all.py"), "--compile", "--smoke"] + ([] if full else ["--skip-unchanged"])))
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
    times = []; finished = list(resume); t_all = time.time()
    # the test step needs only the build: it runs in the background while package + install-check (no game slots,
    # ~5 min) run here (--serial: one after the other). Its output is printed when it ends.
    todo = [(n, c) for n, c in plan if n not in resume]
    bg = None
    names_todo = [n for n, _ in todo]
    pk = [i for i, n in enumerate(names_todo) if n in ("package", "install-check")]
    if "--serial" not in sys.argv and "test" in names_todo and pk:
        pre = names_todo[:pk[0]]                        # lint / plugins / build / sanity still to run
        bg_after = pre[-1] if pre else None             # start the tests right after the last of them (None: at once)
    else: bg_after = False
    def start_bg():
        nonlocal bg
        cmd = dict(plan)["test"]
        print("== test (in the background, beside package / install-check): %s" % " ".join(cmd[1:]), flush=True)
        bg = (subprocess.Popen(cmd, cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True), time.time())
        # the output goes to a pipe: read it in a thread so a full pipe never stalls the suite
        import threading
        buf = []; th = threading.Thread(target=lambda: buf.extend(bg[0].stdout), daemon=True); th.start()
        bg = bg + (buf, th)
    def finish_bg():
        p, t0, buf, th = bg; p.wait(); th.join()
        out = "".join(buf).strip().splitlines(); dt = time.time() - t0
        tail = [l for l in out if not l.startswith("PASS ")][-24:] if p.returncode else (
            [l for l in out if l.startswith("skipped ")][:1] + out[-3:])
        print("== test (background) finished", flush=True)
        for l in tail: print("   " + l)
        print("   -> %s in %.0f s" % ("OK" if p.returncode == 0 else "FAILED (exit %d)" % p.returncode, dt), flush=True)
        return p.returncode == 0, dt
    def stop(name):
        save_state(tree, finished)
        shipstatus.update("ship", step=None, result="FAILED at %s" % name)
        print("\nSTOPPED at %s." % name + (" Re-run without changes to resume here." if tree else "")); sys.exit(1)
    if bg_after is None: start_bg()
    for name, cmd in todo:
        if name == "test" and bg is not None:
            ok, dt = finish_bg()
        else:
            shipstatus.update("ship", step=name)
            ok, dt = step(name, cmd)
        times.append((name, dt))
        if not ok:
            if bg is not None and name != "test":       # let the background tests finish: their passes are recorded
                print("   (waiting for the background test step: its results are kept for the next ship)", flush=True)
                finish_bg()
            stop(name)
        finished.append(name); save_state(tree, finished)
        shipstatus.update("ship", steps_done=list(finished))
        if bg_after and name == bg_after: start_bg()
    shipstatus.update("ship", step=None, result="OK")
    print("\nall done: " + ", ".join("%s %.0f s" % t for t in times) + " (wall %.0f s)" % (time.time() - t_all))

if __name__ == "__main__":
    main()
