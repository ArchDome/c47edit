"""Who touches this address? Hardware-breakpoint watcher for the 32-bit game (from 64-bit Python).

    from headless import Game; from watch import watch
    g = Game("C1_4")
    hits = watch(g.pid, g.sysinterface() + 0x19, size=4, kind="r", secs=2)   # {eip_after_access: count}

Attaches as a debugger (DebugActiveProcess), puts a data breakpoint (DR0, read/write or write) on every thread
via Wow64Get/SetThreadContext, counts the EIP of each hit (the instruction AFTER the access), then clears the
breakpoints and detaches (the game keeps running). New threads created while watching are not covered.
"""
import ctypes, time
from ctypes import wintypes
k32 = ctypes.windll.kernel32
import inject

class FLOATING_SAVE_AREA(ctypes.Structure):
    _fields_ = [("ControlWord", wintypes.DWORD), ("StatusWord", wintypes.DWORD), ("TagWord", wintypes.DWORD),
                ("ErrorOffset", wintypes.DWORD), ("ErrorSelector", wintypes.DWORD), ("DataOffset", wintypes.DWORD),
                ("DataSelector", wintypes.DWORD), ("RegisterArea", ctypes.c_byte * 80), ("Cr0NpxState", wintypes.DWORD)]

class WOW64_CONTEXT(ctypes.Structure):
    _fields_ = [("ContextFlags", wintypes.DWORD), ("Dr0", wintypes.DWORD), ("Dr1", wintypes.DWORD), ("Dr2", wintypes.DWORD),
                ("Dr3", wintypes.DWORD), ("Dr6", wintypes.DWORD), ("Dr7", wintypes.DWORD), ("FloatSave", FLOATING_SAVE_AREA),
                ("SegGs", wintypes.DWORD), ("SegFs", wintypes.DWORD), ("SegEs", wintypes.DWORD), ("SegDs", wintypes.DWORD),
                ("Edi", wintypes.DWORD), ("Esi", wintypes.DWORD), ("Ebx", wintypes.DWORD), ("Edx", wintypes.DWORD),
                ("Ecx", wintypes.DWORD), ("Eax", wintypes.DWORD), ("Ebp", wintypes.DWORD), ("Eip", wintypes.DWORD),
                ("SegCs", wintypes.DWORD), ("EFlags", wintypes.DWORD), ("Esp", wintypes.DWORD), ("SegSs", wintypes.DWORD),
                ("ExtendedRegisters", ctypes.c_byte * 512)]

WOW64_CONTEXT_DEBUG_REGISTERS = 0x00010000 | 0x10
WOW64_CONTEXT_CONTROL = 0x00010000 | 0x01

class EXCEPTION_RECORD(ctypes.Structure):
    _fields_ = [("ExceptionCode", wintypes.DWORD), ("ExceptionFlags", wintypes.DWORD), ("ExceptionRecord", ctypes.c_void_p),
                ("ExceptionAddress", ctypes.c_void_p), ("NumberParameters", wintypes.DWORD),
                ("ExceptionInformation", ctypes.c_size_t * 15)]

class DEBUG_EVENT(ctypes.Structure):
    _fields_ = [("dwDebugEventCode", wintypes.DWORD), ("dwProcessId", wintypes.DWORD), ("dwThreadId", wintypes.DWORD),
                ("pad", wintypes.DWORD), ("u", ctypes.c_byte * 160)]

k32.WaitForDebugEvent.argtypes = [ctypes.POINTER(DEBUG_EVENT), wintypes.DWORD]
k32.ContinueDebugEvent.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.DWORD]
k32.OpenThread.restype = wintypes.HANDLE

def _continue(ev, status):
    """ContinueDebugEvent, closing the file handle Windows opens for the debugger with CREATE_PROCESS (3) and LOAD_DLL (6)
    (hFile, first member of both; the debugger owns it). Left open, the test's own process held every DLL the game
    loaded until it exited: under C47_CRASHLOG=1 test_footstep_audibility could not put the test install's dsound.dll
    back after its game had closed (PermissionError for 3 minutes, mutate 12-23)."""
    if ev.dwDebugEventCode in (3, 6):
        h = ctypes.c_void_p.from_buffer_copy(bytes(ev.u)[:ctypes.sizeof(ctypes.c_void_p)]).value
        if h: k32.CloseHandle(ctypes.c_void_p(h))
    return k32.ContinueDebugEvent(ev.dwProcessId, ev.dwThreadId, status)

