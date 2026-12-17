"""Persistent driver for Hitman: Blood Money (the J:\\GameDev\\HBM-test copy) on a hidden desktop, for RE checks of
its guard AI (tasks/notes/re-bloodmoney-ai.md). Same design as the h2-ragdoll lane's h2_repl.py.

    python bm_repl.py serve [--scene Scenes\\M01\\M01_main.gms]   # starts the game, then waits for commands
    python bm_repl.py run "<python code>"                          # runs code inside the server, prints its output

The game runs on the hidden desktop "BMTests" (never the owner's screen, keyboard or mouse) inside a job object
(kill-on-close): when the server exits only that one game process ends. No input is ever sent; everything is done
with memory reads/writes and remote calls. Only J:\\GameDev\\HBM-test is used (the Steam install is never touched).
D3D9 needs a workaround on a hidden desktop: d3d9ex_patch below."""
import ctypes, io, os, struct, sys, time, traceback, contextlib
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
GAME = r"J:\GameDev\HBM-test"
CTL = r"J:\GameDev\HBM-shots\ctl"                  # command files; never on C: (AGENTS rule 1)
k32 = ctypes.WinDLL("kernel32", use_last_error=True); u32 = ctypes.WinDLL("user32", use_last_error=True)
u32.CreateDesktopW.restype = wintypes.HANDLE; u32.OpenDesktopW.restype = wintypes.HANDLE
k32.CreateJobObjectW.restype = wintypes.HANDLE
DESK = "BMTests"
DEV_VT = [0]                                       # the game device's vtable (set by d3d9ex_patch)
DEV = [0]                                          # the game's d3d9 device
SC = [0]                                           # its implicit swap chain (BM presents through it)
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
    p = os.path.join(GAME, "HitmanBloodMoney.ini")
    keep = [l for l in open(p, encoding="latin-1").read().splitlines()
            if l.strip() and not l.split("=")[0].split(" ")[0] in ("DefaultScene", "Window", "Resolution")]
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
    pi = PROCESS_INFORMATION(); exe = os.path.join(GAME, "HitmanBloodMoney.exe")
    # like hitman2.exe: the exe's Steam wrapper loads steam.dll ("Failed to find Steam." otherwise) and asks the
    # already running Steam client; started outside Steam, steam.dll is only found through PATH (read only)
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

class MODULEENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("th32ModuleID", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                ("GlblcntUsage", wintypes.DWORD), ("ProccntUsage", wintypes.DWORD), ("modBaseAddr", ctypes.c_void_p),
                ("modBaseSize", wintypes.DWORD), ("hModule", ctypes.c_void_p), ("szModule", ctypes.c_wchar * 256),
                ("szExePath", ctypes.c_wchar * 260)]

def modbase(p, name, timeout=30):
    """Module base in the game (32-bit modules via a Toolhelp snapshot; EnumProcessModulesEx missed kernel32 right
    after start-up in some runs). Retries until the module is there."""
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    t = time.time()
    while time.time() - t < timeout:
        snap = k32.CreateToolhelp32Snapshot(0x8 | 0x10, p.pid)               # SNAPMODULE | SNAPMODULE32
        if snap and snap != wintypes.HANDLE(-1).value:
            me = MODULEENTRY32W(); me.dwSize = ctypes.sizeof(me)
            ok = k32.Module32FirstW(wintypes.HANDLE(snap), ctypes.byref(me))
            while ok:
                if me.szModule.lower() == name and (me.modBaseAddr or 0) < 0x80000000:
                    k32.CloseHandle(wintypes.HANDLE(snap)); return me.modBaseAddr
                ok = k32.Module32NextW(wintypes.HANDLE(snap), ctypes.byref(me))
            k32.CloseHandle(wintypes.HANDLE(snap))
        time.sleep(0.005)
    raise TimeoutError(name + " not loaded")

