"""Lock files shared by ship.py and scheduled_backup.py (tasks/QUEUE.md Q11, Antigravity review in tasks/REVIEWS.md).

A lock is a file created atomically (O_CREAT | O_EXCL) holding the holder's pid as its only text. That one line is
kept on purpose: tools/dashboard/serve.py shows the file's text as "pid", and tools/re/headless.py / levelmap.py only
test that the file exists. The holder's start time is the file's mtime (written once, at creation).

A lock is STALE only when its holder is gone: the pid does not exist, has exited, or was reused by a process created
after the lock was written (Windows: OpenProcess + GetExitCodeProcess + GetProcessTimes by pid - never by image
name). A stale lock is taken over; a live one is refused. Takeover runs under a short guard file (<lock>.takeover) so
two processes that both judge a lock stale cannot delete each other's fresh lock.

Protocol (no backup push can overlap a ship, no two ships, no two scheduled backups):
  ship.py              acquire ship.lock (refuse if live) -> wait while backup.lock is live -> run -> release
  scheduled_backup.py  acquire backup.lock (skip if live) -> skip while ship.lock is live (checked before EACH
                       step, so a ship that starts during backup_local stops the push) -> release
Each side takes its own lock BEFORE looking at the other's, so one of them always sees the other.
"""
import os, sys, time

LIVE, STALE, NONE = "live", "stale", "none"
FRESH_S = 10        # a lock with no readable pid yet (between create and write) counts as live this long
GUARD_STALE_S = 30  # a takeover guard older than this was left by a process that died mid-takeover
SLACK_S = 2         # mtime / process creation time rounding

def _win_pid_alive(pid, since):
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    k32.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    k32.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (ctypes.POINTER(wintypes.FILETIME),) * 4
    k32.CloseHandle.argtypes = (wintypes.HANDLE,)
    h = k32.OpenProcess(0x1000, False, pid)            # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ctypes.get_last_error() == 5             # ERROR_ACCESS_DENIED: it exists; 87 (invalid parameter): no such pid
    try:
        code = wintypes.DWORD()
        if k32.GetExitCodeProcess(h, ctypes.byref(code)) and code.value != 259:   # 259 = STILL_ACTIVE
            return False                                 # exited; a handle somewhere keeps the pid reserved
        if since is not None:
            ft = [wintypes.FILETIME() for _ in range(4)]
            if k32.GetProcessTimes(h, *[ctypes.byref(f) for f in ft]):
                created = ((ft[0].dwHighDateTime << 32 | ft[0].dwLowDateTime) - 116444736000000000) / 1e7
                if created > since + SLACK_S:            # pid reused by a process younger than the lock
                    return False
        return True
    finally:
        k32.CloseHandle(h)

def pid_alive(pid, since=None):
    """True while process `pid` runs (and, with `since` = the lock's mtime, was started before the lock was written)."""
    if not pid or pid < 0: return False
    if sys.platform == "win32": return _win_pid_alive(pid, since)
    try: os.kill(pid, 0)
    except ProcessLookupError: return False
    except PermissionError: return True
    return True

def state(path):
    """(LIVE | STALE | NONE, holder pid or 0)."""
    try:
        st = os.stat(path)
        with open(path) as f: txt = f.read().strip()
    except FileNotFoundError: return NONE, 0
    except OSError: return LIVE, 0                       # exists but unreadable right now (sharing): assume held
    try: pid = int(txt.split()[0])
    except (ValueError, IndexError): pid = 0
    if not pid: return (LIVE if time.time() - st.st_mtime < FRESH_S else STALE), 0
    return (LIVE if pid_alive(pid, since=st.st_mtime) else STALE), pid

def live_pid(path):
    """The live holder's pid (-1: held, pid not readable yet), or 0 when the lock is free or stale."""
    s, pid = state(path)
    return (pid or -1) if s == LIVE else 0

def _remove_stale(path, pid):
    guard = path + ".takeover"
    try: fd = os.open(guard, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except (FileExistsError, PermissionError):
        try:
            if time.time() - os.stat(guard).st_mtime > GUARD_STALE_S: os.remove(guard)
        except OSError: pass
        time.sleep(0.05); return
    try:
        os.close(fd)
        if state(path) == (STALE, pid): os.remove(path)  # judged again under the guard: still the same stale lock
    except OSError: pass
    finally:
        try: os.remove(guard)
        except OSError: pass

def acquire(path, tries=20):
    """Take the lock for this process. True = taken; False = a live holder has it (see live_pid)."""
    d = os.path.dirname(path)
    if d: os.makedirs(d, exist_ok=True)
    for _ in range(tries):
        try: fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except (FileExistsError, PermissionError):      # PermissionError: Windows, the file is being deleted
            s, pid = state(path)
            if s == LIVE: return False
            if s == STALE: _remove_stale(path, pid)
            else: time.sleep(0.05)
            continue
        with os.fdopen(fd, "w") as f: f.write(str(os.getpid()))
        return True
    return False

def release(path):
    """Remove the lock if this process holds it (never someone else's)."""
    for _ in range(20):
        try:
            with open(path) as f:
                if f.read().strip().split()[:1] != [str(os.getpid())]: return
            os.remove(path); return
        except FileNotFoundError: return
        except (OSError, IndexError): time.sleep(0.05)   # a reader has it open (Windows sharing) - try again

def wait_free(path, timeout, poll=5.0, on_wait=None):
    """Wait while `path` is held live. True = free (or stale); False = still held after `timeout` seconds."""
    t0 = time.time(); told = False
    while True:
        pid = live_pid(path)
        if not pid: return True
        if time.time() - t0 >= timeout: return False
        if on_wait and not told: on_wait(pid); told = True
        time.sleep(poll)