def _set_dr(tid, addr, size, kind):
    h = k32.OpenThread(0x0008 | 0x0010 | 0x0002, False, tid)      # GET_CONTEXT | SET_CONTEXT | SUSPEND_RESUME
    if not h: return False
    try:
        k32.SuspendThread(h)
        c = WOW64_CONTEXT(); c.ContextFlags = WOW64_CONTEXT_DEBUG_REGISTERS
        if not k32.Wow64GetThreadContext(h, ctypes.byref(c)): return False
        if addr is None:
            c.Dr0 = 0; c.Dr7 &= ~0x000F0003
        else:
            rw = {"w": 0b01, "rw": 0b11, "r": 0b11, "x": 0b00}[kind]
            ln = {1: 0b00, 2: 0b01, 4: 0b11}[size]
            c.Dr0 = addr; c.Dr7 = (c.Dr7 & ~0x000F0003) | 0x1 | (rw << 16) | (ln << 18)
        c.ContextFlags = WOW64_CONTEXT_DEBUG_REGISTERS
        return bool(k32.Wow64SetThreadContext(h, ctypes.byref(c)))
    finally:
        k32.ResumeThread(h); k32.CloseHandle(h)

def _bp_hit(pid, hp, tid, addr, fn, out):
    """Execution breakpoint hit check for catch_crash: if this thread stopped at `addr`, call fn(pid, ctx) and step
    over it (resume flag). Returns True when it was our breakpoint."""
    h = k32.OpenThread(0x0008 | 0x0010, False, tid)
    ctx = WOW64_CONTEXT(); ctx.ContextFlags = 0x00010000 | 0x01 | 0x02 | 0x10
    ours = False
    if h and k32.Wow64GetThreadContext(h, ctypes.byref(ctx)) and ctx.Eip == addr:
        ours = True
        try: out.append({"bp": fn(pid, ctx)})
        except Exception as ex: out.append({"bp": "breakpoint callback failed: %s" % ex})
        ctx.EFlags |= 0x10000; ctx.Dr6 = 0
        k32.Wow64SetThreadContext(h, ctypes.byref(ctx))
    if h: k32.CloseHandle(h)
    return ours

