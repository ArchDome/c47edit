"""Persistent driver for Hitman: Contracts (the HC-test copy) on a hidden desktop, for RE experiments (re-contracts lane).
Adapted from h2_repl.py (h2-ragdoll lane).

    python hc_repl.py serve [--scene C01-1/C01-1_MAIN.gms]    # starts the game, then waits for commands
    python hc_repl.py run "<python code>"                      # runs code inside the server, prints its output

The game runs on the hidden desktop "HCTests" (never the owner's screen, keyboard or mouse) inside a job object
(kill-on-close): when the server exits, only that one game process ends. Nothing is sent as input; everything is
done with memory reads/writes and remote calls (inject.Remote: game threads suspended during each call).
Only J:\\GameDev\\HC-test is used (a copy; the Steam install is never touched). Helpers: hclib.py."""
import ctypes, io, os, struct, sys, time, traceback, contextlib
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
GAME = os.environ.get("HC_GAME", r"J:\GameDev\HC-test")     # HC-test2: a fresh copy (HC-test stopped starting, 2026-12-04)
CTL = os.path.join(os.environ.get("TEMP", r"J:\Tools\ghidra_home\temp"), "hc_repl")
k32 = ctypes.WinDLL("kernel32", use_last_error=True); u32 = ctypes.WinDLL("user32", use_last_error=True)
u32.CreateDesktopW.restype = wintypes.HANDLE; u32.OpenDesktopW.restype = wintypes.HANDLE
k32.CreateJobObjectW.restype = wintypes.HANDLE
DESK = os.environ.get("HC_DESK", "HCTests")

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
    p = os.path.join(GAME, "HitmanContracts.ini")
    # muted by default (test runs must be silent): the three volume keys are rewritten as 0; HC_MUTE=0 keeps them
    vols = ("SpeechVolume", "MusicVolume", "SoundEffectsVolume") if os.environ.get("HC_MUTE", "1") != "0" else ()
    keep = [l for l in open(p, encoding="latin-1").read().splitlines()
            if not l.split("=")[0].split(" ")[0] in ("DefaultScene", "Window", "Resolution", "ConsoleCmd", "DrawDll", "EnableCheats", "EnableConsole", "UseMouse") + vols]
    lines = ["DefaultScene=" + scene, "Window", "Resolution 800x600", "DrawDll RenderOpenGL.dll"] + list(extra) + \
            ["%s 0" % v for v in vols] + keep
    open(p, "w", encoding="latin-1").write("\n".join(lines) + "\n")

def start(scene):
    # HC_INI_EXTRA="EnableCheats 1;EnableConsole 1": extra ini lines (';'-separated), e.g. the pause menu's cheat page
    write_ini(scene, [l for l in os.environ.get("HC_INI_EXTRA", "").split(";") if l.strip()])
    desk = u32.OpenDesktopW(DESK, 0, False, 0x10000000) or u32.CreateDesktopW(DESK, None, None, 0, 0x10000000, None)
    if not desk: raise OSError("desktop %d" % ctypes.get_last_error())
    job = k32.CreateJobObjectW(None, None)
    info = (ctypes.c_byte * 144)(); struct.pack_into("<I", info, 16, 0x2000)      # KILL_ON_JOB_CLOSE
    k32.SetInformationJobObject(wintypes.HANDLE(job), 9, info, 144)
    si = STARTUPINFO(); si.cb = ctypes.sizeof(si); si.lpDesktop = DESK
    pi = PROCESS_INFORMATION(); exe = os.path.join(GAME, "HitmanContracts.exe")
    # HitmanContracts.exe has no Steam wrapper (plain MSVC 6 build): start it directly
    env = dict(os.environ)
    block = ctypes.create_unicode_buffer("\0".join("%s=%s" % kv for kv in sorted(env.items())) + "\0\0")
    if not k32.CreateProcessW(exe, None, None, None, False, 0x4 | 0x400, block, GAME, ctypes.byref(si), ctypes.byref(pi)):
        raise OSError("CreateProcess %d" % ctypes.get_last_error())
    k32.AssignProcessToJobObject(wintypes.HANDLE(job), pi.hProcess)
    # single-instance guard: WinMain (0x402200) does CreateMutexA("Hitboy") and quits with exit code 0 when it exists.
    # C47's hitman.exe uses the SAME name, so Contracts never starts while any C47 game (a test, the owner's) runs.
    # Rename it in this (still suspended) process only: the string at 0x758928, checked before writing.
    from mem import Proc
    gp = Proc(pi.dwProcessId)
    if gp.read(0x758928, 7) == b"Hitboy\0":
        old = wintypes.DWORD(); k32.VirtualProtectEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
        k32.VirtualProtectEx(gp.h, 0x758928, 7, 0x04, ctypes.byref(old))
        gp.write(0x758928, b"HCtest\0")
        k32.VirtualProtectEx(gp.h, 0x758928, 7, old.value, ctypes.byref(old))
    # scripted input only (hcinput.py): the game never reads the real keyboard / mouse / joystick
    import hcinput
    global INPUT_MEM
    INPUT_MEM = hcinput.install(gp)
    k32.ResumeThread(pi.hThread)
    return desk, job, pi

INPUT_MEM = 0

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
    import hcinput
    g["IN"] = hcinput.Input(p, INPUT_MEM)                         # IN.down("w") / IN.up("w") / IN.mouse(dx, dy)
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
        scene = sys.argv[sys.argv.index("--scene") + 1] if "--scene" in sys.argv else "C01-1/C01-1_MAIN.gms"
        serve(scene)
    else:
        run(sys.argv[2] if len(sys.argv) > 2 else sys.stdin.read())
