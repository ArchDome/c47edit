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

def watch(pid, addr, size=4, kind="rw", secs=2.0, max_hits=200000):
    """{eip_after_access: count} for accesses to [addr, addr+size) during `secs` of wall time.
    kind: "w" writes only, "rw"/"r" reads+writes (x86 has no read-only data breakpoint), "x" execution."""
    if not k32.DebugActiveProcess(pid): raise OSError("DebugActiveProcess failed %d" % k32.GetLastError())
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
                    hits[eip] = hits.get(eip, 0) + 1; n += 1
                elif c in (0x80000003, 0x4000001F):               # attach breakpoint (native / WOW64)
                    pass
                else:
                    status = 0x80010001                           # DBG_EXCEPTION_NOT_HANDLED
            elif code == 5:                                       # EXIT_PROCESS
                break
            k32.ContinueDebugEvent(ev.dwProcessId, ev.dwThreadId, status)
    finally:
        # clear the breakpoints while still attached, then drain hits that were already in flight: a single-step
        # exception that arrives after detaching kills the game
        for t in inject.threads(pid): _set_dr(t, None, size, kind)
        quiet = time.time()
        while time.time() - quiet < 0.3:
            if k32.WaitForDebugEvent(ctypes.byref(ev), 50):
                k32.ContinueDebugEvent(ev.dwProcessId, ev.dwThreadId, 0x00010002); quiet = time.time()
        k32.DebugActiveProcessStop(pid)
    return hits