def catch_crash(pid, out, secs=120.0, stack=24, on_exception=None, breakpoint=None, on_load=None):
    """Debugger loop for a whole run: appends every exception the game raises to `out` as dicts
    {code, addr, first_chance, t, stack: [u32...], regs, thread, modules}, plus {"exit": True, "exit_code", t} when the
    process ends.
    First-chance exceptions are passed back to the game (its own handlers run). Run it in a thread that attached
    before the process got far (e.g. Game(..., crash=list) starts it while the process is still suspended)."""
    import struct as _s
    if not k32.DebugActiveProcess(pid): out.append({"error": "DebugActiveProcess %d" % k32.GetLastError()}); return
    k32.DebugSetProcessKillOnExit(False)
    hp = k32.OpenProcess(0x0010, False, pid)
    ev = DEBUG_EVENT(); end = time.time() + secs
    if breakpoint:                                            # (address, fn(pid, ctx)) - DR0 on every thread
        for t in inject.threads(pid): _set_dr(t, breakpoint[0], 1, "x")
    try:
        while time.time() < end:
            if not k32.WaitForDebugEvent(ctypes.byref(ev), 200): continue
            status = 0x00010002
            if ev.dwDebugEventCode == 2 and breakpoint:     # CREATE_THREAD: arm it too
                _set_dr(ev.dwThreadId, breakpoint[0], 1, "x")
            if ev.dwDebugEventCode == 6 and on_load:        # LOAD_DLL: the module is mapped, none of its code ran yet
                try: on_load(pid, _s.unpack_from("<Q", bytes(ev.u), 8)[0])
                except Exception as ex: out.append({"error": "on_load: %s" % ex})
            if ev.dwDebugEventCode == 1:
                rec = EXCEPTION_RECORD.from_buffer_copy(bytes(ev.u)[:ctypes.sizeof(EXCEPTION_RECORD)])
                c = rec.ExceptionCode
                if c in (0x80000004, 0x4000001E) and breakpoint:
                    _bp_hit(pid, hp, ev.dwThreadId, breakpoint[0], breakpoint[1], out)
                elif c in (0x80000003, 0x4000001F, 0x80000004, 0x4000001E):
                    pass                                      # breakpoints / single steps (attach, other tools)
                else:
                    h = k32.OpenThread(0x0008, False, ev.dwThreadId)
                    ctx = WOW64_CONTEXT(); ctx.ContextFlags = 0x00010000 | 0x01 | 0x02
                    stk = []; regs = {}
                    if h and k32.Wow64GetThreadContext(h, ctypes.byref(ctx)):
                        buf = ctypes.create_string_buffer(4 * stack); got = ctypes.c_size_t()
                        k32.ReadProcessMemory(hp, ctypes.c_void_p(ctx.Esp), buf, 4 * stack, ctypes.byref(got))
                        stk = list(_s.unpack("<%dI" % stack, buf.raw))
                        regs = {r: getattr(ctx, r) for r in ("Eax", "Ebx", "Ecx", "Edx", "Esi", "Edi", "Ebp", "Esp", "Eip")}
                        for r in ("Eax", "Esi", "Edi"):                     # what the registers point at
                            b2 = ctypes.create_string_buffer(64); g2 = ctypes.c_size_t()
                            if k32.ReadProcessMemory(hp, ctypes.c_void_p(regs[r]), b2, 64, ctypes.byref(g2)):
                                regs["[" + r + "]"] = list(_s.unpack("<16I", b2.raw))
                    if h: k32.CloseHandle(h)
                    info = [rec.ExceptionInformation[i] for i in range(min(rec.NumberParameters, 2))]
                    try:
                        from mem import Proc as _P
                        mods = _P(pid).modules()
                    except Exception: mods = {}
                    # EXCEPTION_DEBUG_INFO.dwFirstChance follows the (native, 152-byte) record: 1 = the game's own handlers
                    # have not seen it yet (most are handled: IsBadReadPtr's probe faults), 0 = nothing handled it (a crash)
                    first = _s.unpack_from("<I", bytes(ev.u), ctypes.sizeof(EXCEPTION_RECORD))[0] != 0
                    out.append({"code": c, "addr": rec.ExceptionAddress or 0, "info": info, "stack": stk, "regs": regs,
                                "thread": ev.dwThreadId, "modules": mods, "first_chance": first, "t": time.time()})
                    if on_exception:                                # inspect the stopped process
                        try: out[-1]["extra"] = on_exception(pid, out[-1])
                        except Exception as ex: out[-1]["extra"] = "on_exception failed: %s" % ex
                    status = 0x80010001                       # not handled: let the game's handlers see it
            elif ev.dwDebugEventCode == 5:
                out.append({"exit": True, "exit_code": _s.unpack_from("<I", bytes(ev.u), 0)[0], "t": time.time()})   # EXIT_PROCESS_DEBUG_INFO
                _continue(ev, status); break
            _continue(ev, status)
    finally:
        try: k32.DebugActiveProcessStop(pid)
        except Exception: pass
        k32.CloseHandle(hp)

