"""The laptop half of tools/remote.py (second test machine, see tools/re/HEADLESS.md "Second machine").

Never started by hand and never stored on the laptop: remote.py sends this file over ssh to the laptop's Python on
every call (stdin: one line with its length, the source, one line of JSON arguments, then any payload), so the
laptop always runs the calling checkout's version. remote.py also imports walk() from here, so both machines list
files the same way. Modes (args["mode"]):
  manifest  {rel: [size, mtime]} of a checkout folder (first use: seeds it with a local copy of the base bundle)
  extract   reads a tar stream of changed files into the folder, deletes the listed stale ones
  run       runs one test in the folder; replies with its exit code, its output, then a tar of the files it wrote
            under tools/test-results (screenshots)
Every call also keeps the owner's status file current (C:\\GameDev\\C47-slots\\status.json, read by the laptop
window tools/laptop_viewer/laptop_viewer.ps1) and obeys its pause flag (_control\\pause.flag: no new syncs or tests).
Only the Python standard library: it runs before anything is synced.
"""
import json, os, re, shutil, subprocess, sys, tarfile, time

RECENT = 20                                   # finished tests kept in status.json
BAD_FOR = float(os.environ.get("C47_REMOTE_BAD_FOR", 6 * 3600))   # a test that failed here stays on the PC this long
VIEWER = ("laptop_viewer.ps1", "Laptop tests.bat")    # tools/laptop_viewer/* -> C47-slots\viewer (owner's launcher)

def walk(root, parts, skip):
    """{relative path with '/': [size, whole-second mtime]} of the synced parts of a checkout."""
    m = {}
    for p in parts:
        top = os.path.join(root, p)
        if os.path.isfile(top):
            st = os.stat(top); m[p.replace("\\", "/")] = [st.st_size, int(st.st_mtime)]; continue
        for d, ds, fs in os.walk(top):
            ds[:] = [x for x in ds if x not in skip and not x.startswith("_tmp")]
            for f in fs:
                if f.lower().endswith((".log", ".pyc")): continue          # run logs / caches are not inputs
                s = os.path.join(d, f)
                try: st = os.stat(s)
                except OSError: continue
                m[os.path.relpath(s, root).replace("\\", "/")] = [st.st_size, int(st.st_mtime)]
    return m

def _inside(root, rel):
    t = os.path.normpath(os.path.join(root, rel))
    if os.path.isabs(rel) or ".." in rel.replace("\\", "/").split("/") or not t.startswith(os.path.normpath(root) + os.sep):
        raise ValueError("bad path " + rel)
    return t

# ---- the owner's status file + pause flag -------------------------------------------------------------------------
# status.json: {"slots": {"0": {test, checkout, session, start, deadline}}, "recent": [{test, checkout, session,
# result, secs, end}], "durations": {test: secs of its last run}, "last_contact": t, "last_sent": t, "paused": bool}
# (laptop clock). Written by every agent process under the mutex Local\C47LaptopStatus (all ssh sessions are session 0
# and share Local\), as tmp + os.replace so the viewer never reads half a file.

class _StatusLock:
    def __enter__(self):
        import ctypes
        self.k = ctypes.windll.kernel32; self.k.CreateMutexW.restype = ctypes.c_void_p
        self.h = self.k.CreateMutexW(None, False, "Local\\C47LaptopStatus")
        self.k.WaitForSingleObject(ctypes.c_void_p(self.h), 10000)
        return self
    def __exit__(self, *a):
        import ctypes
        self.k.ReleaseMutex(ctypes.c_void_p(self.h)); self.k.CloseHandle(ctypes.c_void_p(self.h))

def status_path(sdir): return os.path.join(sdir, "status.json")
def pause_path(sdir): return os.path.join(sdir, "_control", "pause.flag")
def is_paused(sdir): return os.path.exists(pause_path(sdir))

def load_status(sdir):
    try:
        with open(status_path(sdir), encoding="utf-8") as f: st = json.load(f)
    except (OSError, ValueError): st = {}
    st.setdefault("slots", {}); st.setdefault("recent", []); st.setdefault("durations", {})
    return st

