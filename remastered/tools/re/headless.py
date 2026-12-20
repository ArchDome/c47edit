"""Headless runs of Hitman: Codename 47 for testing: no visible window, no focus stealing, no mouse/cursor
grabbing, several instances at once, control through the game's own console.

    from headless import Game
    g = Game("C1_4", cmds=["god 1"])          # starts, returns once the level is running (~5 s)
    g.cmd("ip_timemultiplier 4")             # any console command (ZSysCom::AddCmdText)
    g.shot("out.png")                        # screenshot of the off-screen window
    g.close()                                # "exit" console command

python headless.py C1_4 [--secs 20] [--cmd "god 1"] [--shot out.png] [--visible]

How it works (details in tools/re/HEADLESS.md):
  - hitman.exe takes "@file.ini" on its command line: every run gets its own ini (DefaultScene, ConsoleCmd, window
    mode); Hitman.ini is never edited.
  - single-instance mutex "Hitboy": the GetLastError()==ERROR_ALREADY_EXISTS branch in WinMain is NOPed in memory
    while the process is created suspended -> parallel runs.
  - System.dll's frame function skips frames while its window has no focus (flag sysinterface+0x3991); that branch
    is patched in memory as soon as System.dll is mapped -> the game runs in the background.
  - the render DLL's SetForegroundWindow / SetFocus / SetCapture / ClipCursor / SetCursorPos / ShowCursor imports
    are pointed at do-nothing stubs and ShowWindow at a wrapper that never activates -> no focus or mouse grabbing.
  - the window is moved off-screen; PrintWindow still captures it.
  - no sound by default (sound=True to keep it): with Sound.dll, 3+ instances starting or running together crash
    with access violations; without it 6 started together in 5.5 s and ran stably.
"""
import ctypes, os, shutil, struct, sys, time, uuid
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, HERE)
from mem import Proc
import inject

GAME = os.environ.get("C47_GAME", os.path.join(C47, "build", "Hitman Codename 47 TEST"))
RUNS = os.path.join(HERE, "headless_runs")
# test games stay DPI-unaware (c47gfx skips its SetProcessDpiAwarenessContext): the menu cursor walk below is
# calibrated on an unaware game, and on a scaled desktop an aware one missed every menu click. Games inherit this
# process's environment; tests/test_dpi_aware.py removes it.
os.environ.setdefault("C47GFX_NO_DPI", "1")
# c47gfx gates the renderer's focus / cursor calls and drops input while the game is not the foreground window
# (plugins/c47gfx/src/focus.rs); a test game on the hidden desktop never is, so it is told to assume it is in front.
# tests/test_focus_grab.py and test_run_background.py remove it. RR_NO_FOCUS_PATCH=1: leave System.dll's frame
# function alone (FOCUS_PATCH below) - test_run_background.py checks c47gfx's own RunInBackground patch.
os.environ.setdefault("C47GFX_ASSUME_FOCUS", "1")
k32 = ctypes.windll.kernel32; u32 = ctypes.windll.user32
k32.VirtualProtectEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
try: u32.SetProcessDPIAware()
except Exception: pass
# No crash / error dialogs on the owner's desktop (owner 2026-12-19: nothing may pop up while they play): a test game
# that crashes would otherwise get Windows' "stopped working" box on the interactive desktop. The error mode is
# inherited by CreateProcess children (no CREATE_DEFAULT_ERROR_MODE here): SEM_FAILCRITICALERRORS 0x1 |
# SEM_NOGPFAULTERRORBOX 0x2 | SEM_NOOPENFILEERRORBOX 0x8000. Crashes still reach c47's crash catcher and its log.
try: k32.SetErrorMode(k32.GetErrorMode() | 0x8003) if hasattr(k32, "GetErrorMode") else k32.SetErrorMode(0x8003)
except Exception: pass
# C47_LOW_PRIO=1: this process and the test games it starts (the priority class is inherited) run below normal, so a
# game the owner is playing keeps the CPU. Off by default: timing-sensitive tests (suspicion rise times) may slow.
if os.environ.get("C47_LOW_PRIO") == "1":
    try: k32.SetPriorityClass(k32.GetCurrentProcess(), 0x4000)     # BELOW_NORMAL_PRIORITY_CLASS
    except Exception: pass

def _dpi_thread():
    """Make THIS thread system-DPI-aware, whatever the process's mode, and return Python's awareness (0 unaware,
    1 system, 2 per monitor) as the thread now sees it. The menu cursor walk (MENU_SCALE, window centre from
    GetClientRect) is calibrated in an aware process: the DPI-unaware game is virtualised on the owner's 125 %
    desktop, so an aware caller sees its 640x480 client as 800x600. A process whose DPI mode was set before this
    import (SetProcessDPIAware then does nothing) saw 640x480 and landed every menu click 1.25x off (A2 2026-12-12,
    tools/scratch/probe_menu_scale.py). Called at import and by Game() - the thread that drives a game."""
    try:
        u32.GetThreadDpiAwarenessContext.restype = ctypes.c_void_p
        u32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p
        u32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-2))        # DPI_AWARENESS_CONTEXT_SYSTEM_AWARE
        return u32.GetAwarenessFromDpiAwarenessContext(ctypes.c_void_p(u32.GetThreadDpiAwarenessContext()))
    except Exception: return -1
if _dpi_thread() not in (1, -1):
    print("headless: WARNING this thread is not system-DPI-aware: menu clicks may land off", file=sys.stderr, flush=True)

MUTEX_PATCH = (0x401062, bytes.fromhex("0f846e010000"), bytes(6) .replace(bytes(1), b"\x90"))   # je -> 6 nops
MUTEX_NAME = 0x4070f4                    # hitman.exe "Hitboy" (CreateMutexA name): renamed per test game
FOCUS_PATCH = (0x0ffae12e - 0x0ffa0000, bytes.fromhex("7529"), bytes.fromhex("eb29"))         # jne -> jmp
# Engine RNG: ZSysInterface vtable[0xf4] is an LCG (state * 69069 + 1, returns (state >> 8) & 0x7fff) on the dword
# at sysinterface+0x3a37. Every frame System.dll 0xffb17bb reseeds it (vtable[0xf0]) from vtable[0x128](file, line), a
# millisecond clock. SEED_PATCH replaces those 16 bytes (push 0x998; push file; call [edx+0x128]) with
# "mov eax, [ecx+0x37c9]" + 10 NOPs: the seed becomes the high dword of game time (changes every frame), so with the
# virtual clock from the first frame the random numbers are a pure function of game time -> repeatable runs.
SEED_PATCH = (0x0ffb17bb - 0x0ffa0000, bytes.fromhex("68980900006868a2fd0fff9228010000"),
              bytes.fromhex("8b81c9370000") + b"\x90" * 10)
RNG_STATE = 0x3a37

# stdcall stubs for the render DLL's focus / cursor imports
STUB_CODE = {
    "SetForegroundWindow": bytes.fromhex("b801000000c20400"),     # mov eax,1; ret 4
    "SetFocus":            bytes.fromhex("31c0c20400"),           # xor eax,eax; ret 4
    "SetCapture":          bytes.fromhex("31c0c20400"),
    "ClipCursor":          bytes.fromhex("b801000000c20400"),
    "SetCursorPos":        bytes.fromhex("b801000000c20800"),     # 2 args
    "ShowCursor":          bytes.fromhex("31c0c20400"),
}
# ShowWindow wrapper: if nCmdShow != SW_HIDE use SW_SHOWNOACTIVATE (4), then jump to the real ShowWindow
#   mov eax,[esp+8]; test eax,eax; jz +8; mov dword [esp+8],4; push real; ret
SHOWWINDOW_PRE = bytes.fromhex("8b44240885c07408c744240804000000")
RENDER_FILES = {"renderopengl.dll": "RenderOpenGL.dll", "renderd3d.dll": "RenderD3D.dll", "render3dfx.dll": "Render3DFX.dll"}
# DLLs in the game folder that also move / clip the REAL cursor (DDrawCompat's ddraw.dll, loaded by RenderD3D): their
# SetCursorPos / ClipCursor / SetCapture / ShowCursor / focus imports get the same stubs, else one game in gameplay
# warps the shared system cursor and another game's menu or laptop misses its clicks
CURSOR_FILES = {"ddraw.dll": "ddraw.dll", "system.dll": "system.dll"}
# (not dsound.dll, the ASI loader: redirecting any of its imports crashes it - its SetForegroundWindow, which made
# every real-loader test game the foreground window, is handled by _neuter_user32 instead)
CURSOR_ONLY = {}
# ... and nothing may move the window back on screen or activate it (the owner's mouse got grabbed by test games
# that "popped up"): every module's SetWindowPos gets SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE added to its flags,
# MoveWindow keeps the window at the off-screen position (size changes still apply)
#   or dword [esp+0x1c], 0x16 ; push real ; ret
SETWINDOWPOS_PRE = bytes.fromhex("814c241c16000000")
#   mov dword [esp+8], X ; mov dword [esp+0xc], Y ; push real ; ret
# CreateWindowExA: + WS_EX_NOACTIVATE (0x08000000) so the new game window never takes the foreground when it appears
#   or dword [esp+4], 0x08000000 ; push real ; ret
CREATEWINDOW_PRE = bytes.fromhex("814c240400000008")
def movewindow_pre(x, y): return b"\xc7\x44\x24\x08" + struct.pack("<i", x) + b"\xc7\x44\x24\x0c" + struct.pack("<i", y)

_PROFILE_RVA = None
def profile_name_rva():
    """RVA of the "Hitman.sav" file name string in HitmanDlc.dlc (the player profile, opened relative to the game dir)."""
    global _PROFILE_RVA
    if _PROFILE_RVA is None:
        import pefile
        d = open(os.path.join(GAME, "HitmanDlc.dlc"), "rb").read()
        off = d.index(b"\0Hitman.sav\0") + 1
        assert d.count(b"\0Hitman.sav\0") == 1
        pe = pefile.PE(data=d, fast_load=True); _PROFILE_RVA = pe.get_rva_from_offset(off); pe.close()
    return _PROFILE_RVA

class _JOB_LIMITS(ctypes.Structure):          # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD),
                ("IoCounters", ctypes.c_uint64 * 6), ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t)]

_JOB = None
def _kill_with_us(hproc):
    """Put a game process into a job that Windows kills when this Python process ends (any way: crash, timeout,
    Ctrl+C), so no stray hitman.exe keeps the test install's DLLs locked."""
    global _JOB
    if _JOB is None:
        k32.CreateJobObjectW.restype = wintypes.HANDLE
        job = k32.CreateJobObjectW(None, None)
        info = _JOB_LIMITS(); info.LimitFlags = 0x2000              # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not job or not k32.SetInformationJobObject(wintypes.HANDLE(job), 9, ctypes.byref(info), ctypes.sizeof(info)):
            _JOB = 0; return False
        _JOB = job
    return bool(_JOB) and bool(k32.AssignProcessToJobObject(wintypes.HANDLE(_JOB), wintypes.HANDLE(hproc)))

class STARTUPINFO(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("lpReserved", wintypes.LPWSTR), ("lpDesktop", wintypes.LPWSTR),
                ("lpTitle", wintypes.LPWSTR), ("dwX", wintypes.DWORD), ("dwY", wintypes.DWORD), ("dwXSize", wintypes.DWORD),
                ("dwYSize", wintypes.DWORD), ("dwXCountChars", wintypes.DWORD), ("dwYCountChars", wintypes.DWORD),
                ("dwFillAttribute", wintypes.DWORD), ("dwFlags", wintypes.DWORD), ("wShowWindow", wintypes.WORD),
                ("cbReserved2", wintypes.WORD), ("lpReserved2", ctypes.c_void_p), ("hStdInput", wintypes.HANDLE),
                ("hStdOutput", wintypes.HANDLE), ("hStdError", wintypes.HANDLE)]
class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [("hProcess", wintypes.HANDLE), ("hThread", wintypes.HANDLE), ("dwProcessId", wintypes.DWORD), ("dwThreadId", wintypes.DWORD)]

