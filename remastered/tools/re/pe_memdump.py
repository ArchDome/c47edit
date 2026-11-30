"""Read a PECompact-compressed game exe's decompressed image (owner asked 2026-11-30: Hitman 2 / Blood Money, their own
copies). The exe decompresses itself at start-up; we start it on a SEPARATE hidden desktop (nothing appears on the
owner's screen, no focus / mouse grab), wait until the code section in memory stops looking compressed (entropy),
copy the whole mapped image, then end that process (our own child, in a job object - nothing else is touched).

python re/pe_memdump.py "<game exe>" <out .bin>
Output: the raw memory image (load it in Ghidra as raw binary at the printed image base, x86 32-bit) + a .txt with
the section layout. Dumps stay local (C47/other hitman titles/_dumps: git-ignored, never backed up or uploaded)."""
import collections, ctypes, math, os, struct, sys, time
from ctypes import wintypes
k32 = ctypes.WinDLL("kernel32", use_last_error=True); u32 = ctypes.WinDLL("user32", use_last_error=True)

class STARTUPINFO(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("lpReserved", wintypes.LPWSTR), ("lpDesktop", wintypes.LPWSTR),
                ("lpTitle", wintypes.LPWSTR), ("dwX", wintypes.DWORD), ("dwY", wintypes.DWORD), ("dwXSize", wintypes.DWORD),
                ("dwYSize", wintypes.DWORD), ("dwXCountChars", wintypes.DWORD), ("dwYCountChars", wintypes.DWORD),
                ("dwFillAttribute", wintypes.DWORD), ("dwFlags", wintypes.DWORD), ("wShowWindow", wintypes.WORD),
                ("cbReserved2", wintypes.WORD), ("lpReserved2", ctypes.c_void_p), ("hStdInput", wintypes.HANDLE),
                ("hStdOutput", wintypes.HANDLE), ("hStdError", wintypes.HANDLE)]
class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [("hProcess", wintypes.HANDLE), ("hThread", wintypes.HANDLE), ("dwProcessId", wintypes.DWORD), ("dwThreadId", wintypes.DWORD)]

def entropy(b):
    c = collections.Counter(b); n = len(b)
    return -sum(v / n * math.log2(v / n) for v in c.values()) if n else 0.0

def main():
    exe, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    d = open(exe, "rb").read(); pe = struct.unpack_from("<I", d, 0x3c)[0]
    base = struct.unpack_from("<I", d, pe + 0x34)[0]; size = struct.unpack_from("<I", d, pe + 0x50)[0]
    n = struct.unpack_from("<H", d, pe + 6)[0]; so = pe + 0x18 + struct.unpack_from("<H", d, pe + 0x14)[0]
    secs = [(d[so + 40*i: so + 40*i + 8].rstrip(b"\0").decode("latin-1"),) + struct.unpack_from("<2I", d, so + 40*i + 8) for i in range(n)]
    text_va, text_vs = secs[0][2], secs[0][1]
    desk = u32.CreateDesktopW("c47dump", None, None, 0, 0x10000000, None)        # GENERIC_ALL
    if not desk: sys.exit("CreateDesktop failed %d" % ctypes.get_last_error())
    job = k32.CreateJobObjectW(None, None)
    info = (ctypes.c_byte * 144)(); struct.pack_into("<I", info, 16, 0x2000)         # KILL_ON_JOB_CLOSE
    k32.SetInformationJobObject(job, 9, info, 144)
    si = STARTUPINFO(); si.cb = ctypes.sizeof(si); si.lpDesktop = "c47dump"
    pi = PROCESS_INFORMATION()
    if not k32.CreateProcessW(exe, None, None, None, False, 0x4, None, os.path.dirname(exe), ctypes.byref(si), ctypes.byref(pi)):
        sys.exit("CreateProcess failed %d" % ctypes.get_last_error())
    k32.AssignProcessToJobObject(job, pi.hProcess); k32.ResumeThread(pi.hThread)
    def read(addr, n):
        buf = ctypes.create_string_buffer(n); got = ctypes.c_size_t()
        ok = k32.ReadProcessMemory(pi.hProcess, ctypes.c_void_p(addr), buf, n, ctypes.byref(got))
        return buf.raw[:got.value] if ok or got.value else b""
    t0 = time.time(); e = 8.0
    while time.time() - t0 < 30:
        time.sleep(0.25)
        code = read(base + text_va, min(text_vs, 0x200000))
        e = entropy(code) if code else 8.0
        if e < 7.0: time.sleep(1.0); break                                          # decompressed (+ settle)
    img = bytearray()
    for off in range(0, size, 0x1000):
        page = read(base + off, 0x1000); img += page.ljust(0x1000, b"\0")
    k32.CloseHandle(job)                                                             # ends the child (kill-on-close)
    k32.WaitForSingleObject(pi.hProcess, 5000); k32.CloseHandle(pi.hProcess); k32.CloseHandle(pi.hThread)
    u32.CloseDesktop(desk)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "wb").write(img)
    with open(os.path.splitext(out)[0] + ".txt", "w") as f:
        f.write("image base %08x size %x, code entropy in memory %.2f after %.1f s\n" % (base, size, e, time.time() - t0))
        for s in secs: f.write("section %-8s virt size %8x at rva %8x\n" % s)
    print("dumped %s: base %08x, %d KB, code entropy %.2f (packed file: 8.00)" % (os.path.basename(exe), base, len(img) // 1024, e))

if __name__ == "__main__":
    main()
