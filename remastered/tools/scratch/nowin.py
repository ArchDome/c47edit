"""A3 queue launcher that cannot open a window (not committed; written 12-27 under the stop, NOT RUN YET).

Why: a console program (python.exe, bash.exe, git, cargo, rustc, cmd, powershell) started by a parent that has NO
console gets a NEW console window of its own - visible, and it can take the focus from whatever the owner is playing.
Background shells may be such parents. A console that one process gets once is inherited by all its children, so the
cure is: give the whole queue ONE hidden console at the top, and everything under it reuses that one.

How:  run THIS file with pythonw.exe (GUI program: no console, no window for itself), and it starts the queue with
CREATE_NO_WINDOW (the child gets a console that has no window). Every child and grandchild that is started the normal
way (subprocess without flags, os.system, bash running python / git / cargo, cmd /c ...) attaches to that hidden
console instead of making a new one. Output goes to a log file (pythonw has no stdout).

usage (any shell):
  pythonw J:/GameDev/C47-wt/long-sleep/tools/test-results/nowin.py --log <file> [--cwd <dir>] [--done <file>] -- <cmd> [args...]
    <cmd> ending in .sh runs under Git's bash.exe; ending in .py runs under python.exe (the console one, next to pythonw);
    anything else is started as given.
  pythonw .../nowin.py --log <file> --selftest
    proof: a child and a grandchild each report whether they have a console window and whether it is visible
    (expected: "window 0 visible 0" for both).
  e.g. a queue:   pythonw .../nowin.py --log J:/.../g9e3/queue.log --cwd J:/GameDev/C47-wt/join-9e1-a3/tools -- C:/.../game9e3c.sh
       one test:  pythonw .../nowin.py --log x.log --cwd <wt>/tools -- J:/GameDev/C47-wt/long-sleep/tools/test-results/a3pc.py tests/test_x.py
The launcher waits for the child and ends with the child's exit code, so a background task that started it still
sees when the queue ends. It writes "nowin: exit <code>" as the log's last line and, with --done, that line into <file>.

Limits (what this does NOT cover):
  - a grandchild started with CREATE_NEW_CONSOLE (0x10) or DETACHED_PROCESS (0x8) still gets a console of its own.
    None of a3pc / worktree_setup / build_mod / build_plugins / headless / compile_menu does that today
    (headless starts hitman.exe, a GUI program, with flags 0x4 on the hidden desktop C47Tests).
  - GUI programs that show a window by themselves are not hidden (games go to the hidden desktop through headless).
  - the shell command that starts pythonw is outside this file (pythonw itself makes no console).
Python only from C:/Users/<owner>/AppData/Local/Python/bin (never py, never the WindowsApps alias). Nothing on C: but logs
you point there yourself: give --log under the worktree's tools/test-results.
"""
import ctypes, os, subprocess, sys, time

CREATE_NO_WINDOW = 0x08000000
STARTF_USESHOWWINDOW = 0x1
SW_HIDE = 0
BASH = r"C:\Program Files\Git\bin\bash.exe"
PYDIR = os.path.join(os.path.expanduser("~"), "AppData", "Local", "Python", "bin")
PYTHON = os.path.join(PYDIR, "python.exe")              # the console python, for children (pythonw only for this file)

def hidden_si():
    si = subprocess.STARTUPINFO()
    si.dwFlags |= STARTF_USESHOWWINDOW; si.wShowWindow = SW_HIDE   # belt and braces: even if a window appeared, hidden
    return si

def command(argv):
    first = argv[0]; low = first.lower()
    if low.endswith(".sh"): return [BASH, first] + argv[1:]
    if low.endswith(".py"): return [PYTHON, first] + argv[1:]
    return list(argv)

SELF_CODE = (
    "import ctypes, os, subprocess, sys\n"
    "k = ctypes.windll.kernel32; u = ctypes.windll.user32\n"
    "k.GetConsoleWindow.restype = ctypes.c_void_p\n"
    "h = k.GetConsoleWindow()\n"
    "print('%s pid %d window %d visible %d' % (sys.argv[1], os.getpid(), 1 if h else 0, 1 if h and u.IsWindowVisible(ctypes.c_void_p(h)) else 0), flush=True)\n"
    "if sys.argv[1] == 'child': subprocess.call([sys.executable, '-c', open(sys.argv[2]).read(), 'grandchild', sys.argv[2]])\n")

A3PC = r"J:\GameDev\C47-wt\long-sleep\tools\test-results\a3pc.py"

def wait_for_build(argv, f):
    """12-31: a waiting build needs a gap without test games. A clip or a game test started here waits while a build
    holds account 3's lock (a3pc.py --build-held: exit 1). At most 2 hours; no answer = go."""
    name = next((os.path.basename(x) for x in argv if x.lower().endswith(".py")), "")
    if not name.startswith(("clip_", "test_")) or any(w in name for w in ("static", "units", "parse")): return
    if not os.path.exists(A3PC): return
    told = False
    for _ in range(240):
        try: rc = subprocess.run([PYTHON, A3PC, "--build-held"], creationflags=CREATE_NO_WINDOW, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60).returncode
        except Exception: return
        if rc != 1: return
        if not told: f.write("nowin: %s waits, a build runs\n" % time.strftime("%H:%M:%S")); f.flush(); told = True
        time.sleep(30)

def main():
    a = sys.argv[1:]
    def opt(name):
        if name in a and a.index(name) < (a.index("--") if "--" in a else len(a)):
            i = a.index(name); v = a[i + 1]; del a[i:i + 2]; return v
        return None
    log = opt("--log"); cwd = opt("--cwd"); done = opt("--done")
    if not log: return 2                                 # pythonw: nowhere to say it; no log = refuse
    selftest = "--selftest" in a
    if selftest:
        code_file = os.path.join(os.path.dirname(os.path.abspath(log)), "nowin_selftest_code.py")
        open(code_file, "w").write(SELF_CODE)
        cmd = [PYTHON, "-c", SELF_CODE, "child", code_file]
    else:
        if "--" not in a or a.index("--") == len(a) - 1: return 2
        cmd = command(a[a.index("--") + 1:])
    env = dict(os.environ, C47_NOWIN="1")              # a queue can check it is under the hidden console
    env["PATH"] = PYDIR + os.pathsep + env.get("PATH", "")
    with open(log, "a", encoding="utf-8", errors="replace") as f:
        if not selftest: wait_for_build(cmd, f)
        f.write("nowin: %s start %s (cwd %s)\n" % (time.strftime("%H:%M:%S"), cmd, cwd or os.getcwd())); f.flush()
        try:
            p = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT,
                                 creationflags=CREATE_NO_WINDOW, startupinfo=hidden_si(), close_fds=True)
            rc = p.wait()
        except Exception as e:
            f.write("nowin: could not start: %r\n" % (e,)); rc = 3
        line = "nowin: %s exit %d\n" % (time.strftime("%H:%M:%S"), rc)
        f.write(line)
    if done:
        try: open(done, "w").write(line)
        except OSError: pass
    return rc

if __name__ == "__main__":
    sys.exit(main())