def level_rel(name):
    if name.lower().endswith(".zip"): return name.replace("/", "\\")
    import glob
    hits = glob.glob(os.path.join(GAME, "C*_*", name + ".zip"))
    if not hits: raise SystemExit("no level " + name)
    return os.path.relpath(hits[0], GAME)

def base_ini():
    """Hitman.ini of the game folder without the per-run keys."""
    drop = ("defaultscene", "consolecmd", "resolution", "window", "startupperpos")
    return [l for l in open(os.path.join(GAME, "Hitman.ini"), encoding="latin-1").read().splitlines()
            if not l.strip().lower().startswith(drop)]

def private_level(chapter):
    """(absolute path, game-relative path) for a private test copy of a level, e.g. private_level("C1_HongKong").
    The engine loads a level zip under any file name, so parallel tests never share a file. Delete it afterwards.
    Copies a crashed run left behind are swept here once they are 12 hours old (an open one - a game still running
    on it - cannot be deleted on Windows and is kept)."""
    import glob, time
    for old in glob.glob(os.path.join(GAME, chapter, "rrtest_*.zip")):
        try:
            if time.time() - os.path.getmtime(old) > 12 * 3600: os.remove(old)
        except OSError: pass
    rel = os.path.join(chapter, "rrtest_%s.zip" % uuid.uuid4().hex[:8])
    return os.path.join(GAME, rel), rel

def cached_level(chapter, build, key, depends=()):
    """Private test copy like private_level(), built by build(path) only when needed: the result is cached in
    re/headless_runs/cache/ under a hash of `key` (anything describing the build, e.g. its arguments) and the size +
    mtime of every file in `depends` (the source level zip, the builder scripts). Returns (path, rel) of a fresh
    private copy - delete it afterwards like private_level()'s."""
    import hashlib
    h = hashlib.sha1(repr(key).encode())
    for f in depends:
        st = os.stat(f); h.update(("%s|%d|%d" % (os.path.abspath(f), st.st_size, int(st.st_mtime))).encode())
    cache = os.path.join(RUNS, "cache"); os.makedirs(cache, exist_ok=True)
    cpath = os.path.join(cache, h.hexdigest()[:16] + ".zip")
    path, rel = private_level(chapter)
    if not os.path.exists(cpath):
        tmp = cpath + ".%s.tmp" % uuid.uuid4().hex[:6]
        build(tmp)
        try: os.replace(tmp, cpath)
        except PermissionError:
            # another test built the same key meanwhile and the game it started has the cache file open: theirs is
            # identical (same key) - use it (2026-11-30, test_garrote_camera vs test_garrote_action in one run)
            if not os.path.exists(cpath): raise
            try: os.remove(tmp)
            except OSError: pass
    shutil.copy2(cpath, path)
    return path, rel

def load_strings():
    """{resource path (lower case): text} from the game's Setup/locale.zip resources.xml."""
    import re, zipfile
    x = zipfile.ZipFile(os.path.join(GAME, "Setup", "locale.zip")).read("resources.xml").decode("latin-1")
    stack, out = [], {}
    for m in re.finditer(r'<folder id="([^"]*)">|</folder>|<resource id="([^"]*)">\s*<string>([^<]*)</string>', x):
        if m.group(1) is not None: stack.append(m.group(1))
        elif m.group(0) == "</folder>": stack and stack.pop()
        else: out["/".join(stack + [m.group(2)]).lower()] = m.group(3)
    return out

TEST_DESKTOP = "C47Tests"
_desk_handle = None
def _interactive_winsta():
    """True when this process runs in the interactive window station (WinSta0, someone's screen)."""
    u32.GetProcessWindowStation.restype = wintypes.HANDLE
    h = u32.GetProcessWindowStation(); buf = ctypes.create_unicode_buffer(256); n = wintypes.DWORD()
    if not h or not u32.GetUserObjectInformationW(wintypes.HANDLE(h), 2, buf, ctypes.sizeof(buf), ctypes.byref(n)):
        return True                                      # unknown: keep the hidden desktop (the safe side here)
    return buf.value.lower() == "winsta0"

def test_desktop():
    """Handle of the hidden desktop the test games run on (created once per Python process; None = env C47_DESKTOP=0).
    Windows on another desktop can never take the owner's foreground, keystrokes or mouse - a game started from the
    app the owner is typing in may otherwise grab focus when its window first shows (2026-11-30)."""
    global _desk_handle
    if os.environ.get("C47_DESKTOP", "1") == "0": return None
    if _desk_handle is None and not _interactive_winsta():
        # over SSH (the laptop runner, 2026-11-30) we already run in a non-interactive window station nobody sees, and
        # a desktop created there gets the small non-interactive desktop heap (SharedSection 3rd value, 768 KB): the
        # 2nd game of test_lockstep exited during startup every time. The station's own desktop runs both fine.
        _desk_handle = 0
    if _desk_handle is None:
        u32.OpenDesktopW.restype = wintypes.HANDLE; u32.CreateDesktopW.restype = wintypes.HANDLE
        h = u32.OpenDesktopW(TEST_DESKTOP, 0, False, 0x10000000) or u32.CreateDesktopW(TEST_DESKTOP, None, None, 0, 0x10000000, None)
        _desk_handle = h or 0
    return _desk_handle or None

def windows_of(pid, desk=None):
    found = []; p = wintypes.DWORD()
    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def cb(h, l):
        u32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid:
            cls = ctypes.create_unicode_buffer(64); u32.GetClassNameW(h, cls, 64); found.append((h, cls.value))
        return True
    if desk: u32.EnumDesktopWindows(wintypes.HANDLE(desk), cb, 0)
    else: u32.EnumWindows(cb, 0)
    return found

class COPYDATASTRUCT(ctypes.Structure):
    _fields_ = [("dwData", ctypes.c_size_t), ("cbData", wintypes.DWORD), ("lpData", ctypes.c_void_p)]

WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
u32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
u32.DefWindowProcW.restype = ctypes.c_ssize_t

class LogListener:
    """Hidden message-only window in its own thread that collects WM_COPYDATA strings into a list."""
    _class_done = False
    def __init__(self, sink, desk=None):
        import threading
        self.sink = sink; self.hwnd = None; ready = threading.Event()
        def proc(h, msg, wp, lp):
            if msg == 0x004A:                                            # WM_COPYDATA
                cds = COPYDATASTRUCT.from_address(lp)
                self.sink.append(ctypes.string_at(cds.lpData, cds.cbData).split(b"\0")[0].decode("latin-1").rstrip())
                return 1
            return u32.DefWindowProcW(h, msg, wp, lp)
        self._proc = WNDPROC(proc)
        def run():
            class WNDCLASS(ctypes.Structure):
                _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                            ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON),
                            ("hCursor", ctypes.c_void_p), ("hbrBackground", wintypes.HBRUSH), ("lpszMenuName", wintypes.LPCWSTR),
                            ("lpszClassName", wintypes.LPCWSTR)]
            if desk: u32.SetThreadDesktop(wintypes.HANDLE(desk))          # the game's desktop: messages stay on one desktop
            name = "C47HeadlessLog_%d" % id(self)
            wc = WNDCLASS(); wc.lpfnWndProc = self._proc; wc.lpszClassName = name
            # real handle types: with ctypes' default int restype a python.exe mapped above 4 GB (Python 3.15 x64,
            # 2026-12-07) gave a truncated, negative hInstance, and CreateWindowExW (no argtypes) then raised
            # "argument 11: OverflowError" -> no listener window -> every capture_log test failed
            k32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]; k32.GetModuleHandleW.restype = wintypes.HMODULE
            u32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
                                            ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND,
                                            wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
            wc.hInstance = k32.GetModuleHandleW(None)
            u32.RegisterClassW(ctypes.byref(wc))
            u32.CreateWindowExW.restype = wintypes.HWND
            self.hwnd = u32.CreateWindowExW(0, name, name, 0, 0, 0, 0, 0, wintypes.HWND(-3), None, wc.hInstance, None)  # HWND_MESSAGE
            ready.set()
            msg = wintypes.MSG()
            while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                u32.TranslateMessage(ctypes.byref(msg)); u32.DispatchMessageW(ctypes.byref(msg))
        self.thread = threading.Thread(target=run, daemon=True); self.thread.start(); ready.wait(5)

class _Slots:
    """Machine-wide limit on headless games, shared by every process and git worktree (several agents test at once):
    a named semaphore with SLOTS places (env C47_SLOTS, default 4). A test whose main module says RUN_ALONE = True
    (menus, laptop, wall-clock timing) takes ALL places, so it really runs alone. A named mutex in front makes
    waiting exclusive runs go first instead of starving. Waits until its places are free (no
    give-up; C47_SLOT_WAIT=N caps the wait at N seconds, then it runs anyway with a warning). Places are given back in Game.close() and at interpreter exit."""
    # 2026-11-30: was ONE counting semaphore - a test process killed by run_all's timeout never gave its places back,
    # so the places leaked until every process holding the semaphore exited and all later tests (other sessions'
    # too) waited 600 s each. Now one named MUTEX per place: Windows hands a dead holder's mutex to the next waiter
    # ("abandoned"), so a killed test can't leak. (Mutexes belong to a thread: a Game is created and closed on the same
    # thread - true for the tests and soak's worker threads.)
    N = int(os.environ.get("C47_SLOTS", "4"))
    _slots = None; _gate = None
    held = 0
    _owned = []                                   # mutex handles this process holds (one per place)
    _classes = {}                                 # RUN_ALONE class gates held by this process ("timing": handle)

    @classmethod
    def _handles(cls):
        if cls._slots is None:
            k32.CreateMutexW.restype = wintypes.HANDLE
            cls._slots = [k32.CreateMutexW(None, False, "Local\\C47HeadlessPlace%d" % i) for i in range(cls.N)]
            cls._gate = k32.CreateMutexW(None, False, "Local\\C47HeadlessGate2")
            import atexit; atexit.register(cls.release_all)
        return cls._slots, cls._gate

    @classmethod
    def acquire(cls):
        if os.environ.get("C47_NO_SLOTS"): return 0
        # A ship holds tools/test-results/ship.lock in the main checkout: every game test from ANY session or account
        # waits for it (2026-12-03: account 2's tests overlapped a ship twice and made its results flaky). The ship's own
        # tests carry C47_SHIP_RUN=1 (ship.py sets it); C47_IGNORE_SHIP_LOCK=1 skips the wait.
        lock = os.environ.get("C47_SHIP_LOCK", "J:/GameDev/C47/tools/test-results/ship.lock")
        if os.path.exists(lock) and not os.environ.get("C47_SHIP_RUN") and not os.environ.get("C47_IGNORE_SHIP_LOCK"):
            t_lock = time.time()
            print("headless: a ship is running (ship.lock): waiting for it to finish", file=sys.stderr, flush=True)
            while os.path.exists(lock) and time.time() - t_lock < float(os.environ.get("C47_SHIP_WAIT", "10800")):
                time.sleep(20)
        main = sys.modules.get("__main__")
        mode = getattr(main, "RUN_ALONE", False)
        # RUN_ALONE = "timing" (wall-clock plugin logic, no menu / mouse / screenshots): with C47_GATES=1 it takes ONE
        # slot plus a machine-wide "timing" gate, so it only excludes other timing tests and runs beside the normal
        # ones; without C47_GATES it is RUN_ALONE = True (all slots) - the default until the gate is benchmarked
        # (tasks/notes/ship-speed.md)
        klass = mode if isinstance(mode, str) and os.environ.get("C47_GATES") == "1" else None
        want = cls.N if mode and not klass else 1
        if want == cls.N and cls.held >= cls.N: return 0                  # already alone (a second game in the same run)
        slots, gate = cls._handles()
        # No give-up by default (2026-12-12): after 600 s a waiter used to run anyway, BESIDE the holder - two menu
        # games at once, spoiled runs on both sides. Now it waits for its places (a dead holder's places come free
        # by themselves, see above), saying so every minute. C47_SLOT_WAIT=N restores a cap of N seconds.
        cap = os.environ.get("C47_SLOT_WAIT")
        deadline = time.time() + float(cap) if cap else float("inf")
        t0 = time.time(); got = []; said = [t0]
        def waited(what):
            if time.time() - said[0] >= 60:
                said[0] = time.time()
                print("headless: still waiting for %s (%.0f s; another session's game holds it)" % (what, time.time() - t0), file=sys.stderr, flush=True)
        def wait_on(h, what):                     # a mutex, in slices of <= 60 s (abandoned = ours too)
            while time.time() < deadline:
                if k32.WaitForSingleObject(h, int(min(deadline - time.time(), 60) * 1000)) in (0, 0x80): return True
                waited(what)
            return False
        if klass and klass not in cls._classes:
            h = k32.CreateMutexW(None, False, "Local\\C47HeadlessClass_" + klass)
            if wait_on(h, "the %s gate" % klass):
                cls._classes[klass] = h                  # held for the whole test run (given back at exit)
            else: print("headless: waited for the %s gate - running anyway" % klass, file=sys.stderr)
        # the gate makes a waiting exclusive (RUN_ALONE) run go first instead of starving; 0x80 = abandoned = ours
        gated = wait_on(gate, "the slot gate")
        while len(got) < want and time.time() < deadline:
            for h in slots:
                if h in got or h in cls._owned: continue
                if k32.WaitForSingleObject(h, 0) in (0, 0x80):          # free, or its holder died
                    got.append(h)
                    if len(got) >= want: break
            if len(got) < want: time.sleep(0.2); waited("%d game slot(s)" % want)
        if gated: k32.ReleaseMutex(gate)
        if len(got) < want: print("headless: waited %.0f s for %d game slot(s), got %d - running anyway" % (time.time() - t0, want, len(got)), file=sys.stderr)
        elif time.time() - t0 > 5: print("headless: waited %.0f s for a game slot" % (time.time() - t0), file=sys.stderr)
        cls._owned += got; cls.held += len(got)
        return list(got)                          # the Game gives back exactly these (on its own thread)

    @classmethod
    def release(cls, handles):
        # only the handles this game took: a mutex can only be released by the thread that owns it - releasing "the
        # last one taken" released ANOTHER thread's slot in multi-threaded runs (compile_check, smoke, soak), failed,
        # and leaked this one (2026-11-30: suite tests starved for slots, 900 s timeouts)
        for h in (handles or []):
            if h in cls._owned:
                k32.ReleaseMutex(h); cls._owned.remove(h); cls.held = max(0, cls.held - 1)

    @classmethod
    def release_all(cls):
        for h in list(cls._owned):                # at exit (main thread); other threads' slots die with the process
            if k32.ReleaseMutex(h): cls._owned.remove(h); cls.held = max(0, cls.held - 1)
        for k, h in list(cls._classes.items()):   # class gates: held per process, freed at exit (or by its death)
            if k32.ReleaseMutex(h): del cls._classes[k]

