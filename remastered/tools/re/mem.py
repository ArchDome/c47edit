"""Read/write memory of the running 32-bit hitman.exe from 64-bit Python."""
import ctypes, struct, subprocess
from ctypes import wintypes
k32 = ctypes.windll.kernel32; psapi = ctypes.windll.psapi
k32.OpenProcess.restype = wintypes.HANDLE
k32.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
psapi.EnumProcessModulesEx.argtypes = [wintypes.HANDLE, ctypes.POINTER(ctypes.c_void_p), wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.DWORD]
psapi.GetModuleBaseNameW.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.LPWSTR, wintypes.DWORD]

def game_pid():
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq hitman.exe", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout
    for l in out.splitlines():
        if "hitman" in l.lower(): return int(l.split(",")[1].strip('"'))
    raise SystemExit("game not running")

class Proc:
    def __init__(self, pid=None):
        self.pid = pid or game_pid()
        self.h = k32.OpenProcess(0x1F0FFF, False, self.pid)
        if not self.h: raise SystemExit("OpenProcess failed")
    def modules(self):
        arr = (ctypes.c_void_p * 1024)(); need = wintypes.DWORD()
        psapi.EnumProcessModulesEx(self.h, arr, ctypes.sizeof(arr), ctypes.byref(need), 0x01)  # LIST_MODULES_32BIT
        out = {}
        for i in range(need.value // ctypes.sizeof(ctypes.c_void_p)):
            buf = ctypes.create_unicode_buffer(260); psapi.GetModuleBaseNameW(self.h, arr[i], buf, 260)
            out[buf.value.lower()] = arr[i]
        return out
    def read(self, addr, n):
        buf = ctypes.create_string_buffer(n); got = ctypes.c_size_t()
        if not k32.ReadProcessMemory(self.h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got)):
            raise OSError("read failed at %x (%s)" % (addr, self.region_info(addr)))
        return buf.raw[:got.value]
    def region_info(self, addr):
        """For read errors: what the memory at addr is now (freed / reserved / its protection) + the error code -
        e.g. the harness's own scratch area (inject.Remote, ~0x1d0000) became unreadable in a live game (2026-11-30,
        test_shop_buy / soak C2_1); this says whether the game freed it or changed its protection."""
        err = k32.GetLastError()
        m = MEMORY_BASIC_INFORMATION()                     # (declared below, module level)
        if not k32.VirtualQueryEx(self.h, ctypes.c_void_p(addr), ctypes.byref(m), ctypes.sizeof(m)):
            return "VirtualQueryEx failed; read error %d" % err
        state = {0x1000: "committed", 0x2000: "reserved", 0x10000: "FREE"}.get(m.State, hex(m.State))
        return "region %x+%x %s, protect %#x (alloc %#x), type %#x, read error %d" % (
            m.BaseAddress or 0, m.RegionSize, state, m.Protect, m.AllocationProtect, m.Type, err)
    def u32(self, addr): return struct.unpack("<I", self.read(addr, 4))[0]
    def write(self, addr, data):
        got = ctypes.c_size_t()
        if not k32.WriteProcessMemory(self.h, ctypes.c_void_p(addr), data, len(data), ctypes.byref(got)): raise OSError("write failed")
    def cstr(self, addr, n=256):
        b = self.read(addr, n); return b.split(b"\0")[0].decode("latin-1")

class MEMORY_BASIC_INFORMATION(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p), ("AllocationProtect", wintypes.DWORD),
                ("PartitionId", wintypes.WORD), ("RegionSize", ctypes.c_size_t), ("State", wintypes.DWORD),
                ("Protect", wintypes.DWORD), ("Type", wintypes.DWORD)]
k32.VirtualQueryEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.POINTER(MEMORY_BASIC_INFORMATION), ctypes.c_size_t]

def regions(proc, maxaddr=0x7fff0000):
    """Committed, readable regions: yields (base, size, type)."""
    a = 0x10000; mbi = MEMORY_BASIC_INFORMATION()
    while a < maxaddr and k32.VirtualQueryEx(proc.h, ctypes.c_void_p(a), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        base = mbi.BaseAddress or 0; size = mbi.RegionSize
        if mbi.State == 0x1000 and mbi.Protect & 0xEE and not mbi.Protect & 0x100: yield base, size, mbi.Type
        a = base + size