def update_status(sdir, change=None, sent=False):
    """Apply change(status) under the lock, drop slots past their deadline (a test whose ssh died), write it."""
    with _StatusLock():
        st = load_status(sdir); now = time.time()
        for k in [k for k, v in st["slots"].items() if v.get("deadline", 0) < now]: del st["slots"][k]
        r = change(st) if change else None
        st["last_contact"] = now; st["paused"] = is_paused(sdir)
        if sent: st["last_sent"] = now
        st["recent"] = st["recent"][-RECENT:]
        tmp = status_path(sdir) + ".%d.tmp" % os.getpid()
        with open(tmp, "w", encoding="utf-8") as f: json.dump(st, f, indent=1)
        for i in range(50):                     # the viewer may hold it open for a moment (no FILE_SHARE_DELETE)
            try: os.replace(tmp, status_path(sdir)); break
            except PermissionError: time.sleep(0.05)
        else:
            try: os.remove(tmp)
            except OSError: pass
        return r

def share_with_owner(sdir, src_tools=None):
    """C47-slots is created by c47runner; the owner's own account runs the viewer: BUILTIN\\Users (S-1-5-32-545)
    may read the whole folder and change _control (the pause flag). Once (marker file). Also refreshes the owner's
    launcher in C47-slots\\viewer from the calling checkout's tools/laptop_viewer."""
    ctl = os.path.join(sdir, "_control"); os.makedirs(ctl, exist_ok=True)
    mark = os.path.join(ctl, "acl_v1")
    if not os.path.exists(mark) and os.name == "nt":
        r1 = subprocess.run(["icacls", sdir, "/grant", "*S-1-5-32-545:(OI)(CI)RX"], capture_output=True)
        r2 = subprocess.run(["icacls", ctl, "/grant", "*S-1-5-32-545:(OI)(CI)M"], capture_output=True)
        if r1.returncode == 0 and r2.returncode == 0: open(mark, "w").close()
    if src_tools:
        vd = os.path.join(sdir, "viewer"); os.makedirs(vd, exist_ok=True)
        for f in VIEWER:
            s, t = os.path.join(src_tools, "laptop_viewer", f), os.path.join(vd, f)
            try:
                if os.path.isfile(s) and (not os.path.exists(t) or os.path.getmtime(t) != os.path.getmtime(s)
                                          or os.path.getsize(t) != os.path.getsize(s)):
                    shutil.copy2(s, t)
            except OSError: pass
        s, t = os.path.join(src_tools, "laptop_jobs.py"), os.path.join(sdir, "_runner", "laptop_jobs.py")
        try:
            if os.path.isfile(s) and (not os.path.exists(t) or os.path.getsize(t) != os.path.getsize(s)
                                      or os.path.getmtime(t) != os.path.getmtime(s)):
                os.makedirs(os.path.dirname(t), exist_ok=True); shutil.copy2(s, t)
        except OSError: pass
        for f in os.listdir(vd):                       # an older viewer's files (laptop_viewer.pyw until 2026-12-01)
            if f not in VIEWER:
                try: os.remove(os.path.join(vd, f))
                except OSError: pass

# ---- sync -----------------------------------------------------------------------------------------------------------
def seed(root, base, parts, skip):
    """A new checkout folder starts as a local copy of the base bundle (fast, nothing over the network); the sync
    after it sends only what differs. A part the bundle lacks (added to the sync after the bundle was made, e.g.
    mod/handmade, 190 MB) is copied from the main checkout's folder here (C47-slots\\C47) when that has it."""
    main = os.path.join(os.path.dirname(os.path.normpath(root)), "C47")
    for p in parts:
        s, t = os.path.join(base, p), os.path.join(root, p)
        if not os.path.exists(s) and os.path.normcase(main) != os.path.normcase(os.path.normpath(root)):
            s = os.path.join(main, p)
        if os.path.isfile(s):
            os.makedirs(os.path.dirname(t), exist_ok=True); shutil.copy2(s, t)
        elif os.path.isdir(s):
            shutil.copytree(s, t, dirs_exist_ok=True,
                            ignore=lambda d, names: [n for n in names if n in skip or n.startswith("_tmp")])

SHARED = "@shared/"           # tar / manifest names for files that live in C47-slots itself, next to the checkouts

def _target(root, rel):
    """Where a synced name lives: in the checkout folder, or (SHARED prefix) in C47-slots - e.g. 'mind palace/tools/
    c47_to_glb.py', which re/testcopy.py imports from three folders above tools/re."""
    if rel.startswith(SHARED): return _inside(os.path.dirname(os.path.normpath(root)), rel[len(SHARED):])
    return _inside(root, rel)

