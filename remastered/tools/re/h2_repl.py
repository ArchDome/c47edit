"""Persistent driver for Hitman 2 (the H2-test copy) on a hidden desktop, for RE experiments (h2-ragdoll lane).

    python h2_repl.py serve [--scene C1-1/C1-1__MAIN.gms]    # starts the game, then waits for commands
    python h2_repl.py run "<python code>"                      # runs code inside the server, prints its output

The game runs on the hidden desktop "H2Tests" (never the owner's screen, keyboard or mouse) inside a job object
(kill-on-close): when the server exits, only that one game process ends. Nothing is sent as input; everything is
done with memory reads/writes and remote calls (inject.Remote: game threads suspended during each call).
Only J:\\GameDev\\H2-test is used (a copy; the Steam install is never touched)."""
import ctypes, io, os, struct, sys, time, traceback, contextlib
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
GAME = r"J:\GameDev\H2-test"
CTL = os.path.join(os.environ.get("TEMP", r"J:\Tools\ghidra_home\temp"), "h2_repl")
k32 = ctypes.WinDLL("kernel32", use_last_error=True); u32 = ctypes.WinDLL("user32", use_last_error=True)
u32.CreateDesktopW.restype = wintypes.HANDLE; u32.OpenDesktopW.restype = wintypes.HANDLE
k32.CreateJobObjectW.restype = wintypes.HANDLE
DESK = "H2Tests"
STEAM_DIR = r"C:\Program Files (x86)\Steam"          # read only: its steam.dll is loaded by the game's DRM wrapper

class STARTUPINFO(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("lpReserved", wintypes.LPWSTR), ("lpDesktop", wintypes.LPWSTR),
                ("lpTitle", wintypes.LPWSTR), ("dwX", wintypes.DWORD), ("dwY", wintypes.DWORD), ("dwXSize", wintypes.DWORD),
                ("dwYSize", wintypes.DWORD), ("dwXCountChars", wintypes.DWORD), ("dwYCountChars", wintypes.DWORD),
                ("dwFillAttribute", wintypes.DWORD), ("dwFlags", wintypes.DWORD), ("wShowWindow", wintypes.WORD),
                ("cbReserved2", wintypes.WORD), ("lpReserved2", ctypes.c_void_p), ("hStdInput", wintypes.HANDLE),
                ("hStdOutput", wintypes.HANDLE), ("hStdError", wintypes.HANDLE)]
class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [("hProcess", wintypes.HANDLE), ("hThread", wintypes.HANDLE), ("dwProcessId", wintypes.DWORD), ("dwThreadId", wintypes.DWORD)]

def write_ini(scene, extra=()):
    p = os.path.join(GAME, "Hitman2.ini")
    keep = [l for l in open(p, encoding="latin-1").read().splitlines()
            if not l.split("=")[0].split(" ")[0] in ("DefaultScene", "Window", "Resolution", "ConsoleCmd")]
    lines = ["DefaultScene=" + scene, "Window", "Resolution 800x600"] + list(extra) + keep
    open(p, "w", encoding="latin-1").write("\n".join(lines) + "\n")

