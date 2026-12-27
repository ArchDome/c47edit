"""Start-up loop (startup-death-1224): start a game N times the way the tests that died at start do, close it, count the deaths.
    python tools/scratch/startup_loop.py N theme|gfx|level [hold-frames]
theme = test_saves_load_theme's start (menu, own profile, the install's ASI loader + all its plugins, c47menu copy), gfx = the
graphics tests' (menu, unique window class, c47gfx injected), level = C1_2 with c47gfx. One game slot, taken once and held
for the whole loop (so the queue is waited for once); not RUN_ALONE.
At an access violation inside one of our plugins the crash catcher's hook (the game is stopped then) notes the page
protection at the fault address and where every other thread is (module + offset of its eip and of the return addresses
on its stack): who took the page away."""
import os, sys, time, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); W = os.path.dirname(TOOLS)
N = int(sys.argv[1]); SHAPE = sys.argv[2]; HOLD = int(sys.argv[3]) if len(sys.argv) > 3 else 30
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
os.environ["C47_CRASHLOG"] = "1"                     # as under run_all: the crash catcher (a debugger thread) on every game
import ctypes, struct
import headless, watch, inject
k32 = ctypes.windll.kernel32

def all_modules(pid):
    """Every module with base, size and folder (mem.modules() keeps ONE base per file name: a second c47menu.asi - the
    harness's copy beside the ASI loader's - showed as a bare address)."""
    psapi = ctypes.windll.psapi
    hp = k32.OpenProcess(0x0410, False, pid); out = []
    arr = (ctypes.c_void_p * 1024)(); need = ctypes.c_ulong()
    if psapi.EnumProcessModulesEx(hp, arr, ctypes.sizeof(arr), ctypes.byref(need), 0x03):
        class MI(ctypes.Structure): _fields_ = [("base", ctypes.c_void_p), ("size", ctypes.c_ulong), ("entry", ctypes.c_void_p)]
        for i in range(min(1024, need.value // ctypes.sizeof(ctypes.c_void_p))):
            h = arr[i]
            if not h or h > 0xffffffff: continue
            mi = MI(); name = ctypes.create_unicode_buffer(520)
            psapi.GetModuleInformation(hp, ctypes.c_void_p(h), ctypes.byref(mi), ctypes.sizeof(mi))
            psapi.GetModuleFileNameExW(hp, ctypes.c_void_p(h), name, 520)
            p = name.value.replace("\\", "/").split("/")
            out.append((h, mi.size or 0x10000, "/".join(p[-2:]).lower()))
    k32.CloseHandle(hp); return out

def where(a, mods):
    if isinstance(mods, list):
        for b, n, name in mods:
            if b <= a < b + n: return "%s+0x%x" % (name, a - b)
        return "%08x" % a
    for n, b in sorted(mods.items(), key=lambda kv: -kv[1]):
        if b <= a < b + 0x400000: return "%s+0x%x" % (n, a - b)
    return "%08x" % a

def hook(pid, e):
    """catch_crash on_exception: the process is stopped. Only for access violations in c47*.asi / with nobody to handle."""
    mods = e.get("modules") or {}
    at = where(e["addr"], mods)
    if e["code"] != 0xC0000005 or not (at.startswith("c47") or not e["first_chance"]): return None
    try:
        full = all_modules(pid)
        if full: mods = full
    except Exception as ex: print("    all_modules:", ex, flush=True)
    out = ["fault %s, %s address %08x" % (at, {0: "read", 1: "write", 8: "execute"}.get((e["info"] or [9])[0], "?"), (e["info"] or [0, 0])[-1])]
    hp = k32.OpenProcess(0x0410, False, pid)
    import mem
    mbi = mem.MEMORY_BASIC_INFORMATION()
    if len(e["info"]) > 1 and k32.VirtualQueryEx(hp, ctypes.c_void_p(e["info"][1]), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        out.append("page now: protect %#x, at allocation %#x, state %#x, type %#x" % (mbi.Protect, mbi.AllocationProtect, mbi.State, mbi.Type))
    for tid in inject.threads(pid):
        h = k32.OpenThread(0x0008 | 0x0040, False, tid)
        if not h: continue
        c = watch.WOW64_CONTEXT(); c.ContextFlags = 0x00010000 | 0x01 | 0x02
        if k32.Wow64GetThreadContext(h, ctypes.byref(c)):
            buf = ctypes.create_string_buffer(4 * 96); got = ctypes.c_size_t()
            k32.ReadProcessMemory(hp, ctypes.c_void_p(c.Esp), buf, 4 * 96, ctypes.byref(got))
            refs = []
            for v in struct.unpack("<96I", buf.raw):
                w = where(v, mods)
                if "+" in w and "hitman.exe+0x" not in w and w not in refs: refs.append(w)
            out.append("thread %d%s eip %s stack %s" % (tid, " (FAULTED)" if tid == e["thread"] else "", where(c.Eip, mods), " ".join(refs[:14])))
        k32.CloseHandle(h)
    k32.CloseHandle(hp)
    return out
PL = os.path.join(W, "mod", "assets", "plugins")
ok = bad = 0; ready = []
place = headless._Slots.acquire(); os.environ["C47_NO_SLOTS"] = "1"; t_all = time.time()
for i in range(N):
    t0 = time.time(); g = None; ev = []
    try:
        if SHAPE == "theme":
            g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=[os.path.join(PL, "c47menu.asi")], sound=True,
                              crash=ev, crash_hook=hook)
        elif SHAPE == "gfx":
            g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, plugins=[os.path.join(PL, "c47gfx.asi")])
        else:
            g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[os.path.join(PL, "c47gfx.asi")])
        t1 = time.time(); g.step(HOLD)
        ok += 1; ready.append(t1 - g._t_resume)
        print("%3d ok   first frame %.1f s after the process start (%.1f s with the slot wait), pid %d" % (i, t1 - g._t_resume, t1 - t0, g.pid), flush=True)
    except BaseException as e:
        bad += 1; print("%3d DEAD after %.1f s: %s: %s" % (i, time.time() - t0, type(e).__name__, e), flush=True)
        traceback.print_exc(limit=-3)
        for x in ev:
            if isinstance(x, dict) and x.get("extra"):
                print("    " + ("\n    ".join(x["extra"]) if isinstance(x["extra"], list) else str(x["extra"])), flush=True)
        if isinstance(e, KeyboardInterrupt): break
    finally:
        if g is not None:
            try: g.close()
            except Exception as e: print("    close:", e, flush=True)
os.environ.pop("C47_NO_SLOTS", None); headless._Slots.release(place)
ready.sort()
print("SUMMARY shape %s: %d ok, %d dead of %d in %.0f s; first frame after median %.1f s, max %.1f s" % (SHAPE, ok, bad, ok + bad,
      time.time() - t_all, ready[len(ready) // 2] if ready else 0, ready[-1] if ready else 0), flush=True)