def walk_shared(root, shared):
    sdir = os.path.dirname(os.path.normpath(root)); m = {}
    for rel in shared:
        try: st = os.stat(os.path.join(sdir, rel))
        except OSError: continue
        m[SHARED + rel] = [st.st_size, int(st.st_mtime)]
    return m

def extract(root, stream, delete):
    n, errors = 0, []
    with tarfile.open(fileobj=stream, mode="r|") as tf:
        for m in tf:
            if not m.isfile(): continue
            try:
                t = _target(root, m.name)
                os.makedirs(os.path.dirname(t), exist_ok=True)
                src = tf.extractfile(m); tmp = t + ".c47sync"
                with open(tmp, "wb") as f: shutil.copyfileobj(src, f, 1 << 20)
                os.utime(tmp, (m.mtime, m.mtime))
                os.replace(tmp, t); n += 1
            except (OSError, ValueError) as e:                 # e.g. a file a running test game holds open
                errors.append("%s: %s" % (m.name, e))
                try: os.remove(tmp)
                except (OSError, UnboundLocalError): pass
    for rel in delete:
        try: os.remove(_target(root, rel))
        except FileNotFoundError: pass
        except (OSError, ValueError) as e: errors.append("delete %s: %s" % (rel, e))
    return {"written": n, "deleted": len(delete), "errors": errors}

# ---- one test -------------------------------------------------------------------------------------------------------
def headless_free(n=4):
    """Free headless.py game slots on THIS machine right now (Local\\C47HeadlessPlace%d, a take-and-give-back of each),
    0 while an exclusive (RUN_ALONE) run waits at the gate Local\\C47HeadlessGate2. Something run on the laptop
    directly (not through remote.py, e.g. a full run_all there) holds these without showing in status.json."""
    if os.environ.get("C47_AGENT_FREE"): return int(os.environ["C47_AGENT_FREE"])    # tests/test_remote_agent.py
    import ctypes
    k = ctypes.windll.kernel32; k.CreateMutexW.restype = ctypes.c_void_p
    def peek(name):
        h = ctypes.c_void_p(k.CreateMutexW(None, False, name))
        try:
            if k.WaitForSingleObject(h, 0) in (0, 0x80): k.ReleaseMutex(h); return True
            return False
        finally: k.CloseHandle(h)
    if not peek("Local\\C47HeadlessGate2"): return 0
    return sum(peek("Local\\C47HeadlessPlace%d" % i) for i in range(n))

# ---- a test's OWN time: the per-test timeout leaves out time queued for a game slot / a ship's lock ----------------
# Used here (laptop tests run directly), by tests/run_all.py (PC tests); tools/laptop_jobs.py keeps a copy (it runs on
# the laptop from its own file, without this module). 2026-12-23 nightly: 4 of 10 "failures" were tests ended while
# still queued for a slot, logged "0 s queued" (headless prints "waited N s" only once it GOT the slot).
WAITED = re.compile(rb"waited (\d+) s for (?:a game slot|\d+ game slot|the owner's game)")    # headless.py, a wait that ended

def slot_state(slot_dir, pid):
    """headless.py's live state for test process `pid` (_slot_info, env C47_SLOT_INFO_DIR): "waiting" (a game slot),
    "waiting-ship" (a ship's lock), "playing", or None (no game asked for / between games / no file)."""
    try:
        with open(os.path.join(slot_dir, "%d.json" % pid)) as f: return json.load(f).get("state")
    except (OSError, ValueError): return None

