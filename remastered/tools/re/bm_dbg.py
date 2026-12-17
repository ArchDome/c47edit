"""Start Blood Money (J:\\GameDev\\HBM-test) on the hidden desktop under a minimal debugger and print where its engine
asserts (BM compiles its asserts to int3, so without a debugger the game just exits with 0x80000003).
python bm_dbg.py [scene] [seconds]   - prints each int3 / access violation (address + a few return addresses) and
continues past int3s, so one run lists every assert on the way. The game is killed at the end (our own child only)."""
import ctypes, os, struct, sys, time
from ctypes import wintypes
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bm_repl
k32 = ctypes.WinDLL("kernel32", use_last_error=True)

class EXCEPTION_RECORD(ctypes.Structure):
    _fields_ = [("Code", wintypes.DWORD), ("Flags", wintypes.DWORD), ("Rec", ctypes.c_void_p), ("Addr", ctypes.c_void_p),
                ("N", wintypes.DWORD), ("Info", ctypes.c_size_t * 15)]
class DEBUG_EVENT(ctypes.Structure):
    _fields_ = [("Code", wintypes.DWORD), ("Pid", wintypes.DWORD), ("Tid", wintypes.DWORD), ("pad", wintypes.DWORD),
                ("u", ctypes.c_byte * 160)]

def main():
    scene = sys.argv[1] if len(sys.argv) > 1 else "HitmanBloodMoney.gms"
    secs = float(sys.argv[2]) if len(sys.argv) > 2 else 60
    bm_repl.write_ini(scene)
    u32 = bm_repl.u32
    desk = u32.OpenDesktopW(bm_repl.DESK, 0, False, 0x10000000) or u32.CreateDesktopW(bm_repl.DESK, None, None, 0, 0x10000000, None)
    si = bm_repl.STARTUPINFO(); si.cb = ctypes.sizeof(si); si.lpDesktop = bm_repl.DESK
    pi = bm_repl.PROCESS_INFORMATION()
    env = dict(os.environ, SteamAppId="6860", SteamGameId="6860"); env["PATH"] = bm_repl.STEAM_DIR + ";" + env["PATH"]
    block = ctypes.create_unicode_buffer("\0".join("%s=%s" % kv for kv in sorted(env.items())) + "\0\0")
    exe = os.path.join(bm_repl.GAME, "HitmanBloodMoney.exe")
    if not k32.CreateProcessW(exe, None, None, None, False, 0x400, block, bm_repl.GAME, ctypes.byref(si), ctypes.byref(pi)):
        sys.exit("CreateProcess %d" % ctypes.get_last_error())
    print("pid", pi.dwProcessId, flush=True)
    time.sleep(float(os.environ.get("BM_ATTACH_S", "2")))        # attach after the start-up checks (they exit under a debugger)
    if not k32.DebugActiveProcess(pi.dwProcessId): sys.exit("attach failed %d" % ctypes.get_last_error())
    k32.DebugSetProcessKillOnExit(False)
    ev = DEBUG_EVENT(); t0 = time.time(); first_bp = True; seen = 0
    def rd(a, n):
        b = ctypes.create_string_buffer(n); g = ctypes.c_size_t()
        k32.ReadProcessMemory(pi.hProcess, ctypes.c_void_p(a), b, n, ctypes.byref(g)); return b.raw[:g.value]
    while time.time() - t0 < secs:
        if not k32.WaitForDebugEvent(ctypes.byref(ev), 500): continue
        cont = 0x00010002                                                    # DBG_CONTINUE
        if ev.Code == 1:                                                     # EXCEPTION_DEBUG_EVENT
            er = EXCEPTION_RECORD.from_buffer_copy(bytes(ev.u)[:ctypes.sizeof(EXCEPTION_RECORD)])
            first = struct.unpack_from("<I", bytes(ev.u), ctypes.sizeof(EXCEPTION_RECORD))[0]
            if er.Code == 0x4000001f: pass                                   # WOW64 loader breakpoint
            elif er.Code == 0x80000003 and first_bp: first_bp = False
            elif er.Code == 0x80000003:
                h = k32.OpenThread(0x1fffff, False, ev.Tid)
                ctx = (ctypes.c_byte * 0x2cc)(); struct.pack_into("<I", ctx, 0, 0x10017)  # CONTEXT_FULL (x86)
                k32.GetThreadContext(h, ctx); esp = struct.unpack_from("<I", ctx, 0xc4)[0]; ebp = struct.unpack_from("<I", ctx, 0xb4)[0]
                stack = struct.unpack("<16I", rd(esp, 64).ljust(64, b"\0"))
                rets = [hex(v) for v in stack if 0x401000 <= v < 0x7c0000][:6]
                print("int3 at %#x (stack code addrs %s)" % (er.Addr or 0, rets), flush=True)
                struct.pack_into("<I", ctx, 0xb8, (er.Addr or 0) + 1)       # step over the int3 (ignore the assert)
                k32.SetThreadContext(h, ctx)
                k32.CloseHandle(h); seen += 1
                if seen > 20: break
            else:
                if er.Code not in (0x406d1388,) and first:
                    print("exception %#x at %#x info %s" % (er.Code, er.Addr or 0, [hex(x) for x in er.Info[:2]]), flush=True)
                cont = 0x80010001                                            # DBG_EXCEPTION_NOT_HANDLED
        elif ev.Code == 5:
            print("process exited", flush=True); break
        k32.ContinueDebugEvent(ev.Pid, ev.Tid, cont)
    k32.TerminateProcess(pi.hProcess, 1)                                     # our own child only

if __name__ == "__main__":
    main()
