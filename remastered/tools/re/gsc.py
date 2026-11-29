"""Drive gsc.dll's script compiler inside the running game.

    from gsc import GSC
    g = GSC()                      # attach to hitman.exe (level loaded); installs print logger + resolver
    res = g.compile("Scripts\\C1_HongKong\\C1_4_Zun.sdl")
    block = g.precompile_block()   # bytes of the full PSCR (all compiled scripts in memory)
    g.restore()
"""
import struct, re
from inject import Remote

COMP = 0xfcb2554        # compiler/store object pointer (gsc.dll at its preferred base 0x0FBF0000)
GSCOBJ = 0xfcb2e64      # script runtime object; vtable[8] = compile(name, resolver, ?, flag)
PRINT = 0xfcb2e60       # print object; vtable[3] = printf(this, fmt, ...)
GETBLOCK = 0xfc121fd    # store.GetPrecompileBlock(char** out, int* size)  (thiscall on COMP)

def le(v): return struct.pack("<I", v)

class GSC:
    def __init__(self, proc=None):
        self.r = Remote(proc); self.p = self.r.p
        if self.p.modules().get("gsc.dll") != 0xfbf0000: raise SystemExit("gsc.dll not at preferred base")
        self.comp = self.p.u32(COMP); self.obj = self.p.u32(GSCOBJ)
        self._install_logger(); self._install_resolver()

    def _install_resolver(self):
        """Native-import resolver the compiler asks for initial property values: answers 0 / 0.0."""
        r = self.r
        ret0 = r.alloc(bytes([0x31, 0xC0, 0xC2, 0x04, 0x00]))   # xor eax,eax; ret 4
        retf = r.alloc(bytes([0xD9, 0xEE, 0xC2, 0x04, 0x00]))   # fldz; ret 4
        ret5 = r.alloc(bytes([0x31, 0xC0, 0xC2, 0x14, 0x00]))   # xor eax,eax; ret 0x14 (slot 6: 5 args)
        vt = [ret0] * 16; vt[1] = retf; vt[6] = ret5
        vtab = r.alloc(b"".join(le(v) for v in vt))
        self.vtab = vtab
        self.set_interfaces([])

    def set_interfaces(self, entries):
        """Per-object native interfaces (25-byte list entries copied from live instances, e.g. TrackLinkObj)."""
        r = self.r
        blob = b"".join(entries)
        begin = r.alloc(blob) if blob else 0
        hdr = r.alloc(le(0) + le(begin) + le(begin + len(blob) if blob else 0) + le(begin + len(blob) if blob else 0))
        vobj = r.alloc(le(hdr) + bytes(12))
        self.resolver = r.alloc(le(self.vtab) + le(vobj) + bytes(24))

    def find_interfaces(self, names=("TrackLinkObj", "GeomObj")):
        from find_nif import scan
        want, _ = scan(self.p, list(names)); out = []
        for n in names:
            ents = [self.p.read(e, 25) for e in want.get(n, [])]
            ents = [e for e in ents if e[24] == 1] or ents
            if not ents: raise SystemExit("no live interface entry for " + n)
            out.append(ents[0])
        return out

    def _install_logger(self):
        """Redirect the print object's printf (vtable[3]) to a stub that records fmt + 7 args."""
        p, r = self.p, self.r
        self.cnt = r.alloc(bytes(16)); self.buf = r.alloc(bytes(32 * 400))
        body = bytes([0xC1, 0xE0, 0x05, 0x05]) + le(self.buf)               # shl eax,5; add eax,buf
        for k in range(8):
            body += bytes([0x8B, 0x4C, 0x24, 8 + 4 * k])                    # mov ecx,[esp+8+4k]
            body += bytes([0x89, 0x08]) if k == 0 else bytes([0x89, 0x48, 4 * k])   # mov [eax+4k],ecx
        body += bytes([0xFF, 0x05]) + le(self.cnt)                          # inc dword [cnt]
        head = bytes([0xA1]) + le(self.cnt) + bytes([0x3D]) + le(400) + bytes([0x73, len(body)])  # mov eax,[cnt]; cmp; jae
        stub_at = r.alloc(head + body + bytes([0xC3]))
        pobj = p.u32(PRINT); vt = p.u32(pobj)
        copy = bytearray(p.read(vt, 64 * 4)); struct.pack_into("<I", copy, 3 * 4, stub_at)
        newvt = r.alloc(bytes(copy))
        self._orig = (pobj, vt); p.write(pobj, le(newvt))

    def restore(self):
        pobj, vt = self._orig; self.p.write(pobj, le(vt))

    def messages(self):
        n = self.p.u32(self.cnt); out = []
        for i in range(n):
            rec = struct.unpack("<8I", self.p.read(self.buf + 32 * i, 32))
            try: fmt = self.p.cstr(rec[0], 400)
            except OSError: fmt = "?"
            args = list(rec[1:]); state = {"i": 0}
            def sub(m):
                spec = m.group(0); i = state["i"]; state["i"] += 1
                v = args[i] if i < len(args) else 0
                if spec.endswith("s"):
                    try: return self.p.cstr(v, 400)
                    except OSError: return "<bad str>"
                if spec.endswith(("i", "d", "u")): return str(struct.unpack("<i", le(v))[0])
                return spec
            out.append(re.sub(r"%[-0-9.]*[sidufcx]", sub, fmt).rstrip())
        self.p.write(self.cnt, bytes(4))
        return out

    def count(self): return self.p.u32(self.comp + 0x5bd)

    def compile(self, name):
        nm = self.r.alloc(name.encode("latin-1") + bytes(1))
        fn = self.p.u32(self.p.u32(self.obj) + 8 * 4)
        before = self.count()
        rv = self.r.call(fn, (nm, self.resolver, 0, 1), this=self.obj)
        errs, warns = self.p.u32(self.comp + 0x32), self.p.u32(self.comp + 0x36)
        return {"ret": rv, "errors": errs, "warnings": warns, "count": (before, self.count()), "log": self.messages()}

    def precompile_block(self):
        outp = self.r.alloc(bytes(8))
        self.r.call(GETBLOCK, (outp, outp + 4), this=self.comp)
        ptr, size = struct.unpack("<II", self.p.read(outp, 8))
        return self.p.read(ptr, size)

GAME_TEST = r"J:\GameDev\C47\build\Hitman Codename 47 TEST"
_n = [0]
def compile_text(g, text, folder="C1_HongKong", stem="RRTest"):
    """Compile source text via a loose file in the TEST game folder. Returns compile() result."""
    import os
    _n[0] += 1; name = "%s%d.sdl" % (stem, _n[0])
    path = os.path.join(GAME_TEST, "Scripts", folder, name); os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(text.encode("latin-1"))
    return g.compile("Scripts" + chr(92) + folder + chr(92) + name)