class OwnClock:
    """Wall time since t0 minus the time queued: max(time the process's slot state read "waiting*" (sampled per
    tick), its finished "waited N s" lines (also games in child processes)) - the same wait is often seen both ways.
    over(): the reason to end it, or None - its own time past `timeout`, or all of it past `cap`. Time spent waiting
    for the OWNER's game ("waiting-owner", "waited N s for the owner's game") is left out of the cap too: he may play
    longer than the cap, and a test that only waited for him is not a hung test (12-26: it ended as rc 124, a FAIL)."""
    def __init__(self, t0, state_of):
        self.t0 = self.last = t0; self.state_of = state_of; self.polled = 0.0; self.reported = 0.0
        self.owner_polled = 0.0; self.owner_reported = 0.0
    def tick(self, now):
        st = self.state_of()
        if st and st.startswith("waiting"): self.polled += now - self.last
        if st == "waiting-owner": self.owner_polled += now - self.last
        self.last = now
    def saw(self, line):
        """A line of the test's output: a finished wait it reports ("waited N s for ..."), counted as queued."""
        m = WAITED.search(line)
        if not m: return
        self.reported += float(m.group(1))
        if b"owner" in m.group(0): self.owner_reported += float(m.group(1))
    @property
    def queued(self): return max(self.polled, self.reported)
    @property
    def owner(self): return max(self.owner_polled, self.owner_reported)
    def own(self, now): return now - self.t0 - self.queued
    def over(self, now, timeout, cap):
        if self.own(now) > timeout: return "its own time passed %d s" % timeout
        if now - self.t0 - self.owner > cap: return "queued + run time passed the %d s cap" % cap
        return None

def run_own(argv, cwd, env, timeout, cap, slot_dir, where="", every=None, info=None, **popen):
    """Run argv (stdout + stderr captured as bytes) until it exits, its own time passes `timeout` or its whole time
    `cap`; then kill it (its headless games sit in a job object that closes with it). Returns (rc, output); rc 124 =
    ended, with a TIMEOUT line naming the reason. env gets C47_SLOT_INFO_DIR = slot_dir (where its headless writes its
    state). every(clock, now): called once a second (status refresh). info: a dict that gets "queued" (seconds)."""
    import threading
    env = dict(env); env["C47_SLOT_INFO_DIR"] = slot_dir
    os.makedirs(slot_dir, exist_ok=True)
    t0 = time.time()
    p = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, **popen)
    clock = OwnClock(t0, lambda: slot_state(slot_dir, p.pid)); chunks = []
    def pump():
        for l in p.stdout:
            chunks.append(l)
            clock.saw(l)
    th = threading.Thread(target=pump, daemon=True); th.start()
    rc = None
    while True:
        th.join(1)
        if not th.is_alive(): p.wait(); rc = p.returncode; break
        now = time.time(); clock.tick(now)
        if every: every(clock, now)
        why = clock.over(now, timeout, cap)
        if why:
            p.kill(); th.join(10); rc = 124
            chunks.append(("\nTIMEOUT after %d s%s (%s; %d s of its own, %d s queued for game slots / the ship lock)"
                           % (now - t0, where, why, clock.own(now), clock.queued)).encode())
            break
    if info is not None: info["queued"] = clock.queued
    try: os.remove(os.path.join(slot_dir, "%d.json" % p.pid))     # a killed test leaves its state file behind
    except OSError: pass
    return rc, b"".join(chunks)

# ---- the job runner in the test account's signed-in session (tools/laptop_jobs.py): screenshots work there -------
STARTUP = os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Startup", "C47 jobs.vbs")

def runner_alive(sdir):
    """The signed-in job runner's session id if its heartbeat is fresh (< 10 s), else None."""
    try:
        r = json.load(open(os.path.join(sdir, "jobs", "runner.json")))
        return r.get("session") if time.time() - r.get("t", 0) < 10 else None
    except (OSError, ValueError): return None

def install_runner(sdir):
    """The .vbs in this account's Startup folder that starts laptop_jobs.py (no window) at each sign-in."""
    script = os.path.join(sdir, "_runner", "laptop_jobs.py")
    os.makedirs(os.path.dirname(STARTUP), exist_ok=True)
    with open(STARTUP, "w") as f:
        f.write('CreateObject("WScript.Shell").Run """%s"" ""%s""", 0, False\r\n' % (
            os.path.join(os.path.dirname(sys.executable), "pythonw.exe"), script))
    return {"startup": STARTUP, "script_there": os.path.exists(script)}

