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
    def alloc(self, data):
        if self.cur + len(data) > self.mem + 0x10000: self.cur = self.mem + 0x1000     # wrap (scratch only)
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
            th = k32.CreateRemoteThread(self.p.h, None, 0, ctypes.c_void_p(self.mem), None, 0, None)
            if not th: raise OSError("CreateRemoteThread failed")
            r = k32.WaitForSingleObject(th, timeout * 1000); k32.CloseHandle(th)
            if r != 0: raise TimeoutError("remote call timed out")
        finally:
            for h in hs: k32.ResumeThread(h); k32.CloseHandle(h)
        return self.p.u32(res)
    def free(self): k32.VirtualFreeEx(self.p.h, ctypes.c_void_p(self.mem), 0, 0x8000)
