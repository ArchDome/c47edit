"""Small helpers for poking at the game's 32-bit DLLs (capstone + pefile)."""
import pefile, capstone, re, struct

class Bin:
    def __init__(self, path):
        self.pe = pefile.PE(path)
        self.base = self.pe.OPTIONAL_HEADER.ImageBase
        self.data = self.pe.get_memory_mapped_image()
        self.md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32); self.md.detail = False
        self.exports = {e.name.decode(): self.base + e.address for e in self.pe.DIRECTORY_ENTRY_EXPORT.symbols if e.name} \
            if hasattr(self.pe, "DIRECTORY_ENTRY_EXPORT") else {}
        self.imports = {}
        for imp in getattr(self.pe, "DIRECTORY_ENTRY_IMPORT", []):
            for i in imp.imports: self.imports[i.address] = (imp.dll.decode(), i.name.decode() if i.name else str(i.ordinal))
    def rva(self, va): return va - self.base
    def u32(self, va): return struct.unpack_from("<I", self.data, self.rva(va))[0]
    def dis(self, va, n=60):
        out = []
        for ins in self.md.disasm(self.data[self.rva(va):self.rva(va) + n * 8], va):
            txt = "%08x  %-6s %s" % (ins.address, ins.mnemonic, ins.op_str)
            for m in re.findall(r"0x[0-9a-f]+", ins.op_str):
                v = int(m, 16)
                if v in self.imports: txt += "   ; " + "!".join(self.imports[v])
                s = self.cstr(v)
                if s: txt += '   ; "%s"' % s[:70]
            out.append(txt)
            if len(out) >= n: break
        return out
    def cstr(self, va):
        r = va - self.base
        if not (0 <= r < len(self.data)): return None
        e = self.data.find(b"\0", r, r + 200)
        if e <= r + 3: return None
        s = self.data[r:e]
        return s.decode("latin-1") if all(32 <= c < 127 or c in (9, 10, 13) for c in s) else None
    def find_str(self, s):
        r = self.data.find(s.encode() if isinstance(s, str) else s)
        return self.base + r if r >= 0 else None
    def xrefs(self, va):
        """Code locations that push/mov this address (simple byte search of the immediate)."""
        pat = struct.pack("<I", va); out = []; i = self.data.find(pat)
        while i >= 0:
            out.append(self.base + i); i = self.data.find(pat, i + 1)
        return out
    def func_start(self, va, maxback=0x2000):
        """Guess function start: walk back to an 'int3/ret' padding boundary or typical prologue."""
        r = self.rva(va)
        for k in range(r, max(0, r - maxback), -1):
            if self.data[k - 1] in (0xCC, 0xC3, 0x90) and self.data[k:k + 1] in (b"\x55", b"\x53", b"\x56", b"\x57", b"\x83", b"\x8b", b"\x6a", b"\x64", b"\x51", b"\x81", b"\xa1", b"\xb8"):
                return self.base + k
        return None