def ini_set(text, section, values):
    """ini text with `values` {key: value} set in [section] (existing keys replaced in place, missing ones added at
    the section's end; the section is appended if absent). Comments and everything else stay as they are."""
    out, cur, left = [], None, dict(values)
    def flush():
        if cur is not None and cur.lower() == section.lower():
            out.extend("%s=%s" % kv for kv in left.items()); left.clear()
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            flush(); cur = s[1:-1]
        elif cur is not None and cur.lower() == section.lower() and "=" in s and not s.startswith(";"):
            k = s.split("=", 1)[0].strip()
            hit = [kk for kk in left if kk.lower() == k.lower()]
            if hit: line = "%s=%s" % (k, left.pop(hit[0]))
        out.append(line)
    flush()
    if left: out += ["[%s]" % section] + ["%s=%s" % kv for kv in left.items()]
    return "\n".join(out) + "\n"

def shadowed_scripts(plugins):
    """Names (lower case) of the install's scripts\\*.asi that a test loads its own copy of (another path)."""
    sd = os.path.normcase(os.path.abspath(os.path.join(GAME, "scripts")))
    return {os.path.basename(p).lower() for p in plugins
            if os.path.normcase(os.path.dirname(os.path.abspath(p))) != sd
            and os.path.exists(os.path.join(sd, os.path.basename(p)))}

def skip_scripts_asi(pid, base, names):
    """LOAD_DLL callback: if the module at `base` is the install's scripts\\<name> for a name in `names`, make its
    DllMain a no-op (mov eax,1; ret 12) before it runs: it stays mapped but never starts, the test's copy is the
    only one."""
    buf = ctypes.create_unicode_buffer(520)
    h = k32.OpenProcess(0x0410, False, pid)                  # QUERY_INFORMATION | VM_READ
    try:
        if not h or not ctypes.WinDLL("psapi").GetMappedFileNameW(h, ctypes.c_void_p(base), buf, 520): return
    finally:
        if h: k32.CloseHandle(h)
    path = buf.value.lower().replace("/", "\\")
    if "\\scripts\\" not in path or path.rsplit("\\", 1)[-1] not in names: return
    gd = os.path.normcase(os.path.abspath(GAME)).rstrip("\\")
    if not path.endswith(gd[2:].lower() + "\\scripts\\" + path.rsplit("\\", 1)[-1]): return   # (device path: no drive)
    pp = Proc(pid)
    nt = base + struct.unpack("<I", pp.read(base + 0x3c, 4))[0]
    entry = base + struct.unpack("<I", pp.read(nt + 0x28, 4))[0]
    pp.write(entry, b"\xb8\x01\x00\x00\x00\xc2\x0c\x00")

