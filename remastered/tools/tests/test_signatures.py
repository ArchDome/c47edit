"""Static test (no game run): the plugins' engine calls and vtable hooks declare as many stack arguments as the engine
function really pops (its first `ret n` = 4 x stack args for thiscall / stdcall). A wrong count leaves the stack off
- checkpoint.rs's ChangedClothes call passed 0xf8 five args and 0x268 one (2026-11-30) and only worked by luck.
ADD A LINE HERE for every new transmute'd engine call / hooked slot (address = file VA of the TEST install).
Needs capstone (pip). exit 0 = pass"""
import os, struct, sys, capstone
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "re"))
import headless
GAME = headless.GAME
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
class PE:
    def __init__(self, name):
        self.d = open(os.path.join(GAME, name), "rb").read(); d = self.d
        pe = struct.unpack_from("<I", d, 0x3c)[0]; self.base = struct.unpack_from("<I", d, pe + 0x34)[0]
        n = struct.unpack_from("<H", d, pe + 6)[0]; so = pe + 0x18 + struct.unpack_from("<H", d, pe + 0x14)[0]
        self.secs = [struct.unpack_from("<4I", d, so + 40 * i + 8) for i in range(n)]   # vsize, va, rawsize, raw
    def off(self, va):
        for vs, v, rs, raw in self.secs:
            if v <= va - self.base < v + max(vs, rs): return va - self.base - v + raw
    def u32(self, va): return struct.unpack_from("<I", self.d, self.off(va))[0]
    def first_ret(self, va):
        o = self.off(va)
        for ins in md.disasm(self.d[o:o + 0x2000], va):
            if ins.mnemonic == "ret": return int(ins.op_str, 16) if ins.op_str else 0
dlc, rgl = PE("HitmanDlc.dlc"), PE("RenderOpenGL.dll")
HERO_VT = 0x0fec9eb4
# (what, module, address, declared stack args)
checks = [
    ("c47menu restart hero 0x920(i32)", dlc, dlc.u32(HERO_VT + 0x920), 1),
    ("c47menu ck hero 0x508()", dlc, dlc.u32(HERO_VT + 0x508), 0),
    ("c47menu ck hero 0x504(name, path)", dlc, dlc.u32(HERO_VT + 0x504), 2),
    ("c47menu ck hero 0x5a0(mtx, pos)", dlc, dlc.u32(HERO_VT + 0x5a0), 2),
    ("c47menu ck hero 0x7d8(w)", dlc, dlc.u32(HERO_VT + 0x7d8), 1),
    ("c47menu ck hero 0x7dc(w, n)", dlc, dlc.u32(HERO_VT + 0x7dc), 2),
    ("c47menu ck hero 0x268(id, p, p2)", dlc, dlc.u32(HERO_VT + 0x268), 3),
    ("c47menu ck Die native()", dlc, 0x0fe009c0, 0),
    ("c47menu ck Items_Group 0x3fc(name, 0)", dlc, dlc.u32(0x0febfe48 + 0x3fc), 2),
    ("c47gfx fill hook (vt+0xe0)(x)", dlc, 0x0fd29eb0, 1),
    ("c47gfx refresh hook (vt+0xdc)()", dlc, 0x0fd2ac30, 0),
    ("c47gfx apply hook (vt+0xd4)(x)", dlc, 0x0fd29c30, 1),
    ("c47gfx default hook (vt+0xd8)()", dlc, 0x0fd2b830, 0),
    ("c47gfx slider hook (vt+0x90)(a, b, c)", dlc, 0x0fd2b420, 3),
    ("c47gfx caps hook RGL vt+0x14(out)", rgl, 0x0fb72410, 1),
]
bad = 0
for what, m, va, n in checks:
    r = m.first_ret(va); okk = r == 4 * n; bad += not okk
    print("%-42s %08x  pops %-3s declared %d  %s" % (what, va, r, 4 * n, "ok" if okk else "MISMATCH"))
print("%d mismatches; %s" % (bad, "PASS" if bad == 0 else "FAIL"))
sys.exit(1 if bad else 0)
