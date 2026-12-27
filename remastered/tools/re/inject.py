"""Call functions inside the running hitman.exe (32-bit) via a tiny injected stub + CreateRemoteThread.
Game threads are suspended while the call runs. Used to drive gsc.dll's script compiler and the console.
"""
import ctypes, struct, time
from ctypes import wintypes
from mem import Proc, k32

k32.VirtualAllocEx.restype = ctypes.c_void_p
k32.VirtualAllocEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
k32.VirtualFreeEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD]
k32.CreateRemoteThread.restype = wintypes.HANDLE
k32.CreateRemoteThread.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p]
k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
k32.OpenThread.restype = wintypes.HANDLE

class THREADENTRY32(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ThreadID", wintypes.DWORD),
                ("th32OwnerProcessID", wintypes.DWORD), ("tpBasePri", ctypes.c_long), ("tpDeltaPri", ctypes.c_long), ("dwFlags", wintypes.DWORD)]

def threads(pid):
    snap = k32.CreateToolhelp32Snapshot(0x4, 0); te = THREADENTRY32(); te.dwSize = ctypes.sizeof(te); out = []
    ok = k32.Thread32First(snap, ctypes.byref(te))
    while ok:
        if te.th32OwnerProcessID == pid: out.append(te.th32ThreadID)
        ok = k32.Thread32Next(snap, ctypes.byref(te))
    k32.CloseHandle(snap); return out

