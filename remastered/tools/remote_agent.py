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
import json, os, shutil, subprocess, sys, tarfile, time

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
        for f in os.listdir(vd):                       # an older viewer's files (laptop_viewer.pyw until 2026-12-01)
            if f not in VIEWER:
                try: os.remove(os.path.join(vd, f))
                except OSError: pass

# ---- sync -----------------------------------------------------------------------------------------------------------
def seed(root, base, parts, skip):
    """A new checkout folder starts as a local copy of the base bundle (fast, nothing over the network); the sync
    after it sends only what differs."""
    for p in parts:
        s, t = os.path.join(base, p), os.path.join(root, p)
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

def run(root, argv, env, timeout, out, slot="?", checkout="?", session="?"):
    sdir = os.path.dirname(os.path.normpath(root)); test = os.path.basename(argv[0]) if argv else "?"
    def claim(st):
        if is_paused(sdir): return "PAUSED"                  # checked under the lock: no test starts after a pause
        # laptop games busy with something remote.py didn't send (a stray run): say so at once - the PC runs it
        # instead of this test waiting 600 s for a slot here (2026-12-01: three 870 s timeouts in one ship)
        if headless_free() < 1: return "BUSY"
        now = time.time()
        # failed or hung HERE lately (passed on the PC after, as a rule): the PC runs it for the next BAD_FOR seconds
        # (2026-12-01 after waking from sleep: lockstep games never reached frame 1 on the laptop, 270-870 s each)
        if now - st.setdefault("bad", {}).get(test, 0) < BAD_FOR: return "SKIP"
        st["slots"][str(slot)] = {"test": test, "checkout": checkout, "session": session, "start": now,
                                  "deadline": now + timeout + 60, "expect": st["durations"].get(test)}
        return None
    # a test that passed here before gets 3x that time (at least 120 s), never more than the PC asked for
    known = load_status(sdir)["durations"].get(test)
    if known: timeout = int(min(timeout, max(120, 3 * known)))
    why = update_status(sdir, claim, sent=True)
    if why:
        out.write(b"C47AGENT-" + why.encode() + b"\n"); out.flush(); return
    tools = os.path.join(root, "tools"); results = os.path.join(tools, "test-results")
    e = dict(os.environ); e.update(env)
    t0 = time.time(); rc = 125; so = b""
    try:
        p = subprocess.Popen([sys.executable] + argv, cwd=tools, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, env=e)
        try:
            so, _ = p.communicate(timeout=timeout); rc = p.returncode
        except subprocess.TimeoutExpired:
            p.kill()                   # its headless games sit in a job object that closes with it (headless.py)
            so, _ = p.communicate(); rc = 124
            so = (so or b"") + b"\nTIMEOUT after %d s on the laptop (hung test ended)" % timeout
    finally:
        secs = time.time() - t0
        def done(st):
            st["slots"].pop(str(slot), None)
            st["recent"].append({"test": test, "checkout": checkout, "session": session, "end": time.time(),
                                 "secs": round(secs, 1), "result": "PASS" if rc == 0 else ("TIMEOUT" if rc == 124 else "FAIL")})
            if rc == 0: st["durations"][test] = round(secs, 1); st.setdefault("bad", {}).pop(test, None)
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
        run(root, a["argv"], a["env"], a["timeout"], out, a.get("slot", "?"), a.get("checkout", "?"), a.get("session", "?"))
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