def trace_calls(pid, func, nargs=4, secs=2.0, max_hits=2000, deref=None, regs=False):
    """Calls of the function at `func` during `secs`: list of (return_address, [stack args as raw u32], ecx).
    Execution breakpoint (DR0) on its first instruction; each hit reads [esp] and the arguments, then continues with
    the resume flag set so the instruction runs once.
    deref=(arg_index, nbytes): also read nbytes at that pointer argument at call time -> 4th item of each tuple
    (arg_index -1 = the raw stack at esp, e.g. to walk past a C runtime wrapper).
    regs=True: also a dict of ebx/esi/edi/ebp/eax/edx/esp as the last item (works on any instruction, not only entries)."""
    if not k32.DebugActiveProcess(pid): raise OSError("DebugActiveProcess failed %d" % k32.GetLastError())
    k32.DebugSetProcessKillOnExit(False)
    hp = k32.OpenProcess(0x0010, False, pid)                       # PROCESS_VM_READ
    def rd(a, n):
        buf = ctypes.create_string_buffer(n); got = ctypes.c_size_t()
        k32.ReadProcessMemory(hp, ctypes.c_void_p(a), buf, n, ctypes.byref(got)); return buf.raw
    import struct
    calls = []
    for t in inject.threads(pid): _set_dr(t, func, 1, "x")
    ev = DEBUG_EVENT(); end = time.time() + secs
    try:
        while time.time() < end and len(calls) < max_hits:
            if not k32.WaitForDebugEvent(ctypes.byref(ev), 100):
                continue
            status = 0x00010002
            if ev.dwDebugEventCode == 1:
                rec = EXCEPTION_RECORD.from_buffer_copy(bytes(ev.u)[:ctypes.sizeof(EXCEPTION_RECORD)])
                c = rec.ExceptionCode
                if c in (0x80000004, 0x4000001E):
                    h = k32.OpenThread(0x0008 | 0x0010, False, ev.dwThreadId)
                    ctx = WOW64_CONTEXT(); ctx.ContextFlags = 0x00010000 | 0x01 | 0x02 | 0x10   # CONTROL|INTEGER|DEBUG
                    if h and k32.Wow64GetThreadContext(h, ctypes.byref(ctx)):
                        if ctx.Eip == func:
                            raw = rd(ctx.Esp, 4 + 4 * nargs)
                            v = struct.unpack("<%dI" % (1 + nargs), raw)
                            extra = (rd(ctx.Esp, deref[1]) if deref[0] == -1 else rd(v[1 + deref[0]], deref[1])) if deref else None
                            calls.append((v[0], list(v[1:]), ctx.Ecx) + ((extra,) if deref else ())
                                         + (({"ebx": ctx.Ebx, "esi": ctx.Esi, "edi": ctx.Edi, "ebp": ctx.Ebp, "eax": ctx.Eax,
                                              "edx": ctx.Edx, "esp": ctx.Esp},) if regs else ()))
                        ctx.EFlags |= 0x10000                     # RF: run the instruction without re-trapping
                        ctx.Dr6 = 0
                        k32.Wow64SetThreadContext(h, ctypes.byref(ctx))
                    if h: k32.CloseHandle(h)
                elif c in (0x80000003, 0x4000001F):
                    pass
                else:
                    status = 0x80010001
            elif ev.dwDebugEventCode == 5:
                break
            _continue(ev, status)
    finally:
        for t in inject.threads(pid): _set_dr(t, None, 1, "x")
        # drain pending events until 0.3 s pass without one - but at most 3 s in all: a game that raises debug events
        # non-stop (e.g. every frame) kept this loop alive forever and hung the test (2026-11-30, 900 s timeouts)
        quiet = time.time(); hard_end = quiet + 3.0; kinds = {}
        while time.time() - quiet < 0.3 and time.time() < hard_end:
            if k32.WaitForDebugEvent(ctypes.byref(ev), 50):
                kinds[ev.dwDebugEventCode] = kinds.get(ev.dwDebugEventCode, 0) + 1
                st = 0x00010002                                   # DBG_CONTINUE: breakpoints / single steps (ours)
                if ev.dwDebugEventCode == 1:
                    code = EXCEPTION_RECORD.from_buffer_copy(bytes(ev.u)[:ctypes.sizeof(EXCEPTION_RECORD)]).ExceptionCode
                    # any OTHER exception goes back to the game's own handlers - "continue" re-ran the faulting
                    # instruction forever (109k events in 3 s, then the game died; 2026-11-30)
                    if code not in (0x80000003, 0x80000004, 0x4000001E, 0x4000001F): st = 0x80010001
                _continue(ev, st); quiet = time.time()
        if time.time() >= hard_end: print("watch: debug events kept coming while detaching: %s" % kinds, flush=True)
        k32.DebugActiveProcessStop(pid)
        k32.CloseHandle(hp)
    return calls