def run_in_session(sdir, argv, cwd, env, timeout, cap=None, every=None):
    """Hand one test to the signed-in runner; (rc, output). The runner applies the timeout (its own time; "cap" = its
    whole time; a runner started before 2026-12-23 reads only "timeout", as a hard limit); +60 s slack here."""
    cap = cap or timeout
    jobs = os.path.join(sdir, "jobs"); jid = "%d_%d" % (os.getpid(), int(time.time() * 1000))
    base = os.path.join(jobs, jid)
    with open(base + ".tmp", "w") as f:
        json.dump({"argv": [os.path.join(os.path.dirname(sys.executable), "python.exe")] + argv, "cwd": cwd,
                   "env": env, "timeout": timeout, "cap": cap, "slots": os.path.join(sdir, "slotinfo")}, f)
    os.replace(base + ".tmp", base + ".job.json")
    end = time.time() + cap + 60
    while time.time() < end:
        if every: every(None, time.time())
        if os.path.exists(base + ".rc"):
            rc = int(open(base + ".rc").read().strip() or 125)
            so = open(base + ".out", "rb").read() if os.path.exists(base + ".out") else b""
            for x in (".rc", ".out"):
                try: os.remove(base + x)
                except OSError: pass
            return rc, so
        if os.path.exists(base + ".job.json") and not runner_alive(sdir):   # runner gone before it took the job
            try: os.remove(base + ".job.json"); return None, b""
            except OSError: pass
        time.sleep(0.5)
    return 124, b"\nTIMEOUT: the laptop's signed-in job runner gave no result in %d s" % (cap + 60)

def run(root, argv, env, timeout, out, slot="?", checkout="?", session="?", need=1, cap=None):
    """need > 1: an exclusive (RUN_ALONE) test that the PC sent holding all its laptop slots (remote.Slots.take_all):
    it starts only when that many of this machine's headless slots are free, and shows in slots 0..need-1."""
    sdir = os.path.dirname(os.path.normpath(root)); test = os.path.basename(argv[0]) if argv else "?"
    # durations per test AND its arguments: test_guard_patch_stack runs once per level, and C1_4 (~110 s) got 3x
    # C0_1's 59 s here -> "TIMEOUT after 177 s" (2026-12-21). The "bad" marks stay per test file (forget by name).
    dkey = " ".join([test] + list(argv[1:]))
    shown = [str(i) for i in range(need)] if need > 1 else [str(slot)]
    def claim(st):
        if is_paused(sdir): return "PAUSED"                  # checked under the lock: no test starts after a pause
        # laptop games busy with something remote.py didn't send (a stray run): say so at once - the PC runs it
        # instead of this test waiting 600 s for a slot here (2026-12-01: three 870 s timeouts in one ship)
        if headless_free() < need: return "BUSY"
        now = time.time()
        # failed or hung HERE lately (passed on the PC after, as a rule): the PC runs it for the next BAD_FOR seconds
        # (2026-12-01 after waking from sleep: lockstep games never reached frame 1 on the laptop, 270-870 s each)
        if now - st.setdefault("bad", {}).get(test, 0) < BAD_FOR: return "SKIP"
        for k in shown:
            st["slots"][k] = {"test": test, "checkout": checkout, "session": session, "start": now,
                              "deadline": now + timeout + 60, "expect": st["durations"].get(dkey),
                              **({"alone": True} if need > 1 else {})}
        return None
    # a test that passed here before gets 3x that time (at least 120 s), never more than the PC asked for
    known = load_status(sdir)["durations"].get(dkey)
    if known: timeout = int(min(timeout, max(120, 3 * known)))
    cap = max(cap or timeout, timeout)          # timeout = the test's own time; cap = queued included (older PC: = timeout)
    said = [time.time()]
    def every(clock, now):                      # keep its status rows alive while it runs (they expire at "deadline")
        if now - said[0] < 30: return
        said[0] = now
        def push(st):
            for k in shown:
                if k in st["slots"]: st["slots"][k]["deadline"] = now + timeout + 60
        update_status(sdir, push)
    why = update_status(sdir, claim, sent=True)
    if why:
        out.write(b"C47AGENT-" + why.encode() + b"\n"); out.flush(); return
    tools = os.path.join(root, "tools"); results = os.path.join(tools, "test-results")
    e = dict(os.environ); e.update(env)
    t0 = time.time(); rc = 125; so = b""
    try:
        sess = runner_alive(sdir) if env.get("C47_LAPTOP_DIRECT") != "1" else None
        if sess is not None:
            rc, so = run_in_session(sdir, argv, tools, env, timeout, cap, every)
            if rc is None: sess = None                                      # runner vanished: run it here after all
        if sess is None:
            rc, so = run_own([sys.executable] + argv, tools, e, timeout, cap, os.path.join(sdir, "slotinfo"),
                             " on the laptop", every)
    finally:
        secs = time.time() - t0
        def done(st):
            for k in shown: st["slots"].pop(k, None)
            st["recent"].append({"test": test, "checkout": checkout, "session": session, "end": time.time(),
                                 "secs": round(secs, 1), "result": "PASS" if rc == 0 else ("TIMEOUT" if rc == 124 else "FAIL")})
            if rc == 0: st["durations"][dkey] = round(secs, 1); st.setdefault("bad", {}).pop(test, None)
            else: st.setdefault("bad", {})[test] = time.time()
        update_status(sdir, done)
    so = so or b""
    out.write(b"C47AGENT %d %d\n" % (rc, len(so))); out.write(so)
    # everything the test wrote under test-results (screenshots, logs); 2 s slack for coarse mtimes
    with tarfile.open(fileobj=out, mode="w|") as tf:
        if os.path.isdir(results):
            for d, ds, fs in os.walk(results):
                ds[:] = [x for x in ds if x != "failed"]
                for f in fs:
                    s = os.path.join(d, f)
                    if f.startswith("last_run"): continue
                    try:
                        if os.stat(s).st_mtime >= t0 - 2: tf.add(s, os.path.relpath(s, tools).replace("\\", "/"), recursive=False)
                    except OSError: pass
    out.flush()

