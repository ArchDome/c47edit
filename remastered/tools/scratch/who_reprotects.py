"""startup-death-1224: who puts a HitmanDlc page's protection BACK (takes write access away) during a start?
A menu game through the install's real ASI loader (as test_saves_load_theme), with an execution breakpoint on kernel32's
VirtualProtect (the crash catcher's debug registers). Every call for an address inside HitmanDlc is counted by caller
module and by "asks for write access" / "takes it away"; for the second kind the pages are listed.
Our plugins never take it away (vprot.rs safe_vp skips that call), so whoever shows up here is the other party of the
c47turn start crash. (The Windows loader and WriteProcessMemory use NtProtectVirtualMemory directly: not seen here.)
    python tools/scratch/who_reprotects.py [first-game-only-for-kernel32-base is automatic]"""
import collections, ctypes, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); W = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from mem import Proc
from pe_util import Bin
k32 = ctypes.windll.kernel32; psapi = ctypes.windll.psapi
PL = os.path.join(W, "mod", "assets", "plugins")

def all_modules(pid):
    hp = k32.OpenProcess(0x0410, False, pid); out = []
    arr = (ctypes.c_void_p * 1024)(); need = ctypes.c_ulong()
    class MI(ctypes.Structure): _fields_ = [("base", ctypes.c_void_p), ("size", ctypes.c_ulong), ("entry", ctypes.c_void_p)]
    if psapi.EnumProcessModulesEx(hp, arr, ctypes.sizeof(arr), ctypes.byref(need), 0x03):
        for i in range(min(1024, need.value // ctypes.sizeof(ctypes.c_void_p))):
            h = arr[i]
            if not h or h > 0xffffffff: continue
            mi = MI(); name = ctypes.create_unicode_buffer(520)
            psapi.GetModuleInformation(hp, ctypes.c_void_p(h), ctypes.byref(mi), ctypes.sizeof(mi))
            psapi.GetModuleFileNameExW(hp, ctypes.c_void_p(h), name, 520)
            out.append((h, mi.size or 0x10000, "/".join(name.value.replace(chr(92), "/").split("/")[-2:]).lower()))
    k32.CloseHandle(hp); return out

# argv: [SET_DIR] = folder with c47turn.asi, c47gfx.asi, c47menu.asi to run (copied into the scripts folder; the folder's
# c47menu is the test's plugin). Default: mod/assets/plugins as it is. With "nt" as 2nd argument the breakpoint sits on
# ntdll's NtProtectVirtualMemory instead: every protection change made INSIDE the game process (VirtualProtect, an
# in-process WriteProcessMemory, the loader), with the first caller outside ntdll / kernelbase / kernel32.
import shutil, time
SET = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else PL
NT = len(sys.argv) > 2 and sys.argv[2] == "nt"
SCRIPTS = os.path.join(headless.GAME, "scripts")
keep = {}
if SET != PL:
    for n in ("c47turn.asi", "c47gfx.asi", "c47menu.asi"):
        keep[n] = open(os.path.join(SCRIPTS, n), "rb").read(); shutil.copy2(os.path.join(SET, n), os.path.join(SCRIPTS, n))
try:
    g = headless.Game(None, lock=True, timeout=120, own_profile=True)
    try: kbase = g.p.modules()["kernel32.dll"]; nbase = g.p.modules()["ntdll.dll"]
    finally: g.close()
    if NT:
        kb = Bin(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "SysWOW64", "ntdll.dll"))
        bp = nbase + kb.exports["NtProtectVirtualMemory"] - kb.base
    else:
        kb = Bin(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "SysWOW64", "kernel32.dll"))
        bp = kbase + kb.exports["VirtualProtect"] - kb.base
    calls = []; t0 = [0.0]
    def note(pid, ctx):
        p = Proc(pid); st = struct.unpack("<64I", p.read(ctx.Esp, 256))
        if NT:
            try: addr = p.u32(st[2]); size = p.u32(st[3])
            except OSError: addr = size = 0
            calls.append((time.time(), addr, size, st[4], st))
        else: calls.append((time.time(), st[1], st[2], st[3], st))
        return None
    ev = []; mods = []
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[os.path.join(SET, "c47menu.asi")], sound=True,
                      crash=ev, crash_bp=(bp, note))
    t0[0] = g._t_resume
    try:
        g.step(30); mods = all_modules(g.pid)
    finally: g.close()
finally:
    for n, b in keep.items(): open(os.path.join(SCRIPTS, n), "wb").write(b)
def where(a):
    for b, n, name in mods:
        if b <= a < b + n: return name, a - b
    return None, 0
def caller(st):
    for v in st:
        n, o = where(v)
        if n and not n.endswith(("ntdll.dll", "kernelbase.dll", "kernel32.dll", "wow64cpu.dll")): return "%s+0x%x" % (n, o)
    return "(only system modules on the stack: the loader)"
dlc = next(((b, n) for b, n, name in mods if name.endswith("hitmandlc.dlc")), None)
print("%s calls seen: %d; HitmanDlc at %08x (preferred 0fcc0000); set %s" % ("NtProtectVirtualMemory" if NT else "VirtualProtect", len(calls), dlc[0] if dlc else 0, SET))
give = collections.Counter(); take = collections.Counter(); pages = collections.defaultdict(set); seq = []
for t, addr, size, prot, st in calls:
    if not dlc or not (dlc[0] <= addr < dlc[0] + dlc[1]): continue
    who = caller(st).split("+")[0]
    p0 = (addr - dlc[0]) >> 12; p1 = (addr + max(size, 1) - 1 - dlc[0]) >> 12
    if prot & 0xff in (0x04, 0x08, 0x40, 0x80): give[who] += 1
    else:
        take[(who, prot)] += 1
        for p in range(p0, min(p1, p0 + 0x400) + 1): pages[who].add(p)
    if p0 <= 0x131 <= p1 or p0 <= 0x20a <= p1: seq.append("%.3f s  %s  pages %x-%x  new protection %#x" % (t - t0[0], caller(st), p0, p1, prot))
print("asks for write access on HitmanDlc pages, by caller:", dict(give))
print("takes write access away (new protection), by caller:", {"%s -> %#x" % k: v for k, v in take.items()})
for who, pg in pages.items():
    pg = sorted(pg); print("  %s: %d HitmanDlc pages, e.g. %s%s" % (who, len(pg), " ".join("%x" % p for p in pg[:12]), " ... %x" % pg[-1] if len(pg) > 12 else ""))
print("every call that covers page 131 (code) or 20a (hero vtable), the pages of the c47turn faults:")
for l in seq[:80]: print("  " + l)