def watch(pid, addr, size=4, kind="rw", secs=2.0, max_hits=200000, stack=0):
    """{eip_after_access: count} for accesses to [addr, addr+size) during `secs` of wall time.
    kind: "w" writes only, "rw"/"r" reads+writes (x86 has no read-only data breakpoint), "x" execution.
    stack=n: keys become (eip, (n dwords at esp)) - e.g. return addresses when the access is in a small helper."""
    if not k32.DebugActiveProcess(pid): raise OSError("DebugActiveProcess failed %d" % k32.GetLastError())
    hp = k32.OpenProcess(0x0010, False, pid) if stack else None
    k32.DebugSetProcessKillOnExit(False)
    hits = {}; tids = inject.threads(pid)
    for t in tids: _set_dr(t, addr, size, kind)
    ev = DEBUG_EVENT(); end = time.time() + secs; n = 0
    try:
        while time.time() < end and n < max_hits:
            if not k32.WaitForDebugEvent(ctypes.byref(ev), 100):
                continue
            status = 0x00010002                                   # DBG_CONTINUE
            code = ev.dwDebugEventCode
            if code == 1:                                         # EXCEPTION_DEBUG_EVENT
                rec = EXCEPTION_RECORD.from_buffer_copy(bytes(ev.u)[:ctypes.sizeof(EXCEPTION_RECORD)])
                c = rec.ExceptionCode
                if c in (0x80000004, 0x4000001E):                 # single step (native / WOW64) = our breakpoint
                    eip = rec.ExceptionAddress or 0
                    key = eip
                    if stack:
                        th = k32.OpenThread(0x0008, False, ev.dwThreadId)
                        ctx = WOW64_CONTEXT(); ctx.ContextFlags = WOW64_CONTEXT_CONTROL
                        if th and k32.Wow64GetThreadContext(th, ctypes.byref(ctx)):
                            buf = ctypes.create_string_buffer(4 * stack); got = ctypes.c_size_t()
                            k32.ReadProcessMemory(hp, ctypes.c_void_p(ctx.Esp), buf, 4 * stack, ctypes.byref(got))
                            import struct as _s
                            key = (eip, _s.unpack("<%dI" % stack, buf.raw))
                        if th: k32.CloseHandle(th)
                    hits[key] = hits.get(key, 0) + 1; n += 1
                elif c in (0x80000003, 0x4000001F):               # attach breakpoint (native / WOW64)
                    pass
                else:
                    status = 0x80010001                           # DBG_EXCEPTION_NOT_HANDLED
            elif code == 5:                                       # EXIT_PROCESS
                break
            _continue(ev, status)
    finally:
        # clear the breakpoints while still attached, then drain hits that were already in flight: a single-step
        # exception that arrives after detaching kills the game
        for t in inject.threads(pid): _set_dr(t, None, size, kind)
        # drain pending events until 0.3 s pass without one - but at most 3 s in all: a game that raises debug events
        # non-stop (e.g. every frame) kept this loop alive forever and hung the test (2026-11-30, 900 s timeouts)
        quiet = time.time(); hard_end = quiet + 3.0; kinds = {}
        while time.time() - quiet < 0.3 and time.time() < hard_end:
            if k32.WaitForDebugEvent(ctypes.byref(ev), 50):
                kinds[ev.dwDebugEventCode] = kinds.get(ev.dwDebugEventCode, 0) + 1
                st = 0x00010002                                   # DBG_CONTINUE: breakpoints / single steps (ours)
                if ev.dwDebugEventCode == 1:
                    code = EXCEPTION_RECORD.from_buffer_copy(bytes(ev.u)[:ctypes.sizeof(EXCEPTION_RECORD)]).ExceptionCode
                    # any OTHER exception goes back to the game's own handlers - "continue" re-ran the faulting
                    # instruction forever (109k events in 3 s, then the game died; 2026-11-30)
                    if code not in (0x80000003, 0x80000004, 0x4000001E, 0x4000001F): st = 0x80010001
                _continue(ev, st); quiet = time.time()
        if time.time() >= hard_end: print("watch: debug events kept coming while detaching: %s" % kinds, flush=True)
        k32.DebugActiveProcessStop(pid)
        if hp: k32.CloseHandle(hp)
    return hits