def main():
    inp, out = sys.stdin.buffer, sys.stdout.buffer
    a = json.loads(inp.readline())
    root = a["root"]; sdir = os.path.dirname(os.path.normpath(root))
    if a["mode"] in ("manifest", "extract", "run"):
        os.makedirs(sdir, exist_ok=True); share_with_owner(sdir)
    if a["mode"] == "manifest":
        if is_paused(sdir):
            update_status(sdir); out.write(b'{"paused": true}'); out.flush(); return
        seeded = False
        if not os.path.isdir(os.path.join(root, "tools")) and os.path.isdir(a.get("base", "")):
            seed(root, a["base"], a["parts"], set(a["skip"])); seeded = True
        files = walk(root, a["parts"], set(a["skip"])); files.update(walk_shared(root, a.get("shared", [])))
        share_with_owner(sdir, os.path.join(root, "tools")); update_status(sdir, sent=True)
        out.write(json.dumps({"seeded": seeded, "files": files}).encode())
    elif a["mode"] == "extract":
        os.makedirs(root, exist_ok=True)
        r = extract(root, inp, a["delete"])
        share_with_owner(sdir, os.path.join(root, "tools")); update_status(sdir, sent=True)
        out.write(json.dumps(r).encode())
    elif a["mode"] == "run":
        run(root, a["argv"], a["env"], a["timeout"], out, a.get("slot", "?"), a.get("checkout", "?"), a.get("session", "?"),
            int(a.get("need", 1)), a.get("cap"))
    elif a["mode"] == "caps":
        out.write(json.dumps({"session_runner": runner_alive(sdir)}).encode())
    elif a["mode"] == "runner-install":
        t = os.path.join(sdir, "_runner", "laptop_jobs.py"); os.makedirs(os.path.dirname(t), exist_ok=True)
        if a.get("source"):
            with open(t, "w", encoding="utf-8") as f: f.write(a["source"])
        out.write(json.dumps(install_runner(sdir)).encode())
    elif a["mode"] == "forget":
        def forget(st):
            bad = st.setdefault("bad", {}); names = [t if t.endswith(".py") else t + ".py" for t in a.get("tests") or []]
            gone = [t for t in (names or list(bad)) if bad.pop(t, None)]
            return gone
        out.write(json.dumps({"forgotten": update_status(sdir, forget)}).encode())
    elif a["mode"] == "list":
        r = {}
        if os.path.isdir(root):
            for n in os.listdir(root):
                try: r[n] = os.stat(os.path.join(root, n, "tools")).st_mtime
                except OSError: pass
        out.write(json.dumps(r).encode())
    elif a["mode"] == "drop":
        t = _inside(os.path.dirname(root), os.path.basename(root))
        shutil.rmtree(t, ignore_errors=True); out.write(b'{"dropped": true}')
    out.flush()

if __name__ == "__main__":
    main()
