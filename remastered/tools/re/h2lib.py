"""Helpers for Hitman 2 RE runs driven by h2_repl.py (addresses: hitman2.exe memory image, base 0x400000).

Research notes: tasks/notes/re-h2-ragdoll.md. Read-mostly: the only writes are the screenshot hook (SwapBuffers
import of RenderOpenGL.dll in this game process) and what a test explicitly asks for."""
import ctypes, math, os, struct, time
from ctypes import wintypes
import inject
from mem import regions

k32 = ctypes.windll.kernel32
k32.VirtualProtectEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
k32.VirtualAllocEx.restype = ctypes.c_void_p
k32.VirtualAllocEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
P = lambda v: struct.pack("<I", v)

G_SYSIF = 0x6a6c5c            # g_pSysInterface
VT_TRACKLNK = 0x6558b8        # ZTRACKLNKHM2 (guards, civilians)
VT_HITMAN = 0x656b08          # ZHITMAN2 (the hero)
SAVEGAME, LOADGAME = 0x41aad0, 0x41af70   # ZEngineDataBase::SaveGame / LoadGame (thiscall, slot)
VT_DIE = 0x660                # ZTRACKLNKHM2 vfunc: Die (ragdoll if no death anim, drops inventory) - animation/physics only
VT_KILL = 0x5f0               # ZTRACKLNKHM2 vfunc: full death (dead flag 0x7a3|0x20, seer lists, AI off), then Die

class H2:
    def __init__(self, p, game, shots):
        self.p, self.game, self.shots = p, game, shots
        self.R = inject.Remote(p)
        self.W, self.H = 800, 600
        self._glcap()

    # ---------------------------------------------------------------- screenshot (render thread, glReadPixels)
    def _glcap(self):
        from pe_util import Bin
        p = self.p
        for _ in range(200):
            mods = p.modules()
            if "renderopengl.dll" in mods and "opengl32.dll" in mods: break
            time.sleep(0.1)
        gl, rgl = mods["opengl32.dll"], mods["renderopengl.dll"]
        b = Bin(os.path.join(os.environ["SystemRoot"], "SysWOW64", "opengl32.dll"))
        rp = gl + (b.exports["glReadPixels"] - b.base)
        rb = Bin(os.path.join(self.game, "RenderOpenGL.dll"))
        slot = [rgl + (va - rb.base) for va, (dll, fn) in rb.imports.items() if fn == "SwapBuffers"][0]
        mem = k32.VirtualAllocEx(p.h, None, 0x1000, 0x3000, 0x40)
        req, cw, chh, cbuf = mem + 0x800, mem + 0x804, mem + 0x808, mem + 0x80c
        real = p.u32(slot)
        body = (b"\xFF\x35" + P(cbuf) + b"\x68" + P(0x1401) + b"\x68" + P(0x80E1) + b"\xFF\x35" + P(chh) + b"\xFF\x35" + P(cw)
                + b"\x6A\x00\x6A\x00" + b"\xB8" + P(rp) + b"\xFF\xD0" + b"\xC7\x05" + P(req) + P(0))
        code = b"\x60" + b"\xA1" + P(req) + b"\x85\xC0" + b"\x74" + bytes([len(body)]) + body + b"\x61" + b"\x68" + P(real) + b"\xC3"
        p.write(mem, code)
        old = wintypes.DWORD(); k32.VirtualProtectEx(p.h, slot, 4, 0x40, ctypes.byref(old))
        p.write(slot, P(mem)); k32.VirtualProtectEx(p.h, slot, 4, old.value, ctypes.byref(old))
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
    def actors(self): return self.scan(VT_TRACKLNK)
    def hero(self): return self.scan(VT_HITMAN)[0]
    def wstruct(self, a): return self.p.u32(self.p.u32(a + 8) + 0x50)          # world transform: 3x3 + pos (+0x24)
    def wpos(self, a): return struct.unpack("<3f", self.p.read(self.wstruct(a) + 0x24, 12))
    def wmat(self, a): return struct.unpack("<12f", self.p.read(self.wstruct(a), 48))
    def name(self, a):
        try: return self.p.cstr(self.p.u32(a + 4), 64)
        except OSError: return "?"

    # ---------------------------------------------------------------- ragdoll (see re-h2-ragdoll.md section 2)
    def physlink(self, a): return self.p.u32(a + 0x6c)
    def rag(self, a):
        p = self.p; pl = self.physlink(a); slot = p.u32(pl + 0x264)
        out = {"pl": pl, "slot": slot, "baked": p.read(pl + 0x263, 1)[0], "bones": p.u32(pl + 9),
               "attach": p.u32(pl + 0x221)}
        if slot:
            out["active"], out["awake"] = p.read(slot + 0x14, 2)
            out["frames"] = struct.unpack("<i", p.read(slot + 0x16, 4))[0]
            cps = p.u32(slot + 0x17f); out["cps"] = cps
            if cps: out["particles"] = self.particles(cps)
        return out
    def particles(self, cps):
        """[(delta, pos, oldpos, vel, invmass)] per particle (record 0x34: +0 delta, +0xc pos, +0x18 old, +0x24 vel, +0x30 w)."""
        p = self.p; n = struct.unpack("<i", p.read(cps + 0x28, 4))[0]; arr = p.u32(cps + 0xf)
        out = []
        for i in range(n):
            f = struct.unpack("<13f", p.read(arr + i * 0x34, 0x34))
            out.append((f[0:3], f[3:6], f[6:9], f[9:12], f[12]))
        return out
    def bone_records(self, a):
        """The link object's per-bone records (+0x1c array, +0x20 count, 0x18 bytes each); bytes +8..+0xb are the
        bone's rotation as a quantized quaternion (x,y,z,w * 112, signed bytes) - what the ragdoll bake writes and
        what ZLNKOBJ Save (0x47a7b0) stores (first 0x10 bytes of each record)."""
        arr, n = self.p.u32(a + 0x1c), self.p.u32(a + 0x20)
        return [self.p.read(arr + i * 0x18, 0x18) for i in range(n)]

    # ---------------------------------------------------------------- calls (game threads suspended meanwhile)
    def die(self, a): return self.R.call(self.p.u32(self.p.u32(a) + VT_KILL), (), this=a)
    def engine(self): return self.p.u32(self.p.u32(G_SYSIF) + 0x98)
    def save(self, slot): return self.R.call(SAVEGAME, (slot,), this=self.engine())
    def load(self, slot): return self.R.call(LOADGAME, (slot,), this=self.engine())