def start(scene):
    write_ini(scene)
    desk = u32.OpenDesktopW(DESK, 0, False, 0x10000000) or u32.CreateDesktopW(DESK, None, None, 0, 0x10000000, None)
    if not desk: raise OSError("desktop %d" % ctypes.get_last_error())
    job = k32.CreateJobObjectW(None, None)
    info = (ctypes.c_byte * 144)(); struct.pack_into("<I", info, 16, 0x2000)      # KILL_ON_JOB_CLOSE
    k32.SetInformationJobObject(wintypes.HANDLE(job), 9, info, 144)
    si = STARTUPINFO(); si.cb = ctypes.sizeof(si); si.lpDesktop = DESK
    pi = PROCESS_INFORMATION(); exe = os.path.join(GAME, "hitman2.exe")
    # the exe's Steam wrapper does LoadLibrary("steam.dll") then SteamStartup / SteamIsAppSubscribed (talks to the
    # already running Steam client); started outside Steam, steam.dll is only found through PATH
    env = dict(os.environ, SteamAppId="6860", SteamGameId="6860")
    env["PATH"] = STEAM_DIR + ";" + env.get("PATH", "")
    block = ctypes.create_unicode_buffer("\0".join("%s=%s" % kv for kv in sorted(env.items())) + "\0\0")
    if not k32.CreateProcessW(exe, None, None, None, False, 0x4 | 0x400, block, GAME, ctypes.byref(si), ctypes.byref(pi)):
        raise OSError("CreateProcess %d" % ctypes.get_last_error())
    k32.AssignProcessToJobObject(wintypes.HANDLE(job), pi.hProcess); k32.ResumeThread(pi.hThread)
    # never touch the owner's mouse / focus: ClipCursor, SetCursorPos, SetForegroundWindow, SetFocus, SetCapture ...
    # become no-ops in this game's own user32 (user32_guard.py); a failure here ends the run
    import user32_guard
    try: print("user32 guard:", user32_guard.guard(pi.dwProcessId), flush=True)
    except Exception:
        k32.TerminateProcess(wintypes.HANDLE(pi.hProcess), 1); user32_guard.release_clip(); raise
    return desk, job, pi

def serve(scene):
    from mem import Proc
    import inject
    os.makedirs(CTL, exist_ok=True)
    for f in os.listdir(CTL): os.remove(os.path.join(CTL, f))
    desk, job, pi = start(scene)
    print("pid", pi.dwProcessId, flush=True)
    p = Proc(pi.dwProcessId)
    g = {"p": p, "pid": pi.dwProcessId, "desk": desk, "struct": struct, "time": time, "os": os, "GAME": GAME,
         "inject": inject, "Remote": None}
    import user32_guard, threading
    def clipwatch():            # report (never change) a clipped cursor while our game runs
        last = None
        while k32.WaitForSingleObject(pi.hProcess, 0) != 0:
            c, vs = user32_guard.check_clip()
            if c != vs and c != last: print("WARNING cursor clipped to %s (screen %s)" % (c, vs), flush=True)
            last = c if c != vs else None; time.sleep(0.5)
    threading.Thread(target=clipwatch, daemon=True).start()
    n = 0
    while True:
        if k32.WaitForSingleObject(pi.hProcess, 0) == 0:
            print("game exited", flush=True); open(os.path.join(CTL, "exited"), "w").close(); break
        req = os.path.join(CTL, "req%d.py" % n)
        if not os.path.exists(req): time.sleep(0.05); continue
        time.sleep(0.05); code = open(req, encoding="utf-8").read()
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try: exec(code, g)
            except SystemExit: raise
            except BaseException: traceback.print_exc()
        open(os.path.join(CTL, "res%d.txt" % n), "w", encoding="utf-8").write(out.getvalue())
        n += 1
        if code.strip() == "QUIT" or g.get("QUIT"): break
    k32.CloseHandle(wintypes.HANDLE(job))

def run(code, timeout=300):
    n = 0
    while os.path.exists(os.path.join(CTL, "req%d.py" % n)): n += 1
    tmp = os.path.join(CTL, "tmp.py"); open(tmp, "w", encoding="utf-8").write(code)
    os.replace(tmp, os.path.join(CTL, "req%d.py" % n))
    t0 = time.time(); res = os.path.join(CTL, "res%d.txt" % n)
    while not os.path.exists(res):
        if os.path.exists(os.path.join(CTL, "exited")): print("(game exited)"); return
        if time.time() - t0 > timeout: print("(timeout)"); return
        time.sleep(0.05)
    time.sleep(0.05); print(open(res, encoding="utf-8").read(), end="")

if __name__ == "__main__":
    if sys.argv[1] == "serve":
        scene = sys.argv[sys.argv.index("--scene") + 1] if "--scene" in sys.argv else "C1-1/C1-1__MAIN.gms"
        serve(scene)
    else:
        run(sys.argv[2] if len(sys.argv) > 2 else sys.stdin.read())
