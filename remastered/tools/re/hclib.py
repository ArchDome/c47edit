"""Helpers for Hitman: Contracts RE runs driven by hc_repl.py (addresses: HitmanContracts.exe image, base 0x400000,
not relocated). Adapted from h2lib.py (h2-ragdoll lane). Research notes: tasks/notes/re-contracts-syringe.md and
re-contracts-animations.md.

Read-mostly: the only writes are the screenshot hook (the exe's own SwapBuffers import slot: Contracts links its
OpenGL renderer statically, "DrawDll RenderOpenGL.dll" in the ini selects it) and what a run explicitly asks for."""
import ctypes, os, struct, time
from ctypes import wintypes
import inject
from mem import regions

k32 = ctypes.windll.kernel32
k32.VirtualProtectEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
k32.VirtualAllocEx.restype = ctypes.c_void_p
k32.VirtualAllocEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
P = lambda v: struct.pack("<I", v)

IMP_SWAPBUFFERS = 0x70d028    # GDI32!SwapBuffers import slot (HitmanContracts.exe)
IMP_GLREADPIXELS = 0x70d284   # OPENGL32!glReadPixels import slot
G_SYSIF = 0x79457c            # g_pSysInterface
VT_ACTOR = 0x723228           # NPC actor class (0x870 bytes each; slot 0x570 = 0x519e80 -> death routine 0x519cd0)
VT_HERO = 0x723d80           # 47's class (ctor 0x521331; slot 0x270 = 0x536a60 clip-handle set-up, 0x358 = 0x5262c0 action handler)
ACTOR_FLAGS = 0x75e           # actor byte: 0x04 body reported (IsBodyReported 0x599d40, test-and-set), 0x08 unconscious
                              # (SetBodyUnconscious 0x599dc0 / IsBodyUnconscious 0x599e20), 0x20 / 0x40 (see notes)
ACTOR_DEAD = 0x75d            # actor byte: 0x20 = dead (set by the death routine 0x519cd0)