class Remote:
    def __init__(self, proc=None):
        self.p = proc or Proc()
        self.mem = k32.VirtualAllocEx(self.p.h, None, 0x10000, 0x3000, 0x40)   # RWX scratch
        if not self.mem: raise OSError("VirtualAllocEx failed")
        self.cur = self.mem + 0x1000                                             # data area; stub at mem
        self.end = self.mem + 0x10000
    def alloc(self, data):
        # When the block is full, take a NEW block - never wrap. headless keeps live data in here for the whole run
        # (its lockstep frame hook's [fn, arg] slot, stubs, key table, import hooks); the old wrap back to mem+0x1000
        # overwrote them once a test had allocated ~60 KB, and the next frame jumped into the garbage (soak test
        # 2026-12-09: 5 crashes at 0x001d1xxx = inside this block, called from renderopengl.dll's frame).
        if self.cur + len(data) > self.end:
            n = max(0x10000, (len(data) + 0xffff) & ~0xffff)
            blk = k32.VirtualAllocEx(self.p.h, None, n, 0x3000, 0x40)
            if not blk: raise OSError("VirtualAllocEx failed")
            self.cur, self.end = blk, blk + n
        a = self.cur; self.p.write(a, data); self.cur += (len(data) + 15) & ~15; return a
    def call(self, func, args=(), this=None, timeout=60):
        """thiscall/stdcall func(args...) with optional ecx=this. Returns eax."""
        res = self.alloc(bytes(4))
        code = b""
        for a in reversed(args): code += b"\x68" + struct.pack("<I", a)            # push imm32
        if this is not None: code += b"\xB9" + struct.pack("<I", this)             # mov ecx, this
        code += b"\xB8" + struct.pack("<I", func) + b"\xFF\xD0"                     # mov eax, func; call eax
        code += b"\xA3" + struct.pack("<I", res) + b"\xC2\x04\x00"                  # mov [res], eax; ret 4
        return self._run(code, res, timeout)
    def call_cdecl(self, func, args=(), timeout=60):
        """cdecl func(args...): caller cleans the stack (also varargs member functions, this = first arg)."""
        res = self.alloc(bytes(4))
        code = b""
        for a in reversed(args): code += b"\x68" + struct.pack("<I", a)
        code += b"\xB8" + struct.pack("<I", func) + b"\xFF\xD0"
        code += b"\x81\xC4" + struct.pack("<I", 4 * len(args))                     # add esp, 4*n
        code += b"\xA3" + struct.pack("<I", res) + b"\xC2\x04\x00"
        return self._run(code, res, timeout)
    def _run(self, code, res, timeout):
        self.p.write(self.mem, code)
        tids = threads(self.p.pid); hs = []
        for t in tids:
            h = k32.OpenThread(0x0002, False, t)
            if h: k32.SuspendThread(h); hs.append(h)
        try:
            rtid = wintypes.DWORD()
            th = k32.CreateRemoteThread(self.p.h, None, 0, ctypes.c_void_p(self.mem), None, 0, ctypes.byref(rtid))
            if not th: raise OSError("CreateRemoteThread failed")
            t0 = time.time(); r = 1
            while True:
                r = k32.WaitForSingleObject(th, int(min(STALL_SECS, max(0, timeout - (time.time() - t0))) * 1000))
                if r == 0 or time.time() - t0 >= timeout: break
                if not hs: continue                      # already resumed: wait on until the timeout
                # Not done after STALL_SECS (A2, 2026-12-12): if the new thread sits in an ntdll wait
                # (ZwWaitForAlertByThreadId: a heap / SRW / critical-section lock - the loader lock was free) one of
                # the game threads we just SUSPENDED holds that lock, and the call would never finish ("remote call
                # timed out" after 60 s). Resume the game threads so the owner releases it; the call then finishes
                # alongside the game, for once. A long call that is still WORKING (not in ntdll) keeps them suspended.
                rep = None
                try: rep = self.stall_report(tids, rtid.value)
                except Exception as ex: print("STALL: report failed: %s" % ex, flush=True)
                if rep and rep["remote"].lower().startswith("ntdll.dll"):
                    for h in hs: k32.ResumeThread(h); k32.CloseHandle(h)
                    hs = []
                    print("STALL: game threads resumed", flush=True)
            if r == 0 and getattr(self, "stalls", None) and not hs: print("STALL: -> the call finished", flush=True)
            k32.CloseHandle(th)
            if r != 0: raise TimeoutError("remote call timed out")
        finally:
            for h in hs: k32.ResumeThread(h); k32.CloseHandle(h)
        return self.p.u32(res)
    def free(self): k32.VirtualFreeEx(self.p.h, ctypes.c_void_p(self.mem), 0, 0x8000)

    def _stack_fn(self, mods):
        """stack(tid, depth) -> ['module+off' or 'dll!export+off', ...]: EIP, then return-address-like stack values."""
        from thread_sampler import WOW64_CONTEXT
        names = {}
        def named(a):
            """module+off, and for system DLLs the nearest export below (no symbols needed)."""
            best = max(((b, n) for b, n in mods if b <= a), default=None)
            if not best or a - best[0] > 0x1000000: return None
            b, n = best
            if n.lower() in ("ntdll.dll", "kernelbase.dll", "kernel32.dll", "win32u.dll", "user32.dll"):
                if n not in names:
                    try:
                        from pe_util import Bin
                        import os
                        pb = Bin(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "SysWOW64", n))
                        names[n] = sorted((va - pb.base, nm) for nm, va in pb.exports.items())
                    except Exception: names[n] = []
                below = [x for x in names[n] if x[0] <= a - b]
                if below: return "%s!%s+%#x" % (n, below[-1][1], a - b - below[-1][0])
            return "%s+%#x" % (n, a - b)
        def stack(tid, depth=48):
            h = k32.OpenThread(0x0008 | 0x0040, False, tid)
            if not h: return []
            try:
                c = WOW64_CONTEXT(); c.ContextFlags = 0x00010000 | 0x01
                if not k32.Wow64GetThreadContext(h, ctypes.byref(c)): return []
                out = [named(c.Eip)]
                try: raw = struct.unpack("<%dI" % depth, self.p.read(c.Esp, 4 * depth))
                except OSError: raw = ()
                out += [x for x in (named(v) for v in raw) if x]
                return out[:12]
            finally: k32.CloseHandle(h)
        return stack

    def thread_stacks(self):
        """{tid: stack} for every thread of the game (diagnostics for a game that hangs)."""
        mods = sorted((b, n) for n, b in self.p.modules().items())
        st = self._stack_fn(mods)
        return {t: st(t) for t in threads(self.p.pid)}

    def stall_report(self, tids, rtid):
        """A remote call has not finished after STALL_SECS: print the loader lock's owner (PEB32 +0xa0 ->
        RTL_CRITICAL_SECTION: +4 LockCount, +0xc OwningThread), whether we suspended it, and where the remote thread
        and the owner are (EIP as module+offset). Kept in self.stalls for tests."""
        from thread_sampler import WOW64_CONTEXT
        nt = ctypes.windll.ntdll
        peb = ctypes.c_uint64()
        nt.NtQueryInformationProcess(self.p.h, 26, ctypes.byref(peb), 8, None)     # ProcessWow64Information = PEB32
        ll = self.p.u32(peb.value + 0xa0)
        lock_count, owner = struct.unpack("<iI", self.p.read(ll + 4, 8)[:4] + self.p.read(ll + 0xc, 4))
        mods = sorted((b, n) for n, b in self.p.modules().items())
        def where(tid):
            h = k32.OpenThread(0x0008 | 0x0040, False, tid)
            if not h: return "?"
            try:
                c = WOW64_CONTEXT(); c.ContextFlags = 0x00010000 | 0x01
                if not k32.Wow64GetThreadContext(h, ctypes.byref(c)): return "?"
                best = max(((b, n) for b, n in mods if b <= c.Eip), default=None)
                return "%s+%#x" % (best[1], c.Eip - best[0]) if best else "%#x" % c.Eip
            finally: k32.CloseHandle(h)
        stack = self._stack_fn(mods)
        rep = {"owner": owner, "owner_suspended": owner in tids, "lock_count": lock_count,
               "remote": where(rtid), "owner_at": where(owner) if owner else "-", "stack": stack(rtid)}
        self.stalls = getattr(self, "stalls", []) + [rep]
        print("STALL: remote call > %ss: loader lock owner tid %d (%s), LockCount %d; remote thread at %s; owner at %s"
              % (STALL_SECS, owner, "suspended by us" if rep["owner_suspended"] else "not ours" if owner else "free",
                 lock_count, rep["remote"], rep["owner_at"]), flush=True)
        print("STALL: remote thread stack %s" % " < ".join(rep["stack"]), flush=True)
        return rep

STALL_SECS = 2       # a remote call slower than this is stalled (normal calls take milliseconds): report + resume