def d3d9ex_patch(p, timeout=60, pre=None):
    """On a hidden desktop Direct3DCreate9's devices fail (D3DERR_NOTAVAILABLE for HAL, REF and SW alike; BM then
    asserts = int3 = exit 0x80000003), but an IDirect3D9Ex object's plain CreateDevice works there; such a device
    refuses D3DPOOL_MANAGED resources though (INVALIDCALL; HBM-shots/d3d9_probe2.py), which made BM crash
    (0xc0000005). So, in THIS game process only:
    1. Direct3DCreate9 jumps to a stub that returns Direct3DCreate9Ex's object, then parks (Sleep loop) until we have
       pointed that object's CreateDevice (vtable slot 16) at a wrapper;
    2. the wrapper calls the real CreateDevice and parks again until we have pointed the device's resource creators
       (slots 23-27: Texture, VolumeTexture, CubeTexture, VertexBuffer, IndexBuffer) at small stubs that turn
       MANAGED into DEFAULT + D3DUSAGE_DYNAMIC (lockable), then lets the game go on.
    The vtables live in this process's copy of d3d9.dll; nothing outside the game process changes."""
    from pe_util import Bin
    va = ctypes.c_void_p
    k32.VirtualAllocEx.restype = va; k32.VirtualAllocEx.argtypes = [wintypes.HANDLE, va, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
    k32.VirtualProtectEx.argtypes = [wintypes.HANDLE, va, ctypes.c_size_t, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    P = lambda v: struct.pack("<I", v)
    def poke(addr, data):
        old = wintypes.DWORD(); k32.VirtualProtectEx(p.h, addr, len(data), 0x40, ctypes.byref(old))
        p.write(addr, data); k32.VirtualProtectEx(p.h, addr, len(data), old.value, ctypes.byref(old))
    def wait(cell, what):
        t = time.time()
        while time.time() - t < timeout:
            v = p.u32(cell)
            if v: return v
            time.sleep(0.005)
        raise TimeoutError(what)
    t0 = time.time(); base = modbase(p, "d3d9.dll", timeout)
    sysdir = os.path.join(os.environ["SystemRoot"], "SysWOW64")
    b = Bin(os.path.join(sysdir, "d3d9.dll"))
    create, create_ex = base + b.exports["Direct3DCreate9"] - b.base, base + b.exports["Direct3DCreate9Ex"] - b.base
    kb = Bin(os.path.join(sysdir, "kernel32.dll"))
    sleep = modbase(p, "kernel32.dll") + kb.exports["Sleep"] - kb.base
    mem = k32.VirtualAllocEx(p.h, None, 0x1000, 0x3000, 0x40)
    if not mem: return "VirtualAllocEx failed %d" % ctypes.get_last_error()
    obj, go1, real_cd, dev, go2 = mem + 0x800, mem + 0x804, mem + 0x808, mem + 0x80c, mem + 0x810
    def park(flag):     # cmp dword [flag],0 ; jne out ; push 1 ; mov eax,Sleep ; call eax ; jmp back to cmp
        return b"\x83\x3d" + P(flag) + b"\x00" + b"\x75\x0b" + b"\x6a\x01" + b"\xb8" + P(sleep) + b"\xff\xd0" + b"\xeb\xec"
    s1 = (b"\x6a\x00" + b"\x89\xe0" + b"\x50" + b"\xff\x74\x24\x0c"              # push 0 ; mov eax,esp ; push eax ; push [esp+0xc]
          + b"\xb8" + P(create_ex) + b"\xff\xd0"                                   # call Direct3DCreate9Ex
          + b"\x58" + b"\xa3" + P(obj) + b"\x50"                                    # pop eax ; mov [obj],eax ; push eax
          + park(go1) + b"\x58" + b"\xc2\x04\x00")                                 # (parked) pop eax ; ret 4
    s2_at = mem + 0x80
    s2 = (b"\xff\x74\x24\x1c" * 7                                                  # copy the 7 args (this .. ppDevice)
          + b"\xa1" + P(real_cd) + b"\xff\xd0"                                     # call the real CreateDevice
          + b"\x50" + b"\x8b\x44\x24\x20" + b"\x8b\x00" + b"\xa3" + P(dev)            # push hr ; eax=[ppDevice] ; [dev]=*ppDevice
          + park(go2) + b"\x58" + b"\xc2\x1c\x00")                                 # pop hr ; ret 0x1c
    assert len(park(0)) == 20                                                       # the jmp back (eb ec = -20) fits
    p.write(mem, s1); p.write(s2_at, s2)
    poke(create, b"\xe9" + struct.pack("<i", mem - (create + 5)))
    o = wait(obj, "Direct3DCreate9 never called")
    if pre: pre()                                                                   # e.g. crash_log, while the game waits
    vt = p.u32(o); p.write(real_cd, P(p.u32(vt + 16 * 4))); poke(vt + 16 * 4, P(s2_at)); p.write(go1, P(1))
    d = wait(dev, "CreateDevice never called")
    dvt = p.u32(d); at = mem + 0x100; DEV_VT[0] = dvt; DEV[0] = d
    for slot, usage, pool in ((23, 0x14, 0x1c), (24, 0x18, 0x20), (25, 0x10, 0x18), (26, 0x0c, 0x14), (27, 0x0c, 0x14)):   # [esp+n] incl. this
        real = p.u32(dvt + slot * 4)
        st = (b"\x83\x7c\x24" + bytes([pool]) + b"\x01" + b"\x75\x10"              # cmp [esp+pool],MANAGED ; jne +16
              + b"\xc7\x44\x24" + bytes([pool]) + P(0)                              # pool = DEFAULT
              + b"\x81\x4c\x24" + bytes([usage]) + P(0x200)                         # usage |= DYNAMIC
              + b"\x68" + P(real) + b"\xc3")                                        # jmp real
        p.write(at, st); poke(dvt + slot * 4, P(at)); at += 0x40
    # (no remote GetSwapChain here: its extra reference made the device unable to Reset -> BM re-inited its
    #  renderer, assert 0x488403, and unloaded the level. bmlib takes the swap chain from the renderer instead.)
    # 3. Nobody sees this desktop, so the device reports itself occluded / lost (TestCooperativeLevel, Present ->
    #    S_PRESENT_OCCLUDED / DEVICELOST); BM then never draws, re-inits its renderer (assert 0x488403) and unloads
    #    the level. Make TestCooperativeLevel (device slot 3) and both Presents (device slot 17, swap chain slot 3)
    #    report D3D_OK. The real Present still runs.
    p.write(at, b"\x33\xc0\xc2\x04\x00"); poke(dvt + 3 * 4, P(at)); at += 0x40       # xor eax,eax ; ret 4
    def ok_wrap(where, vslot, nargs):
        real = p.u32(vslot)
        st = ((b"\xff\x74\x24" + bytes([4 * nargs])) * nargs + b"\xb8" + P(real) + b"\xff\xd0"
              + b"\x33\xc0" + b"\xc2" + struct.pack("<H", 4 * nargs))
        p.write(where, st); poke(vslot, P(where))
    ok_wrap(at, dvt + 17 * 4, 5); at += 0x40
    p.write(go2, P(1))
    return "ok after %.2f s (Ex object %#x, device %#x, vtable %#x, swap chain %#x)" % (time.time() - t0, o, d, dvt, SC[0])

def crash_log(p):
    """Diagnostics: a vectored exception handler in the game that records each access violation / int3 (code,
    address, 16 stack dwords) in a ring and then pauses that thread 3 s so we can read it before the process dies.
    Returns the ring address; read it with crash_read(p, ring)."""
    from pe_util import Bin
    import inject
    va = ctypes.c_void_p
    k32.VirtualAllocEx.restype = va; k32.VirtualAllocEx.argtypes = [wintypes.HANDLE, va, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
    sysdir = os.path.join(os.environ["SystemRoot"], "SysWOW64"); kb = Bin(os.path.join(sysdir, "kernel32.dll"))
    kbase = modbase(p, "kernel32.dll"); sleep = kbase + kb.exports["Sleep"] - kb.base
    nb = Bin(os.path.join(sysdir, "ntdll.dll")); add_veh = modbase(p, "ntdll.dll") + nb.exports["RtlAddVectoredExceptionHandler"] - nb.base
    mem = k32.VirtualAllocEx(p.h, None, 0x2000, 0x3000, 0x40); ring = mem + 0x1000          # [count] + 8 x 0x50 entries
    P = lambda v: struct.pack("<I", v)
    code = (b"\x8b\x44\x24\x04" + b"\x8b\x08" + b"\x8b\x11"                       # eax=ep ; ecx=rec ; edx=code
            + b"\x81\xfa" + P(0xC0000005) + b"\x74\x0c"                           # cmp edx,AV ; je log
            + b"\x81\xfa" + P(0x80000003) + b"\x74\x04"                           # cmp edx,BP ; je log
            + b"\x31\xc0" + b"\xc2\x04\x00"                                       # xor eax,eax ; ret 4
            + b"\x60"                                                             # log: pushad
            + b"\x8b\x3d" + P(ring) + b"\x83\xe7\x07" + b"\x6b\xff\x50"             # edi=[ring]&7 ; edi*=0x50
            + b"\x81\xc7" + P(ring + 4)                                           # edi += ring+4
            + b"\x89\x17" + b"\x8b\x51\x0c" + b"\x89\x57\x04"                       # [edi]=code ; [edi+4]=address
            + b"\x8b\x48\x04" + b"\x8b\xb1\xc4\x00\x00\x00" + b"\x89\x77\x08"        # ecx=ctx ; esi=ctx.esp ; [edi+8]=esp
            + b"\x8b\x91\xb8\x00\x00\x00" + b"\x89\x57\x0c"                         # [edi+0xc]=ctx.eip
            + b"\x83\xc7\x10" + b"\xb9\x10\x00\x00\x00" + b"\xfc\xf3\xa5"            # copy 16 stack dwords (esi=esp)
            + b"\xff\x05" + P(ring)                                               # inc [ring]
            + b"\x68" + P(3000) + b"\xb8" + P(sleep) + b"\xff\xd0"                 # Sleep(3000)
            + b"\x61" + b"\x31\xc0" + b"\xc2\x04\x00")                              # popad ; return CONTINUE_SEARCH
    p.write(mem, code)
    r = inject.Remote(p).call(add_veh, (1, mem))
    return ring if r else None

def crash_read(p, ring):
    n = p.u32(ring); out = []
    for i in range(max(0, n - 8), n):
        e = p.read(ring + 4 + (i & 7) * 0x50, 0x50); c, a, esp, eip = struct.unpack_from("<4I", e)
        st = struct.unpack_from("<16I", e, 16)
        out.append("%#x at %#x eip %#x esp %#x stack-code %s" % (c, a, eip, esp, [hex(v) for v in st if 0x401000 <= v < 0x7c0000]))
    return out

def serve(scene):
    from mem import Proc
    import inject
    os.makedirs(CTL, exist_ok=True)
    for f in os.listdir(CTL): os.remove(os.path.join(CTL, f))
    desk, job, pi = start(scene)
    print("pid", pi.dwProcessId, flush=True)
    p = Proc(pi.dwProcessId)
    box = []
    pre = (lambda: box.append(crash_log(p))) if os.environ.get("BM_CRASHLOG") else None
    try: print("d3d9 patch", d3d9ex_patch(p, pre=pre), flush=True)
    except Exception as e: print("d3d9 patch failed:", e, flush=True)
    ring = box[0] if box else None
    import bm_repl as _self; _self.DEV_VT[0] = DEV_VT[0]; _self.DEV[0] = DEV[0]; _self.SC[0] = SC[0]          # serve() runs as __main__; bmlib imports bm_repl
    if ring:
        import threading
        def watch():
            seen = 0
            while k32.WaitForSingleObject(pi.hProcess, 0) != 0:
                n = p.u32(ring)
                if n > seen:
                    time.sleep(0.2)
                    for l in crash_read(p, ring)[-min(8, n - seen):]: print("crash:", l, flush=True)
                    seen = n
                time.sleep(0.02)
        threading.Thread(target=watch, daemon=True).start()
    g = {"p": p, "pid": pi.dwProcessId, "desk": desk, "struct": struct, "time": time, "os": os, "GAME": GAME,
         "inject": inject}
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
            code = wintypes.DWORD(); k32.GetExitCodeProcess(pi.hProcess, ctypes.byref(code))
            print("game exited, code 0x%x" % code.value, flush=True); open(os.path.join(CTL, "exited"), "w").close(); break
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
        scene = sys.argv[sys.argv.index("--scene") + 1] if "--scene" in sys.argv else r"Scenes\M01\M01_main.gms"
        serve(scene)
    else:
        run(sys.argv[2] if len(sys.argv) > 2 else sys.stdin.read())