class HC:
    def __init__(self, p, game, shots):
        self.p, self.game, self.shots = p, game, shots
        self.R = inject.Remote(p)
        self.W, self.H = 800, 600
        self._glcap()

    # ---------------------------------------------------------------- frame cap (owner, 2026-12-08: Contracts' movement
    # only works right at a capped frame rate; on the hidden desktop it ran ~170 fps and 47 walked oddly / not at all)
    def _fpscap(self, last):
        """x86 code for the SwapBuffers hook: wait (Sleep(1) steps, timeGetTime at 1 ms resolution) until 1000 / HC_FPS
        ms (default 60 fps; HC_FPS=0 = no cap) have passed since the last frame. `last` = a dword cell for the time."""
        fps = int(os.environ.get("HC_FPS", "60"))
        if fps <= 0: return b""
        from pe_util import Bin
        sysdir = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "SysWOW64")
        mods = self.p.modules()
        if "winmm.dll" not in mods:
            kb = Bin(os.path.join(sysdir, "kernel32.dll"))
            self.R.call(mods["kernel32.dll"] + kb.exports["LoadLibraryA"] - kb.base, (self.R.alloc(b"winmm.dll\0"),))
            mods = self.p.modules()
        wb = Bin(os.path.join(sysdir, "winmm.dll")); kb = Bin(os.path.join(sysdir, "kernel32.dll"))
        tgt = mods["winmm.dll"] + wb.exports["timeGetTime"] - wb.base
        self.R.call(mods["winmm.dll"] + wb.exports["timeBeginPeriod"] - wb.base, (1,))
        slp = mods["kernel32.dll"] + kb.exports["Sleep"] - kb.base
        ms = max(1, min(127, round(1000.0 / fps)))
        loop = (b"\xB8" + P(tgt) + b"\xFF\xD0"                    # L: eax = timeGetTime()
                + b"\x89\xC1" + b"\x2B\x0D" + P(last)              # ecx = eax - [last]
                + b"\x83\xF9" + bytes([ms]))                         # cmp ecx, ms
        wait = b"\x6A\x01" + b"\xB8" + P(slp) + b"\xFF\xD0"        # Sleep(1)
        back = -(len(loop) + 2 + len(wait) + 2)
        return (loop + b"\x73" + bytes([len(wait) + 2]) + wait + b"\xEB" + struct.pack("<b", back)
                + b"\xA3" + P(last))                                  # done: [last] = eax

    # ---------------------------------------------------------------- screenshot (render thread, glReadPixels)
    def _glcap(self):
        p = self.p
        for _ in range(300):
            mods = p.modules()
            if "opengl32.dll" in mods and p.u32(IMP_GLREADPIXELS) > 0x10000: break
            time.sleep(0.1)
        rp = p.u32(IMP_GLREADPIXELS)
        mem = k32.VirtualAllocEx(p.h, None, 0x1000, 0x3000, 0x40)
        req, cw, chh, cbuf = mem + 0x800, mem + 0x804, mem + 0x808, mem + 0x80c
        real = p.u32(IMP_SWAPBUFFERS)
        body = (b"\xFF\x35" + P(cbuf) + b"\x68" + P(0x1401) + b"\x68" + P(0x80E1) + b"\xFF\x35" + P(chh) + b"\xFF\x35" + P(cw)
                + b"\x6A\x00\x6A\x00" + b"\xB8" + P(rp) + b"\xFF\xD0" + b"\xC7\x05" + P(req) + P(0))
        code = (b"\x60" + b"\xA1" + P(req) + b"\x85\xC0" + b"\x74" + bytes([len(body)]) + body + self._fpscap(mem + 0x810)
                + b"\x61" + b"\x68" + P(real) + b"\xC3")
        p.write(mem, code)
        old = wintypes.DWORD(); k32.VirtualProtectEx(p.h, IMP_SWAPBUFFERS, 4, 0x40, ctypes.byref(old))
        p.write(IMP_SWAPBUFFERS, P(mem)); k32.VirtualProtectEx(p.h, IMP_SWAPBUFFERS, 4, old.value, ctypes.byref(old))
        self.cells = (req, cw, chh, cbuf)
        self.glbuf = k32.VirtualAllocEx(p.h, None, self.W * self.H * 4, 0x3000, 0x04)

    def shot(self, name, blank_ok=False):
        """Saves the next frame as shots/<name>; a one-colour picture raises shotcheck.BlankShot (after saving)
        unless blank_ok=True."""
        from PIL import Image
        import shotcheck
        req, cw, chh, cbuf = self.cells; p = self.p
        p.write(cw, P(self.W)); p.write(chh, P(self.H)); p.write(cbuf, P(self.glbuf)); p.write(req, P(1))
        t0 = time.time()
        while p.u32(req) != 0:
            if time.time() - t0 > 15: raise TimeoutError("no frame drawn")
            time.sleep(0.01)
        im = Image.frombuffer("RGBA", (self.W, self.H), p.read(self.glbuf, self.W * self.H * 4), "raw", "BGRA", 0, -1).convert("RGB")
        path = os.path.join(self.shots, name); im.save(path)
        prev, self._prev_shot = getattr(self, "_prev_shot", None), im
        shotcheck.check(im, prev, blank_ok=blank_ok, what=name); return path

    # ---------------------------------------------------------------- objects
    def scan(self, vt):
        out = []; pat = P(vt)
        for b, s, t in regions(self.p):
            if t != 0x20000 or s > 0x8000000: continue
            try: d = self.p.read(b, s)
            except OSError: continue
            i = d.find(pat)
            while i >= 0:
                if i % 4 == 0 and b + i > 0x1000000: out.append(b + i)
                i = d.find(pat, i + 1)
        return out
    def hero(self): return self.scan(VT_HERO)[0]
    def name(self, a):
        try: return self.p.cstr(self.p.u32(a + 4), 64)
        except OSError: return "?"
    # object <-> scene reference: ecx = [[g_pSysInterface 0x79457c] + 0xa5], object / ref pushed (0x429990 / 0x4299b0)
    def refmgr(self): return self.p.u32(self.p.u32(G_SYSIF) + 0xa5)
    def ref(self, obj): return self.R.call(0x429990, (obj,), this=self.refmgr())
    def obj(self, ref): return self.R.call(0x4299b0, (ref,), this=self.refmgr())
    def wstruct(self, a): return self.p.u32(self.p.u32(a + 8) + 0x50)      # world transform: 3x3 rows + pos (+0x24)
    def wmat(self, a): return struct.unpack("<12f", self.p.read(self.wstruct(a), 48))
    def actors(self): return self.scan(VT_ACTOR)
    # ---------------------------------------------------------------- run helpers (scripted input: hcinput.Input)
    def now(self): return struct.unpack("<i", self.p.read(self.p.u32(G_SYSIF) + 0x38, 4))[0] / 1024.0   # game time, s
    def enable_devices(self):
        """The DirectInput keyboard / mouse objects (vtables 0x70e878 / 0x70e8ac) skip their read while +0x10 is 0 (no
        foreground on the hidden desktop). Set it: their reads are hcinput's stubs, so only scripted input arrives."""
        n = 0
        for vt in (0x70e878, 0x70e8ac):
            for o in self.scan(vt): self.p.write(o + 0x10, b"\x01"); n += 1
        return n
    def wait_start(self, timeout=240):
        """Wait until game time runs (the level's start screen ends by itself ~110 s after launch)."""
        t0 = time.time()
        while time.time() - t0 < timeout:
            if self.now() > 0.5: return True
            time.sleep(1)
        return False
    def tap(self, IN, key, hold=0.2, after=0.5):
        IN.down(key); time.sleep(hold); IN.up(key); time.sleep(after)
    def teleport(self, a, pos):
        """Write a world position (sticks for 47; an NPC's own logic position wins)."""
        self.p.write(self.wstruct(a) + 0x24, struct.pack("<3f", *pos))
    def alive(self, a): return self.R.call(self.p.u32(self.p.u32(a) + 0x498), (), this=a) != 0
    def flags(self, a):
        return {"dead": self.p.read(a + ACTOR_DEAD, 1)[0], "flags": self.p.read(a + ACTOR_FLAGS, 1)[0]}