class Game:
    def __init__(self, level, cmds=(), visible=False, res="640x480", pos=(-4000, -4000), extra_ini=(), timeout=90, sound=False,
                 text=False, plugins=(), deterministic=None, lock=False, drop_ini=(), patches=(), crash=None, crash_hook=None, crash_bp=None, keep=False,
                 own_profile=False, unique_class=False):
        """keep=True: the game may outlive this Python process (otherwise it is killed with it, via a job object).
        text=True: install the shown-text hook (capture_text) as soon as Locale.dll loads, so nothing is missed.
        plugins: DLL paths (e.g. our Rust .asi builds) loaded with LoadLibraryA as soon as System.dll is mapped, i.e.
        before the renderer and the level - like the ASI loader does for a normal install.
        deterministic=dt (e.g. 1/30): virtual clock from the first frame + random numbers seeded from game time
        (SEED_PATCH), so a run depends only on game time and input, not on frame rate or wall clock."""
        # C47_WIDE=1: every game like the owner's setup - the widescreen fix (private copy of mod/setup/scripts
        # h1w.asi + h47.ini, loaded first) at 1280x720 - unless the test already loads h1w or the real ASI loader
        if os.environ.get("C47_WIDE") == "1" and not sound and not any("h1w" in os.path.basename(p).lower() for p in plugins):
            import shutil as _sh
            d = os.path.join(RUNS, "wide_" + uuid.uuid4().hex[:6]); os.makedirs(d, exist_ok=True)
            src = os.path.join(os.path.dirname(os.path.dirname(HERE)), "mod", "setup", "scripts")
            for n in ("h1w.asi", "h47.ini"): _sh.copy2(os.path.join(src, n), d)
            plugins = [os.path.join(d, "h1w.asi")] + list(plugins)
            if res == "640x480": res = "1280x720"
        self.dpi_py = _dpi_thread()               # this thread drives the game: aware, like the cursor maths expects
        self._slots = _Slots.acquire()            # machine-wide game slot(s) - see _Slots
        try: self._init(level, cmds, visible, res, pos, extra_ini, timeout, sound, text, plugins, deterministic, lock,
                        drop_ini, patches, crash, crash_hook, crash_bp, keep, own_profile, unique_class)
        except BaseException:
            _Slots.release(self._slots); self._slots = 0
            raise

    def _init(self, level, cmds, visible, res, pos, extra_ini, timeout, sound, text, plugins, deterministic, lock,
              drop_ini, patches, crash, crash_hook, crash_bp, keep, own_profile, unique_class):
        self.want_text = text; self._text = None; self.plugins = list(plugins); self.plugin_handles = {}
        self.patches = [(m.lower(), rva, data) for m, rva, data in patches]   # applied when each module maps
        self.profile = None
        if own_profile:                  # a private copy of the profile: the game rewrites Hitman.sav when it leaves a
            self.profile = "rr%s.sav" % uuid.uuid4().hex[:4]          # laptop, so parallel menu games would race on it
            src = os.path.join(GAME, "Hitman.sav")
            if os.path.exists(src): shutil.copy2(src, os.path.join(GAME, self.profile))
            self.patches.append(("hitmandlc.dlc", profile_name_rva(), self.profile.encode()))   # same length (10)
        self.lock = lock                          # lock=True: lockstep from the first frame (implies deterministic)
        self.deterministic = deterministic or (1.0 / 30 if lock else None)
        os.makedirs(RUNS, exist_ok=True)
        self.id = uuid.uuid4().hex[:8]; self.ini = os.path.join(RUNS, "run_%s.ini" % self.id)
        lines = [l for l in base_ini() if sound or not l.strip().lower().startswith("sounddll")]
        lines = [l for l in lines if not any(l.strip().lower().startswith(k.lower()) for k in drop_ini)]
        lines += ["Window", "Resolution " + res] + (["DefaultScene " + level_rel(level)] if level else [])   # None = menu
        lines += ["ConsoleCmd " + c for c in cmds] + list(extra_ini)
        open(self.ini, "w", encoding="latin-1", newline="\r\n").write("\n".join(lines) + "\n")
        self.visible = visible; self.pos = pos; self.hwnd = None
        si = STARTUPINFO(); si.cb = ctypes.sizeof(si); si.dwFlags = 1; si.wShowWindow = 4   # SW_SHOWNOACTIVATE
        self.desk = None if visible else test_desktop()
        if self.desk: si.lpDesktop = "WinSta0\\" + TEST_DESKTOP     # hidden desktop: can't touch the owner's focus
        pi = PROCESS_INFORMATION()
        cmdline = ctypes.create_unicode_buffer('"%s" @%s' % (os.path.join(GAME, "hitman.exe"), self.ini))
        if not k32.CreateProcessW(None, cmdline, None, None, False, 0x4, None, GAME, ctypes.byref(si), ctypes.byref(pi)):
            raise OSError("CreateProcess failed %d" % k32.GetLastError())
        self.pid = pi.dwProcessId; self.hproc = pi.hProcess; self._iat_done = set()
        if not keep: _kill_with_us(self.hproc)
        self.p = Proc(self.pid)
        if True:                                         # the owner must not hear test games, whatever the ini says (dsoal / plugin audio too): mute exactly this pid's audio session (muteaudio.py)
            try:
                import muteaudio; muteaudio.start_muter(self.pid, self.hproc)
            except Exception: pass
        if os.environ.get("C47_REBASE_DLC") == "1":    # HitmanDlc loads elsewhere (players' games often rebase it:
            k32.VirtualAllocEx.restype = ctypes.c_void_p   # tests/test_rebased_hooks.py) - reserve its preferred base
            k32.VirtualAllocEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
            k32.VirtualAllocEx(self.p.h, 0x0fcc0000, 0x10000, 0x2000, 0x01)
        addr, old, new = MUTEX_PATCH
        if self.p.read(addr, len(old)) == old: self.p.write(addr, new)
        # ...and its OWN mutex name: hitman.exe starts with CreateMutexA("Hitboy") and silently exits when it already
        # exists - so while any test game ran, the owner's real game closed without a message (2026-11-30)
        if self.p.read(MUTEX_NAME, 7) == b"Hitboy\0": self.p.write(MUTEX_NAME, ("T" + uuid.uuid4().hex[:5]).encode())
        self.remote = inject.Remote(self.p)
        self.stubs = {n: self.remote.alloc(c) for n, c in STUB_CODE.items()}
        loads = []                               # LOAD_DLL callbacks (pid, base): the module is mapped, none of it ran
        if unique_class:                         # system.dll window class "ZSystemClass" + sprintf("%3d", 0) is the same in
            tag = uuid.uuid4().hex[:3].encode()  # every game; start-scene commands find it by name -> per-run suffix,
            def tag_class(pid, base, tag=tag):   # written while system.dll is mapped but has not run (LOAD_DLL event)
                pp = Proc(pid)
                if pp.read(base + 0x3aa70, 4) == b"%3d\0": pp.write(base + 0x3aa70, tag)
            loads.append(tag_class)
            if crash is None: crash = []
        shadowed = shadowed_scripts(plugins) if sound else set()
        if shadowed:                             # sound=True brings the ASI loader, which loads the install's scripts\*.asi
            loads.append(lambda pid, base: skip_scripts_asi(pid, base, shadowed))   # FIRST: a test's own copy (own
            if crash is None: crash = []         # ini) then found the game patched and stayed off (test_drop_sound)
        on_load = (lambda pid, base: [f(pid, base) for f in loads]) if loads else None
        # C47_CRASHLOG=1 (run_all sets it): every game gets the crash catcher, and close() prints where a game that
        # died crashed (module + offset) - otherwise a test only says "read failed" when its game is gone
        # (unique_class already attached the catcher with an empty list: report through it too - menu-route tests
        # like test_shop_buy lost their game with no report, 2026-11-30)
        # A test whose main module says NO_CRASHLOG = True runs without the catcher even under run_all: the attached debugger
        # changes the first frames' timing (test_sprint_modifier: 47 starts elsewhere and the run-strafe hits a wall, 41 cm/s
        # instead of 525; it passed alone, failed in every run_all batch - 2026-12-18).
        no_crashlog = getattr(sys.modules.get("__main__"), "NO_CRASHLOG", False)
        crashlog = os.environ.get("C47_CRASHLOG") == "1" and not no_crashlog and (crash is None or (unique_class and crash == [] and not crash_hook and not crash_bp))
        if crashlog: crash = []
        self._crash = crash if crashlog else None
        if crash is not None:                    # debugger thread from the very start (watch.catch_crash)
            import threading, watch
            self._crash_thread = threading.Thread(target=watch.catch_crash, args=(self.pid, crash),
                                                  kwargs={"on_exception": crash_hook, "breakpoint": crash_bp,
                                                          "on_load": on_load, **({"secs": 7200.0} if crashlog else {})},
                                                  daemon=True)
            self._crash_thread.start(); time.sleep(0.3)
        k32.ResumeThread(pi.hThread); k32.CloseHandle(pi.hThread)
        self.log = []; self._listener = None
        try:
            self._startup(timeout)
            if self._crash is not None:
                try: self._modmap = self.p.modules()                       # for close()'s crash report
                except Exception: self._modmap = {}
        except Exception:
            self.close(); raise

    # ---------------------------------------------------------------- engine log (ZSysCom::LogMessage)
    def capture_log(self):
        """Route the engine's debug log to self.log. ZSysCom::LogMessage sends WM_COPYDATA to the "ZDebug" viewer
        window at syscom+0x1F once syscom+0x12 (viewer ready) is set and the debug-options float at
        sysinterface+0xa75 is non-zero; here every game gets its own hidden listener window."""
        if self._listener is None: self._listener = LogListener(self.log, self.desk)
        sc = self.syscom(); si = self.sysinterface()
        if self.p.read(si + 0xa75, 4) == bytes(4): self.p.write(si + 0xa75, struct.pack("<f", 1.0))
        self.p.write(sc + 0x1F, struct.pack("<I", self._listener.hwnd))
        self.p.write(sc + 0x12, b"\x01")
        self.p.write(si + 0x398a, b"\x01")          # script System.print -> LogMessage("[%5.2f] : %s") (ScriptDebugPrint)
        return self.log

    def fixed_step(self, on=True):
        """Engine fixed-timestep mode (demo-playback clock, byte sysinterface+0x38f1). DON'T use for tests: game time
        advances 1/30 s per frame but script sleeps stall (Tzun never got past his first warning). Use
        virtual_clock(). close() clears it (with it set, WM_DESTROY does not quit)."""
        self.p.write(self.sysinterface() + 0x38f1, b"\x01" if on else b"\x00")

    VCLOCK_AT = 0x0ffb105d - 0x0ffa0000            # System.dll: fild qword [esp+0xc]; fdiv qword [esi+0xa61]
    VCLOCK_ORIG = bytes.fromhex("df6c240cdcb6610a0000")

    def virtual_clock(self, dt=1.0 / 30, on=True):
        """Virtual clock: every frame's raw dt (wall ticks / tick frequency, in sysinterface vtable[35]) is replaced
        by the constant `dt`, so the game steps exactly dt (x speed()) per frame no matter how fast frames come:
        repeatable timing, and it runs as fast as the machine renders. Max useful dt is 0.1 (engine cap)."""
        a = self.p.modules()["system.dll"] + self.VCLOCK_AT
        if not on:
            self.p.write(a, self.VCLOCK_ORIG); return
        if not getattr(self, "_vdt", None): self._vdt = self.remote.alloc(bytes(8))
        self.p.write(self._vdt, struct.pack("<d", dt))
        cur = self.p.read(a, 10)
        if cur == self.VCLOCK_ORIG:
            self.p.write(a, b"\xDD\x05" + struct.pack("<I", self._vdt) + b"\x90" * 4)   # fld qword [dt]; nop x4

    # ---------------------------------------------------------------- lockstep (frame-exact control)
    def lockstep(self, on=True, dt=1.0 / 30):
        """Frame-exact mode: the game thread waits at the start of each frame until step() grants it frames, and every
        frame advances exactly dt (virtual clock). Input posted while paused is read by the next frame, so a run is a
        pure function of (level, inputs per frame) - with deterministic=dt also the random numbers.
        Implemented at the virtual-clock site (once per frame): call stub -> while budget == 0: Sleep(1);
        budget -= 1; fld qword [dt]."""
        from pe_util import Bin
        a = self.p.modules()["system.dll"] + self.VCLOCK_AT
        if not on:
            if getattr(self, "_budget", None): self.p.write(self._budget, struct.pack("<i", 1 << 30))
            self.virtual_clock(dt); return
        if not getattr(self, "_vdt", None): self._vdt = self.remote.alloc(bytes(8))
        self.p.write(self._vdt, struct.pack("<d", dt))
        if not getattr(self, "_budget", None):
            if not hasattr(Game, "_sleep_rva"):
                kb = Bin(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "SysWOW64", "kernel32.dll"))
                Game._sleep_rva = kb.exports["Sleep"] - kb.base
            for _ in range(200):                       # the module list can come back incomplete right at startup
                mods = self.p.modules()
                if "kernel32.dll" in mods: break
                time.sleep(0.01)
            sleep = mods["kernel32.dll"] + Game._sleep_rva
            self._budget = self.remote.alloc(struct.pack("<i", 0))
            self._sleep_ptr = self.remote.alloc(struct.pack("<I", sleep))
            self._gt_call = self.remote.alloc(bytes(8))                          # [fn, arg]: one stdcall on the game thread
            stub = bytearray()
            stub += b"\x50"                                                       # push eax
            stub += b"\xA1" + struct.pack("<I", self._gt_call)                    # mov eax, [fn]
            stub += b"\x85\xC0"                                                   # test eax, eax
            stub += b"\x74\x16"                                                   # jz +22 (skip)
            stub += b"\x51\x52"                                                   # push ecx; push edx
            stub += b"\xFF\x35" + struct.pack("<I", self._gt_call + 4)            # push dword [arg]
            stub += b"\xFF\xD0"                                                   # call eax
            stub += b"\xC7\x05" + struct.pack("<I", self._gt_call) + bytes(4)     # mov dword [fn], 0
            stub += b"\x5A\x59"                                                   # pop edx; pop ecx
            self._waits = self.remote.alloc(struct.pack("<i", 0))                # +1 each time a frame blocks
            stub += b"\xA1" + struct.pack("<I", self._budget)                     # mov eax, [budget]
            stub += b"\x85\xC0"                                                   # test eax, eax
            stub += b"\x75\x1B"                                                   # jnz go (+27)
            stub += b"\xFF\x05" + struct.pack("<I", self._waits)                  # inc dword [waits]  (now blocked)
            loop = len(stub)
            stub += b"\x51\x52\x6A\x01"                                           # loop: push ecx; push edx; push 1
            stub += b"\xFF\x15" + struct.pack("<I", self._sleep_ptr)              # call [Sleep]
            stub += b"\x5A\x59"                                                   # pop edx; pop ecx
            stub += b"\xA1" + struct.pack("<I", self._budget)                     # mov eax, [budget]
            stub += b"\x85\xC0"                                                   # test eax, eax
            stub += b"\x74" + bytes([(loop - (len(stub) + 2)) & 0xFF])            # jz loop
            stub += b"\xFF\x0D" + struct.pack("<I", self._budget)                 # go: dec dword [budget]
            stub += b"\x58"                                                       # pop eax
            stub += b"\xDD\x05" + struct.pack("<I", self._vdt)                    # fld qword [dt]
            stub += b"\xC3"                                                       # ret
            self._lock_stub = self.remote.alloc(bytes(stub))
        else:
            self.p.write(self._budget, struct.pack("<i", 0))
        rel = self._lock_stub - (a + 5)
        self.p.write(a, b"\xE8" + struct.pack("<i", rel) + b"\x90" * 5)          # call stub; nop x5

    WARM_FRAMES, WARM_PACE = 45, 0.025
    def _warm_up(self):
        """c47menu does its per-level setup on WALL-clock timers (GetTickCount throttles: the item menu, the
        camera's shoulder state...), but lockstep runs ~8 game seconds per wall second - a test that waited
        'g.advance(2)' had really given the plugin ~0.25 s and pressed keys before it was ready (test_wheel_items,
        test_camera_keys: pass with a later start, 2026-12-14). So: a FIXED number of frames (game time stays exact
        and deterministic), paced to >= ~1.1 s of wall time. Only when c47menu is injected."""
        if not any("c47menu" in os.path.basename(str(p)).lower() for p in (self.plugins or ())): return
        for _ in range(self.WARM_FRAMES):
            self.step(1); time.sleep(self.WARM_PACE)

    def step(self, frames=1, timeout=60):
        """Lockstep: let the game run exactly `frames` frames; returns once the game is blocked again at the start
        of the next frame (so input posted afterwards is always read by that next frame - waiting only for the
        budget to reach 0 would return while the last frame is still running)."""
        w0 = struct.unpack("<i", self.p.read(self._waits, 4))[0]
        self.p.write(self._budget, struct.pack("<i", frames))
        t0 = time.time()
        while struct.unpack("<i", self.p.read(self._waits, 4))[0] == w0:
            if time.time() - t0 > timeout: raise TimeoutError("game did not finish %d frames" % frames)
            if not self.alive(): raise RuntimeError("game process has exited")
            time.sleep(0.0005)

    def game_thread_call(self, fn, arg=0):
        """Lockstep: call stdcall fn(arg) on the game thread at the start of the next frame (runs that frame)."""
        self.p.write(self._gt_call + 4, struct.pack("<I", arg & 0xffffffff))
        self.p.write(self._gt_call, struct.pack("<I", fn))
        self.step(1)

    def no_vsync(self):
        """Lockstep + OpenGL renderer: wglSwapIntervalEXT(0). The renderer looks the function up (stored at
        RenderOpenGL 0xfbbd6ec) but never calls it, so the driver's default vsync caps headless runs at the monitor
        refresh rate. Returns True if called."""
        base = self.p.modules().get("renderopengl.dll")
        if not base: return False
        fn = self.p.u32(base + (0x0fbbd6ec - 0x0fb70000))
        if not fn: return False
        self.game_thread_call(fn, 0); return True

    def advance(self, secs):
        """Lockstep: advance `secs` of game time (whole frames of the lockstep dt)."""
        dt = struct.unpack("<d", self.p.read(self._vdt, 8))[0]
        self.step(max(1, int(round(secs / dt))))

    def speed(self, scale):
        """Game speed: the engine multiplies each frame's dt (smoothed, capped at 0.1 s) by the float at
        sysinterface+0x398d (normally 1.0) before adding it to game time. 4.0 = four times faster than real time."""
        self.p.write(self.sysinterface() + 0x398d, struct.pack("<f", float(scale)))

    def time(self):
        """Game time in seconds, as scripts see it (System.GetTime: double at sysinterface+0x37c5)."""
        if not self.alive(): raise RuntimeError("game process has exited")
        return struct.unpack("<d", self.p.read(self.sysinterface() + 0x37c5, 8))[0]

    def take_log(self):
        out = list(self.log); del self.log[:len(out)]; return out

    # ---------------------------------------------------------------- shown text (Locale GetEntry hook)
    def capture_text(self):
        """Record every locale lookup (subtitles, HUD warnings/info, menu text) with its game time.
        Hook: Locale.dll ResourceTableAdapter vtable (0xfbe0148) slot 0 GetEntry(prefix, key) -> stub that stores
        (game time, key[0:55]) in a 4096-entry ring, then jumps to the original. Read with take_text()."""
        loc = self.p.modules()["locale.dll"]; delta = loc - 0xfbd0000
        slot = 0xfbe0148 + delta; orig = self.p.u32(slot)
        k32.VirtualAllocEx.restype = ctypes.c_void_p
        k32.VirtualAllocEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
        ring = k32.VirtualAllocEx(self.p.h, None, 4096 * 64 + 64, 0x3000, 0x04)
        cnt = ring + 4096 * 64
        gptr = self._globals()["?g_pSysInterface@@3PAVZSysInterface@@A"]
        P = lambda v: struct.pack("<I", v)
        code = bytes.fromhex("60")                                   # pushad
        code += bytes.fromhex("8b742428")                            # mov esi,[esp+0x28]   (2nd arg: key)
        code += b"\xA1" + P(cnt)                                     # mov eax,[cnt]
        code += bytes.fromhex("25ff0f0000")                          # and eax,0xfff
        code += bytes.fromhex("c1e006")                              # shl eax,6
        code += b"\x05" + P(ring)                                    # add eax,ring
        code += bytes.fromhex("89c7")                                # mov edi,eax
        code += b"\x8B\x15" + P(gptr)                                # mov edx,[g_pSysInterface]
        code += bytes.fromhex("85d2740a")                            # test edx,edx; jz zero  (not set up yet)
        code += bytes.fromhex("dd82c5370000")                        # fld qword [edx+0x37c5]
        code += bytes.fromhex("dd1f")                                # fstp qword [edi]
        code += bytes.fromhex("eb0d")                                # jmp past zero
        code += bytes.fromhex("c70700000000c7470400000000")          # zero: time = 0.0
        code += bytes.fromhex("83c708")                              # add edi,8
        code += bytes.fromhex("b937000000")                          # mov ecx,55
        code += bytes.fromhex("85f6") + bytes.fromhex("7408")        # test esi,esi; jz term
        code += bytes.fromhex("acaa84c07402e2f8")                    # lodsb; stosb; test al,al; jz term; loop
        code += bytes.fromhex("c60700")                              # term: mov byte [edi],0
        code += b"\xFF\x05" + P(cnt)                                 # inc dword [cnt]
        code += bytes.fromhex("61")                                  # popad
        code += b"\x68" + P(orig) + b"\xC3"                          # push orig; ret
        self._text = {"ring": ring, "cnt": cnt, "seen": 0}
        self._write_ptr(slot, self.remote.alloc(code))
        if not hasattr(Game, "_strings"): Game._strings = load_strings()
        return self

    def take_text(self, dedupe=0.5):
        """New lookups since the last call: [(game_time, key, english text)]. Repeats of the same key within
        `dedupe` seconds of game time are dropped (HUD elements are looked up every frame)."""
        t = self._text; n = self.p.u32(t["cnt"]); out = []
        start = max(t["seen"], n - 4096)
        last = getattr(self, "_last_key_time", {})
        for i in range(start, n):
            rec = self.p.read(t["ring"] + (i & 0xFFF) * 64, 64)
            tm = struct.unpack("<d", rec[:8])[0]; key = rec[8:].split(b"\0")[0].decode("latin-1")
            if key in last and 0 <= tm - last[key] < dedupe:
                last[key] = tm; continue
            last[key] = tm; out.append((tm, key, Game._strings.get(key.strip("/").lower(), "")))
        self._last_key_time = last; t["seen"] = n
        return out

    # ---------------------------------------------------------------- startup
    def alive(self): return k32.WaitForSingleObject(self.hproc, 0) != 0

    def _startup(self, timeout):
        """One polling loop: patch System.dll and the render DLL as soon as they are mapped, hide the window,
        then wait for the level's scripts to finish compiling."""
        import gsc
        t0 = time.time(); focus = render = False; last = -1; stable = 0
        while time.time() - t0 < timeout:
            if not self.alive(): raise RuntimeError("game exited during startup")
            mods = self.p.modules()
            if not focus and "system.dll" in mods:
                rva, old, new = FOCUS_PATCH; a = mods["system.dll"] + rva
                if self.p.read(a, 2) == old and os.environ.get("RR_NO_FOCUS_PATCH") != "1": self.p.write(a, new)
                if self.deterministic:
                    rva, old, new = SEED_PATCH; a = mods["system.dll"] + rva
                    if self.p.read(a, len(old)) == old: self.p.write(a, new)
                    if self.lock: self.lockstep(True, self.deterministic)      # frames wait for step() from here on
                    else: self.virtual_clock(self.deterministic)
                    t_sys = time.time()
                focus = True
                self._async_keys(mods["system.dll"])
                for dll in self.plugins: self.load_plugin(dll, mods)
            for pt in [pt for pt in self.patches if pt[0] in mods]:     # memory patches, before the module runs
                self.patch_memory(mods[pt[0]] + pt[1], pt[2]); self.patches.remove(pt)
            if "user32.dll" in mods and "user32!" not in self._iat_done and not self.visible:
                try: self._neuter_user32(mods["user32.dll"]); self._iat_done.add("user32!")
                except OSError: pass                       # mapped but not writable yet: next poll
            if "system.dll" in mods and "system!" not in self._iat_done and not self.visible:
                # system.dll creates and shows the game window (ZSystemClass): the same no-activate wrappers as the
                # renderer's, else a freshly started game took the foreground (and the owner's keystrokes) once
                try: self._patch_window_imports(os.path.join(GAME, "system.dll"), mods["system.dll"]); self._iat_done.add("system!")
                except OSError: pass
            if not render:
                for name in RENDER_FILES:
                    if name in mods: self._patch_render(name, mods[name]); render = True
            for name in CURSOR_FILES:
                if name in mods and name not in self._iat_done and os.path.exists(os.path.join(GAME, CURSOR_FILES[name])):
                    self._patch_imports(os.path.join(GAME, CURSOR_FILES[name]), mods[name]); self._iat_done.add(name)
            if self.want_text and self._text is None and "locale.dll" in mods and "globals.dll" in mods:
                self.capture_text()
            if self.hwnd is None:
                for h, cls in windows_of(self.pid, self.desk):
                    if cls.startswith("ZSystemClass"):
                        self.hwnd = h
                        print("headless: dpi", self.dpi_report(), file=sys.stderr, flush=True)   # (1.25x click hunt)
                        if not self.visible:
                            u32.SetWindowPos(h, 0, self.pos[0], self.pos[1], 0, 0, 0x0001 | 0x0004 | 0x0010)
            if render and self.hwnd and self.lock:
                # lockstep: the level loads during engine init (before the first frame), so wait for frame 1, then
                # run a FIXED number of frames - readiness must not depend on when we happened to look
                tw = time.time()                           # wait until frame 1 blocks (engine init done)
                while struct.unpack("<i", self.p.read(self._waits, 4))[0] < 1:
                    if not self.alive(): raise RuntimeError("game exited during startup")
                    if time.time() - tw > max(30, timeout - (time.time() - t0)): raise TimeoutError("no first frame")
                    time.sleep(0.002)
                if self.want_text and self._text is None: self.capture_text()   # before any frame has run
                self.step(65)
                try:
                    comp = self.p.u32(gsc.COMP); self.scripts = self.p.u32(comp + 0x5bd) if comp else 0
                except OSError:
                    self.scripts = 0
                self.no_vsync()                            # uncapped frame rate (lockstep keeps game time exact)
                self._warm_up()
                return
            if render and self.hwnd:
                try:
                    comp = self.p.u32(gsc.COMP); n = self.p.u32(comp + 0x5bd) if comp else 0
                except OSError:
                    n = 0
                stable = stable + 1 if (n and n == last) else 0; last = n
                if stable >= 8: self.scripts = n; return
                if not n:
                    if not hasattr(self, "_t_win"): self._t_win = time.time()
                    if time.time() - self._t_win > 6:      # scenes without scripts (laptop, menus): ready after 6 s
                        self.scripts = 0; return
                time.sleep(0.25)
            else:
                if self.lock and focus and time.time() - t_sys > 45 and \
                        struct.unpack("<i", self.p.read(self._budget, 4))[0] == 0:
                    # last resort if a scene ever needs frames before its window exists - breaks repeatability
                    print("headless: lockstep startup stalled, granting a frame (run not frame-exact)", file=sys.stderr)
                    self.p.write(self._budget, struct.pack("<i", 1))
                time.sleep(0.002)
        raise TimeoutError("level did not finish loading (system %s, render %s, window %s)" % (focus, render, bool(self.hwnd)))

    def load_plugin(self, path, mods=None):
        """LoadLibraryA(path) inside the game. Returns the module handle (0 = failed)."""
        from pe_util import Bin
        mods = mods or self.p.modules()
        if not hasattr(Game, "_k32"):
            kb = Bin(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "SysWOW64", "kernel32.dll"))
            Game._k32 = {n: kb.exports[n] - kb.base for n in ("LoadLibraryA", "GetProcAddress")}
        h = self.remote.call(mods["kernel32.dll"] + Game._k32["LoadLibraryA"], (self.remote.alloc(os.path.abspath(path).encode() + b"\0"),))
        self.plugin_handles[path] = h
        return h

    def plugin_call(self, path, export, args=()):
        """Call a stdcall export of a loaded plugin."""
        k = self.p.modules()["kernel32.dll"] + Game._k32["GetProcAddress"]
        f = self.remote.call(k, (self.plugin_handles[path], self.remote.alloc(export.encode() + b"\0")))
        if not f: raise KeyError(export)
        return self.remote.call(f, tuple(args))

    def _patch_imports(self, path, base):
        """Point the module's focus / cursor imports at the do-nothing stubs (no ShowWindow wrapper)."""
        from pe_util import Bin
        b = Bin(path)
        only = CURSOR_ONLY.get(os.path.basename(path).lower())
        for va, (dll, fn) in b.imports.items():
            if only is not None and fn not in only: continue
            slot = base + (va - b.base)
            if fn in STUB_CODE: self._write_ptr(slot, self.stubs[fn])
            else: self._wrap_window_call(slot, fn)

    USER32_NOOPS = {"SetForegroundWindow": "b801000000c20400",    # mov eax,1 ; ret 4
                    "ClipCursor":          "b801000000c20400",
                    "SetCursorPos":        "b801000000c20800",
                    # (2026-11-30, the owner's typing went into test windows) never activate / raise the game window
                    "SetActiveWindow":     "31c0c20400",            # xor eax,eax ; ret 4  (previous active: none)
                    "BringWindowToTop":    "b801000000c20400"}
    def _neuter_user32(self, base):
        """The calls that reach OUTSIDE the game process - taking the foreground, clipping or moving the shared cursor
        - are turned into no-ops at their entry in this game's own copy of user32 (copy-on-write: other programs
        keep the real ones). Catches every caller (renderer, ASI loader, widescreen fix, plugins), unlike import
        patching - the owner's mouse was being grabbed by test games."""
        from pe_util import Bin
        b = Bin(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "SysWOW64", "user32.dll"))
        for fn, code in self.USER32_NOOPS.items():
            va = b.exports.get(fn)
            if va: self.patch_memory(base + (va - b.base), bytes.fromhex(code))

    def _install_glcap(self, slot):
        """RenderOpenGL's SwapBuffers import -> a wrapper that, when shot() asks (cells: request, w, h, buffer),
        copies the finished frame with glReadPixels(0, 0, w, h, GL_BGRA, GL_UNSIGNED_BYTE, buffer) - on the render
        thread, context current, just before the swap - then swaps as usual. For the hidden test desktop (_gl_shot)."""
        from pe_util import Bin
        gl = self.p.modules().get("opengl32.dll")
        if not gl: return
        b = Bin(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "SysWOW64", "opengl32.dll"))
        rp = b.exports.get("glReadPixels")
        if not rp: return
        P = lambda v: struct.pack("<I", v)
        cells = self.remote.alloc(bytes(16)); req, cw, ch, cbuf = cells, cells + 4, cells + 8, cells + 12
        real = self.p.u32(slot)
        body = (b"\xFF\x35" + P(cbuf) + b"\x68" + P(0x1401) + b"\x68" + P(0x80E1)        # push [buf]; GL_UNSIGNED_BYTE; GL_BGRA
                + b"\xFF\x35" + P(ch) + b"\xFF\x35" + P(cw) + b"\x6A\x00\x6A\x00"        # push [h]; push [w]; push 0; push 0
                + b"\xB8" + P(gl + (rp - b.base)) + b"\xFF\xD0"                          # call glReadPixels (stdcall)
                + b"\xC7\x05" + P(req) + P(0))                                            # mov dword [req], 0
        code = (b"\x60" + b"\xA1" + P(req) + b"\x85\xC0" + b"\x74" + bytes([len(body)])   # pushad; if [req]:
                + body + b"\x61" + b"\x68" + P(real) + b"\xC3")                           # popad; jmp real SwapBuffers
        wrapper = self.remote.alloc(code)
        self._write_ptr(slot, wrapper); self._glcap = (req, cw, ch, cbuf); self._glslot = (slot, wrapper)

    def _reinstall_glcap(self):
        """RenderOpenGL reloaded (resolution / driver switch)? Wrap its SwapBuffers import again; copy the pending
        request over. True if a new wrapper went in."""
        from pe_util import Bin
        base = self.p.modules().get("renderopengl.dll")
        if not base: return False
        b = Bin(os.path.join(GAME, RENDER_FILES["renderopengl.dll"]))
        for va, (dll, fn) in b.imports.items():
            if fn != "SwapBuffers": continue
            slot = base + (va - b.base)
            if getattr(self, "_glslot", None) and self.p.u32(slot) == self._glslot[1]: return False   # still ours
            old = self._glcap; pend = [self.p.u32(a) for a in old]
            self._install_glcap(slot)
            for a, v in zip(self._glcap, pend): self.p.write(a, struct.pack("<I", v))
            return True
        return False

    def _patch_window_imports(self, path, base):
        """ShowWindow -> show without activating; CreateWindowExA / SetWindowPos / MoveWindow -> the no-activate,
        off-screen wrappers (_wrap_window_call)."""
        from pe_util import Bin
        b = Bin(path)
        for va, (dll, fn) in b.imports.items():
            slot = base + (va - b.base)
            if fn == "ShowWindow":
                real = self.p.u32(slot)
                self._write_ptr(slot, self.remote.alloc(SHOWWINDOW_PRE + b"\x68" + struct.pack("<I", real) + b"\xC3"))
            else:
                self._wrap_window_call(slot, fn)

    def _wrap_window_call(self, slot, fn):
        """SetWindowPos / MoveWindow imports -> wrappers that never move the window on screen or activate it."""
        if self.visible or fn not in ("SetWindowPos", "MoveWindow", "CreateWindowExA"): return
        real = self.p.u32(slot)
        pre = {"SetWindowPos": SETWINDOWPOS_PRE, "MoveWindow": movewindow_pre(*self.pos),
               "CreateWindowExA": CREATEWINDOW_PRE}[fn]
        self._write_ptr(slot, self.remote.alloc(pre + b"\x68" + struct.pack("<I", real) + b"\xC3"))

    def _patch_render(self, name, base):
        from pe_util import Bin
        b = Bin(os.path.join(GAME, RENDER_FILES[name]))
        for va, (dll, fn) in b.imports.items():
            slot = base + (va - b.base)
            if fn in STUB_CODE:
                self._write_ptr(slot, self.stubs[fn])
            elif fn == "ShowWindow":
                real = self.p.u32(slot)
                code = SHOWWINDOW_PRE + b"\x68" + struct.pack("<I", real) + b"\xC3"
                self._write_ptr(slot, self.remote.alloc(code))
            elif fn == "SwapBuffers" and name == "renderopengl.dll" and self.desk:
                self._install_glcap(slot)
            else:
                self._wrap_window_call(slot, fn)
        self.render = name

    def patch_memory(self, addr, data):
        """Write bytes into the game even where the page is read-only (data tables, code)."""
        old = wintypes.DWORD()
        k32.VirtualProtectEx(self.p.h, addr, len(data), 0x40, ctypes.byref(old))
        self.p.write(addr, data)
        k32.VirtualProtectEx(self.p.h, addr, len(data), old.value, ctypes.byref(old))

    def _write_ptr(self, addr, value):
        old = wintypes.DWORD()
        k32.VirtualProtectEx(self.p.h, addr, 4, 0x04, ctypes.byref(old))
        self.p.write(addr, struct.pack("<I", value))
        k32.VirtualProtectEx(self.p.h, addr, 4, old.value, ctypes.byref(old))

    def _globals(self):
        g = self.p.modules()["globals.dll"]
        from pe_util import Bin
        if not hasattr(Game, "_gexp"):
            b = Bin(os.path.join(GAME, "Globals.dll")); Game._gexp = {k: v - b.base for k, v in b.exports.items()}
        return {k: g + v for k, v in Game._gexp.items()}

    def sysinterface(self):
        if not getattr(self, "_si", None): self._si = self.p.u32(self._globals()["?g_pSysInterface@@3PAVZSysInterface@@A"])
        return self._si
    def syscom(self):
        if not getattr(self, "_sc", None): self._sc = self.p.u32(self._globals()["?g_pSysCom@@3PAVZSysCom@@A"])
        return self._sc

    # ---------------------------------------------------------------- objects (47, NPCs)
    # Script refs (TrackLinkObj.Ref(), iRefHitman) are (serial << 18) | index into two ZSysMem tables:
    # serials at [sysmem+0x9], object pointers at [sysmem+0xd] (HitmanDlc 0xfe06a10 resolves them the same way).
    # Character objects (ZT1Obj): 3x3 rotation at +0x8c4 (rows, left-handed, Y up), position (x, y, z) at +0x8e8.
    HERO_VTABLE = 0xfec9eb4 - 0xfcc0000           # HitmanDlc RVA of the player class vtable (only 47 has it)
    def _sysmem(self): return self.p.u32(self._globals()["?g_pSysMem@@3PAVZSysMem@@A"])
    def obj(self, ref):
        """Object pointer for a script ref, or 0 if the ref is stale."""
        sm = self._sysmem(); i = ref & 0x3ffff
        if self.p.u32(self.p.u32(sm + 0x9) + 4 * i) != ref >> 18: return 0
        return self.p.u32(self.p.u32(sm + 0xd) + 4 * i)
    def hero(self):
        """47's object pointer (found once by scanning the object table for the player vtable)."""
        vt = self.p.modules()["hitmandlc.dlc"] + self.HERO_VTABLE
        h = getattr(self, "_hero", 0)
        try:
            if h and self.p.u32(h) == vt: return h
        except OSError: pass
        import numpy as np
        raw = np.frombuffer(self.p.read(self.p.u32(self._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        first = 0
        for p in raw[raw != 0]:
            try:
                if self.p.u32(int(p)) == vt:
                    # a restart can leave the dead 47 of the old copy in the table (C1_1): prefer one with health
                    first = first or int(p)
                    if struct.unpack("<i", self.p.read(int(p) + 0x3024, 4))[0] > 0: self._hero = int(p); return self._hero
            except OSError: pass
        if first: self._hero = first; return first
        raise RuntimeError("47 not found (no level loaded?)")
    def obj_pos(self, ptr): return struct.unpack("<3f", self.p.read(ptr + 0x8e8, 12))
    def obj_yaw(self, ptr):
        """Facing in degrees (atan2 of the first matrix row in the horizontal plane)."""
        import math
        m = struct.unpack("<9f", self.p.read(ptr + 0x8c4, 36)); return math.degrees(math.atan2(m[2], m[0]))
    # Other characters: every scripted character has a track-link object (HitmanDlc vtable RVA 0x20a998; a script's
    # TrackLinkObj.Ref() resolves to it). [track-link + 0x44] points to its geometry, whose position is at +0x8.
    TLO_VTABLE = 0x20a998
    def characters(self):
        """Track-link object pointers of all scripted characters in the level."""
        import numpy as np
        vt = self.p.modules()["hitmandlc.dlc"] + self.TLO_VTABLE
        raw = np.frombuffer(self.p.read(self.p.u32(self._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        out = []
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            try:
                if self.p.u32(int(p)) == vt: out.append(int(p))
            except OSError: pass
        return out
    def char_pos(self, tlo):
        """Position (x, y, z) of a character given its track-link object (or a script ref: use obj(ref) first)."""
        return struct.unpack("<3f", self.p.read(self.p.u32(tlo + 0x44) + 8, 12))
    def hero_pos(self): return self.obj_pos(self.hero())
    def hero_yaw(self): return self.obj_yaw(self.hero())

    # ---------------------------------------------------------------- control
    def cmd(self, text):
        """Run a console command (ZSysCom vtable[14] AddCmdText(fmt, ...), cdecl varargs)."""
        sc = self.syscom(); fn = self.p.u32(self.p.u32(sc) + 14 * 4)
        s = self.remote.alloc(text.encode("latin-1") + b"\0")
        return self.remote.call_cdecl(fn, (sc, s))

    # ---------------------------------------------------------------- input (posted window messages: per instance,
    # no focus needed; the game maps keys by scan code, see Hitman.cfg)
    KEYS = {"forward": (0x57, 0x11), "back": (0x53, 0x1F), "left": (0x41, 0x1E), "right": (0x44, 0x20),
            "action": (0x45, 0x12), "run": (0x10, 0x2A), "sneak": (0x20, 0x39), "holster": (0x51, 0x10),
            "drop": (0x47, 0x22), "reload": (0x52, 0x13), "laptop": (0x42, 0x30), "map": (0x09, 0x0F),
            "ctrl": (0x11, 0x1D), "pageup": (0x21, 0x149), "pagedown": (0x22, 0x151),
            "arrowup": (0x26, 0x148), "arrowdown": (0x28, 0x150), "arrowleft": (0x25, 0x14B), "arrowright": (0x27, 0x14D),    # 0x1xx = extended
            "minus": (0xBD, 0x0C), "equals": (0xBB, 0x0D), "enter": (0x0D, 0x1C), "esc": (0x1B, 0x01), "backspace": (0x08, 0x0E),
            "turnleft": (0x31, 0x02), "turnright": (0x32, 0x03),      # keys 1 / 2 (TurnLeft/Right in this Hitman.cfg)
            "v": (0x56, 0x2F),                                         # c47menu camera distance
            "f1": (0x70, 0x3B), "f2": (0x71, 0x3C), "h": (0x48, 0x23), "i": (0x49, 0x17),   # c47menu first person / mode / shoulder / laptop
            "tilde": (0xC0, 0x29),                                     # in-game console
            "3": (0x33, 0x04), "4": (0x34, 0x05), "6": (0x36, 0x07), "7": (0x37, 0x08)}   # c47menu quick item keys

    def _async_keys(self, base):
        """system.dll's key query (ZSysInterface vtable +0x48, e.g. the briefing laptop's Esc check) is
        GetAsyncKeyState = the PHYSICAL keyboard: posted keys never reach it, and the user's typing would. Point
        system.dll's import at a stub that reads a private 256-byte table instead; key_down/key_up keep it current."""
        from pe_util import Bin
        if os.environ.get("RR_NO_KEYTAB") == "1": return          # experiments: physical keyboard as before
        self.keytab = self.remote.alloc(bytes(256))
        code = (b"\x8b\x44\x24\x04"                                  # mov eax,[esp+4]
                b"\x25\xff\x00\x00\x00"                              # and eax,0xff
                b"\x0f\xb6\x80" + struct.pack("<I", self.keytab) +   # movzx eax,byte [eax+keytab]
                b"\xc1\xe0\x0f"                                      # shl eax,15  (down = 0x8000)
                b"\xc2\x04\x00")                                     # ret 4
        stub = self.remote.alloc(code)
        b = Bin(os.path.join(GAME, "system.dll"))
        for va, (dll, fn) in b.imports.items():
            if fn == "GetAsyncKeyState": self._write_ptr(base + (va - b.base), stub)

    def _keytab(self, vk, down):
        if getattr(self, "keytab", None): self.p.write(self.keytab + (vk & 0xff), bytes([1 if down else 0]))

    def key_down(self, name):
        vk, sc = self.KEYS[name]; self._keytab(vk, True); u32.PostMessageW(self.hwnd, 0x0100, vk, 1 | (sc << 16))

    def key_up(self, name):
        vk, sc = self.KEYS[name]; self._keytab(vk, False); u32.PostMessageW(self.hwnd, 0x0101, vk, 1 | (sc << 16) | (3 << 30))

    def hold(self, name, secs, game_time=True):
        """Hold a game key for `secs` of GAME time (default; same distance walked at any speed or CPU load) or of
        wall time (game_time=False), with key repeat like a real keyboard."""
        vk, sc = self.KEYS[name]; self.key_down(name)
        if self.lock:                                   # lockstep: exactly secs of frames, key repeat every 3 frames
            dt = struct.unpack("<d", self.p.read(self._vdt, 8))[0]
            for k in range(max(1, int(round(secs / dt)))):
                self.step(1)
                if k % 3 == 2: u32.PostMessageW(self.hwnd, 0x0100, vk, 1 | (sc << 16) | (1 << 30))
            self.key_up(name); return
        clock = self.time if game_time else time.time
        end = clock() + secs; wall_end = time.time() + max(secs * 20, 30)
        while clock() < end and time.time() < wall_end and self.alive():
            time.sleep(0.02); u32.PostMessageW(self.hwnd, 0x0100, vk, 1 | (sc << 16) | (1 << 30))
        self.key_up(name)

    def press(self, name):
        if self.lock: self.key_down(name); self.step(5); self.key_up(name); self.step(1); return
        self.key_down(name); time.sleep(0.15); self.key_up(name)

    def turn(self, dx, dy=0, steps=None):
        """Mouse look: the game reads mouse moves relative to the window centre (it re-centres the cursor itself,
        which headless runs stub out), so post moves of +-40 px from the centre."""
        r = wintypes.RECT(); u32.GetClientRect(self.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        n = steps or max(1, int(max(abs(dx), abs(dy)) // 40))
        for _ in range(n):
            x = cx + int(dx / n); y = cy + int(dy / n)
            u32.PostMessageW(self.hwnd, 0x0200, 0, ((y & 0xFFFF) << 16) | (x & 0xFFFF)); time.sleep(0.03)

    def click(self, button="left"):
        down, up = (0x0201, 0x0202) if button == "left" else (0x0204, 0x0205)
        u32.PostMessageW(self.hwnd, down, 1, 0); time.sleep(0.1); u32.PostMessageW(self.hwnd, up, 0, 0)

    MENU_FRAMES = int(os.environ.get("RR_MENU_FRAMES", "5"))   # frames per posted menu move
    MENU_ACTIVATE = os.environ.get("RR_MENU_ACTIVATE", "1") == "1"   # WM_ACTIVATEAPP / WM_ACTIVATE before menu input
    MENU_WALL = float(os.environ.get("RR_MENU_WALL", "0"))   # optional real-time pause per move (experiments)
    MENU_SCALE = 0.32        # menu/laptop cursor pixels (screenshot coords) per posted pixel (measured, linear)

    def _wide_layout(self):
        """(lw, lh) of the logical screen when menus sit centred in a WIDER window (C47_WIDE), else None. The window's
        own shape decides: the laptop runs as a plain 4:3 screen even with the widescreen fix (stock coordinates)."""
        if os.environ.get("C47_WIDE") != "1" or getattr(self, "pixel_coords", False): return None
        r = wintypes.RECT(); u32.GetClientRect(self.hwnd, ctypes.byref(r))
        if r.bottom <= 0 or abs(r.right / r.bottom - 4 / 3) < 0.05: return None
        try:
            si = self.sysinterface(); lw, lh = struct.unpack("<2i", self.p.read(si + 0x19, 8))
        except Exception: return None
        return (lw, lh) if lw > 640 and lh >= 480 else None

    def _render_size(self):
        """The renderer's resolution copy (sysinterface +0x21/+0x25); None if unreadable."""
        try:
            cw, ch = struct.unpack("<2i", self.p.read(self.sysinterface() + 0x21, 8))
            return (cw, ch) if cw >= 320 and ch >= 200 else None
        except Exception: return None

    def menu_px(self, x, y, size=None):
        """A 640x480 menu coordinate -> this game's screenshot pixel (identity at stock; under C47_WIDE the 640x480
        menus sit centred in the bigger logical screen). size = the screenshot's (w, h) if known."""
        wl = self._wide_layout()
        if wl is None: return int(x), int(y)
        lw, lh = wl
        if size is None: size = self._render_size() or (lw, lh)     # shot() crops wide renders to the render size
        return int((x + (lw - 640) / 2) * size[0] / lw), int((y + (lh - 480) / 2) * size[1] / lh)

    def _menu_point_wide(self, x, y):
        """Logical screen bigger than 640x480 (widescreen fix): write the menu cursor directly - the ZWindows root
        (HitmanDlc vtable 0xfeb86e8) keeps it as doubles at +0xd6/+0xde in layout units, the 640x480 menus sit centred
        (c47menu MenuKeys does the same). The game moves its pointer and runs the hover test from it next frame.
        True = done; False = stock 640x480 (use the posted-moves walk)."""
        # only under C47_WIDE: there the tests' coordinates are 640x480 ones; tests written for a wide window (e.g.
        # test_graphics_resolution part B) pass real screenshot pixels and keep the posted-moves walk
        wl = self._wide_layout()
        if wl is None: return False
        lw, lh = wl
        import numpy as np
        vt = self.p.modules()["hitmandlc.dlc"] + (0x0feb86e8 - 0x0fcc0000)
        raw = np.frombuffer(self.p.read(self.p.u32(self._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        lx, ly = x + (lw - 640) / 2, y + (lh - 480) / 2
        done = False
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            p = int(p)
            try:
                if self.p.u32(p) != vt: continue
                cx, cy = struct.unpack("<2d", self.p.read(p + 0xd6, 16))
                if not (-1 <= cx <= lw + 1 and -1 <= cy <= lh + 1): continue       # the live root has a sane cursor
                self.p.write(p + 0xd6, struct.pack("<2d", lx, ly)); done = True
            except OSError: pass
        if done:
            if self.MENU_ACTIVATE: u32.PostMessageW(self.hwnd, 0x001C, 1, 0); u32.PostMessageW(self.hwnd, 0x0006, 1, 0)
            self.step(4)
        return done

    def menu_point(self, x, y):
        """Lockstep only: put the MENU / laptop cursor's tip on screenshot pixel (x, y). The cursor moves by posted
        deltas from the window centre (x 0.32, linear; one move per MENU_FRAMES frames), so slam it into the
        top-left corner, then walk it over in moves of at most 150 px."""
        if self._menu_point_wide(x, y): return
        r = wintypes.RECT(); u32.GetClientRect(self.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        if self.MENU_ACTIVATE:                 # another game window starting up can leave ours "inactive" (no mouse)
            u32.PostMessageW(self.hwnd, 0x001C, 1, 0); u32.PostMessageW(self.hwnd, 0x0006, 1, 0); self.step(2)
        def post(dx, dy):
            u32.PostMessageW(self.hwnd, 0x0200, 0, (((cy + dy) & 0xFFFF) << 16) | ((cx + dx) & 0xFFFF)); self.step(self.MENU_FRAMES)
            if self.MENU_WALL: time.sleep(self.MENU_WALL)
        for _ in range(16): post(-cx + 1, -cy + 1)
        def walk(dxp, dyp):                    # move by (dxp, dyp) cursor pixels
            tx, ty = dxp / self.MENU_SCALE, dyp / self.MENU_SCALE
            while abs(tx) >= 1 or abs(ty) >= 1:
                sx = max(-150, min(150, int(round(tx)))); sy = max(-150, min(150, int(round(ty))))
                post(sx, sy); tx -= sx; ty -= sy
        walk(x, y)
        self.step(2)
        for _ in range(self.MENU_VERIFY):     # closed loop: find the drawn cursor, correct the error
            at = self.menu_cursor()
            if at is None: break
            ex, ey = x - at[0], y - at[1]
            if abs(ex) <= 2 and abs(ey) <= 2: break
            walk(ex, ey); self.step(2)

    MENU_VERIFY = int(os.environ.get("RR_MENU_VERIFY", "0"))   # correction rounds in menu_point (opt-in; 0 = open loop)

    def menu_cursor(self):
        """Lockstep: where the menu cursor's tip is (screenshot pixels), or None: two frozen screenshots around a
        one-pixel nudge to the right; the changed area's top-left is the tip (the nudge is undone afterwards)."""
        import numpy as np
        from PIL import Image
        r = wintypes.RECT(); u32.GetClientRect(self.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        def grab():
            p = os.path.join(RUNS, "cursor_%s.png" % self.id); self.shot(p)
            a = np.asarray(Image.open(p).convert("L"), dtype=np.int16); os.remove(p); return a
        a = grab()
        u32.PostMessageW(self.hwnd, 0x0200, 0, ((cy & 0xFFFF) << 16) | ((cx + 10) & 0xFFFF)); self.step(self.MENU_FRAMES)
        b = grab()
        u32.PostMessageW(self.hwnd, 0x0200, 0, ((cy & 0xFFFF) << 16) | ((cx - 10) & 0xFFFF)); self.step(self.MENU_FRAMES)
        if a.shape != b.shape: return None                                    # the window resized in between
        ys, xs = np.nonzero(np.abs(a - b) > 40)
        if not len(xs) or xs.max() - xs.min() > 40 or ys.max() - ys.min() > 40: return None   # not a cursor-sized change
        return int(xs.min()), int(ys.min())

    def menu_click(self, x, y, wall=0.0):
        """Lockstep: left-click the menu / laptop at screenshot pixel (x, y). wall = optional real-time pauses."""
        self.menu_point(x, y)
        r = wintypes.RECT(); u32.GetClientRect(self.hwnd, ctypes.byref(r))
        centre = ((r.bottom // 2) << 16) | (r.right // 2)            # button messages carry a position too: zero delta
        if self.MENU_ACTIVATE: u32.PostMessageW(self.hwnd, 0x001C, 1, 0); u32.PostMessageW(self.hwnd, 0x0006, 1, 0)
        self.step(6); time.sleep(wall)                                # hover first (buttons need it)
        u32.PostMessageW(self.hwnd, 0x0201, 1, centre); self.step(4); time.sleep(wall)
        u32.PostMessageW(self.hwnd, 0x0202, 0, centre); self.step(6); time.sleep(wall)

    def menu_drag(self, x0, y0, x1, y1, step_px=20):
        """Lockstep: drag the menu cursor from screenshot pixel (x0, y0) to (x1, y1) with the left button held
        (sliders: a click on the track does nothing, the knob must be dragged)."""
        self.menu_point(x0, y0)
        r = wintypes.RECT(); u32.GetClientRect(self.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        centre = (cy << 16) | cx
        if self.MENU_ACTIVATE: u32.PostMessageW(self.hwnd, 0x001C, 1, 0); u32.PostMessageW(self.hwnd, 0x0006, 1, 0)
        self.step(6)
        u32.PostMessageW(self.hwnd, 0x0201, 1, centre); self.step(4)
        tx, ty = (x1 - x0) / self.MENU_SCALE, (y1 - y0) / self.MENU_SCALE
        lim = max(1, int(step_px / self.MENU_SCALE))
        while abs(tx) >= 1 or abs(ty) >= 1:          # MK_LBUTTON in wParam while moving
            sx = max(-lim, min(lim, int(round(tx)))); sy = max(-lim, min(lim, int(round(ty))))
            u32.PostMessageW(self.hwnd, 0x0200, 1, (((cy + sy) & 0xFFFF) << 16) | ((cx + sx) & 0xFFFF))
            self.step(self.MENU_FRAMES); tx -= sx; ty -= sy
        self.step(4)
        u32.PostMessageW(self.hwnd, 0x0202, 0, centre); self.step(6)

    MENU_TO_LEVEL_LIST = "w3,esc,w3,esc,w4,esc,w4,esc,w4,enter,w4,enter,w4"   # Game(None): intros -> profile -> list
    LEVEL_ROWS = ["Training", "C1_1", "C1_2", "C1_3", "C1_4", "C4_1", "C4_2", "C4_3", "C3_1", "C2_1", "C2_2",
                  "C5_1", "C5_2"]                                     # level list order as shown (row 0 = Training)

    def menu_level_list(self):
        """Lockstep, Game(None): from boot to the level list (two intros and the cinematic each need an Esc)."""
        for s in self.MENU_TO_LEVEL_LIST.split(","):
            if s.startswith("w"): self.advance(float(s[1:]))
            else: self.press(s)

    def menu_start_level(self, level, laptop_pages=0):
        """Lockstep, Game(None): level list -> click `level` (a LEVEL_ROWS name or row number) -> Enter -> wait for
        its briefing laptop; then press Enter `laptop_pages` times (4 = the C1_2 Equipment page)."""
        row = self.LEVEL_ROWS.index(level) if isinstance(level, str) else level
        self.menu_level_list()
        # x 60: a row is clickable on its text only, and "The Setup" (C5_1) ends at x ~108 (x 120 missed it: Enter then
        # started the default C1_1 instead, 2026-12-03)
        self.menu_click(60, 190 + 18 * row); self.step(10); self.press("enter"); self.advance(10)
        for _ in range(laptop_pages): self.press("enter"); self.advance(1.5)

    def shot(self, path=None):
        """Screenshot of the game window even when it is off-screen or covered (PrintWindow).
        Lockstep: PrintWindow needs the game thread, so frames run with dt = 0 meanwhile (game time, scripts and
        physics stand still; the window can paint)."""
        if getattr(self, "lock", False) and getattr(self, "_budget", None):
            dt = self.p.read(self._vdt, 8)
            self.p.write(self._vdt, bytes(8)); self.p.write(self._budget, struct.pack("<i", 1 << 30))
            try: return self._shot(path)
            finally:
                w0 = struct.unpack("<i", self.p.read(self._waits, 4))[0]
                self.p.write(self._budget, struct.pack("<i", 0))
                t0 = time.time()                                       # wait until the game is blocked again
                while struct.unpack("<i", self.p.read(self._waits, 4))[0] == w0 and time.time() - t0 < 10 and self.alive():
                    time.sleep(0.0005)
                self.p.write(self._vdt, dt)
        return self._shot(path)

    def _gl_shot(self, w, h):
        """The frame read inside the game (SwapBuffers wrapper -> glReadPixels of the back buffer just before it is
        shown): works on the hidden test desktop, where PrintWindow only returns black (Windows doesn't compose a
        desktop nobody sees). The game must be running frames (shot() lets it run with dt = 0)."""
        from PIL import Image
        req, cw, ch, cbuf = self._glcap
        need = w * h * 4
        if getattr(self, "_glbuf_size", 0) < need:
            k32.VirtualAllocEx.restype = ctypes.c_void_p
            self._glbuf = k32.VirtualAllocEx(self.p.h, None, need, 0x3000, 0x04); self._glbuf_size = need
        self.p.write(cw, struct.pack("<i", w)); self.p.write(ch, struct.pack("<i", h))
        self.p.write(cbuf, struct.pack("<I", self._glbuf)); self.p.write(req, struct.pack("<I", 1))
        t0 = time.time(); healed = False
        while self.p.u32(req) != 0:
            if not healed and time.time() - t0 > 2:
                # a display-driver / resolution switch can reload RenderOpenGL.dll: its new SwapBuffers import isn't
                # wrapped yet - wrap it again (same request cells) and keep waiting
                healed = True
                if self._reinstall_glcap(): req, cw, ch, cbuf = self._glcap
            if time.time() - t0 > 10 or not self.alive(): raise TimeoutError("in-game screenshot: no frame drawn")
            time.sleep(0.002)
        data = self.p.read(self._glbuf, need)
        return Image.frombuffer("RGBA", (w, h), data, "raw", "BGRA", 0, -1).convert("RGB")   # GL rows: bottom-up

    def _shot(self, path=None):
        from PIL import Image
        r = wintypes.RECT(); u32.GetClientRect(self.hwnd, ctypes.byref(r)); w, h = r.right, r.bottom
        if self.desk and getattr(self, "_glcap", None):
            # the GL surface is the RENDER size (sysinterface +0x21/+0x25), anchored top-left in the window; reading
            # the larger client size returns undefined (black) rows
            rw, rh = self._render_size() or (w, h)
            rw, rh = min(rw, w), min(rh, h)
            return self._finish_shot(self._gl_shot(rw, rh), rw, rh, path)
        gdi = ctypes.windll.gdi32
        hdc = u32.GetDC(self.hwnd); mdc = gdi.CreateCompatibleDC(hdc); bmp = gdi.CreateCompatibleBitmap(hdc, w, h)
        gdi.SelectObject(mdc, bmp)
        u32.PrintWindow(self.hwnd, mdc, 1 | 2)                           # PW_CLIENTONLY | PW_RENDERFULLCONTENT
        buf = ctypes.create_string_buffer(w * h * 4)
        class BMI(ctypes.Structure):
            _fields_ = [("biSize", wintypes.DWORD), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
                        ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                        ("biSizeImage", wintypes.DWORD), ("a", ctypes.c_long), ("b", ctypes.c_long), ("c", wintypes.DWORD), ("d", wintypes.DWORD)]
        bi = BMI(); bi.biSize = 40; bi.biWidth = w; bi.biHeight = -h; bi.biPlanes = 1; bi.biBitCount = 32
        gdi.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), 0)
        gdi.DeleteObject(bmp); gdi.DeleteDC(mdc); u32.ReleaseDC(self.hwnd, hdc)
        img = Image.frombuffer("RGBA", (w, h), buf.raw, "raw", "BGRA", 0, 1).convert("RGB")
        return self._finish_shot(img, w, h, path)

    def _finish_shot(self, img, w, h, path):
        rs = self._render_size() if self._wide_layout() else None
        if rs and rs[0] <= w and rs[1] <= h:
            # wide logical screen: the render fills its size at 1:1 from the top-left. Crop to exactly that - a
            # bbox crop would also cut black margins INSIDE the render (the laptop leaves its right third black),
            # which breaks menu_px's scaling. (Render size, not logical: c47hud scale 1.5 = 853x480 logical)
            img = img.crop((0, 0, rs[0], rs[1]))
        else:
            bbox = img.getbbox()                                         # drop the unused black border
            if bbox: img = img.crop((0, 0, bbox[2], bbox[3]))
        if path: img.save(path)
        return img

    def _crash_report(self):
        """C47_CRASHLOG: if the game died with an exception, print it (module + offset, a few stack return addresses)."""
        ev = [e for e in (getattr(self, "_crash", None) or []) if isinstance(e, dict) and "addr" in e
              and e.get("code") in (0xC0000005, 0xC000001D, 0xC0000094, 0xC00000FD, 0x80000003)]
        if self.alive() or getattr(self, "_crash", None) is None: return
        if not ev:                                    # gone without an exception: say how it ended
            code = wintypes.DWORD(); k32.GetExitCodeProcess(self.hproc, ctypes.byref(code))
            print("CRASHLOG: game ended with exit code %#x and no exception (%d debug events)" % (code.value, len(self._crash)),
                  file=sys.stderr, flush=True)
            return
        mods = sorted((b, n) for n, b in (getattr(self, "_modmap", None) or {}).items())
        def where(a):
            best = None
            for b, n in mods:
                if b <= a: best = (b, n)
            return "%s+0x%x" % (best[1], a - best[0]) if best and a - best[0] < 0x1000000 else "%08x" % a
        e = ([x for x in ev if x["addr"] < 0x7fff0000] or ev)[-1]     # the 32-bit fault, not WOW64's pass-through
        rets =[where(v) for v in e.get("stack", []) if any(b <= v < b + 0x400000 for b, _ in mods)][:6]
        print("CRASHLOG: game died - exception %08x at %s (%08x); stack refs %s" % (e["code"], where(e["addr"]), e["addr"], rets),
              file=sys.stderr, flush=True)

    def dpi_report(self):
        """DPI facts for the 1.25x menu-click hunt: Python's thread awareness, the game window's awareness and DPI,
        the game process's awareness (0 unaware, 1 system, 2 per monitor; -1 unknown) and the client size as we see it."""
        out = {"py": -1, "win": -1, "win_dpi": -1, "proc": -1, "client": None}
        try:
            u32.GetThreadDpiAwarenessContext.restype = ctypes.c_void_p; u32.GetWindowDpiAwarenessContext.restype = ctypes.c_void_p
            out["py"] = u32.GetAwarenessFromDpiAwarenessContext(ctypes.c_void_p(u32.GetThreadDpiAwarenessContext()))
            if self.hwnd:
                out["win"] = u32.GetAwarenessFromDpiAwarenessContext(ctypes.c_void_p(u32.GetWindowDpiAwarenessContext(self.hwnd)))
                out["win_dpi"] = u32.GetDpiForWindow(self.hwnd)
                r = wintypes.RECT(); u32.GetClientRect(self.hwnd, ctypes.byref(r)); out["client"] = (r.right, r.bottom)
            h = k32.OpenProcess(0x1000, False, self.pid); a = ctypes.c_int(-1)
            if h: ctypes.windll.shcore.GetProcessDpiAwareness(h, ctypes.byref(a)); k32.CloseHandle(h)
            out["proc"] = a.value
        except Exception: pass
        return out

    def close(self, timeout=10):
        """WM_CLOSE (the game quits in ~0.1 s; the "exit" console command does not end the process)."""
        try: self._crash_report()
        except Exception: pass
        if self.alive():
            try: self.fixed_step(False)                                  # fixed-step mode blocks quitting
            except Exception: pass
            if getattr(self, "_budget", None):                           # lockstep: let it run freely to quit
                try: self.p.write(self._budget, struct.pack("<i", 1 << 30))
                except OSError: pass
            if self.hwnd: u32.PostMessageW(self.hwnd, 0x0010, 0, 0)
            if k32.WaitForSingleObject(self.hproc, timeout * 1000) != 0:
                k32.TerminateProcess(self.hproc, 0); k32.WaitForSingleObject(self.hproc, 5000)
        k32.CloseHandle(self.hproc)
        try: os.remove(self.ini)
        except OSError: pass
        if getattr(self, "profile", None):
            try: os.remove(os.path.join(GAME, self.profile))
            except OSError: pass
        _Slots.release(getattr(self, "_slots", 0)); self._slots = 0

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("level"); ap.add_argument("--secs", type=float, default=10)
    ap.add_argument("--cmd", action="append", default=[]); ap.add_argument("--shot"); ap.add_argument("--visible", action="store_true")
    a = ap.parse_args()
    t0 = time.time(); g = Game(a.level, a.cmd, visible=a.visible)
    print("level up after %.1f s, %d scripts, pid %d, render %s" % (time.time() - t0, g.scripts, g.pid, g.render))
    time.sleep(a.secs)
    if a.shot: g.shot(a.shot); print("shot", a.shot)
    g.close(); print("closed")
