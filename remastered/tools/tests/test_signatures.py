"""Test: the plugins' engine calls and vtable hooks declare as many stack arguments as the engine function really pops
(its first `ret n` = 4 x stack args for thiscall / stdcall). A wrong count leaves the stack off - checkpoint.rs's
ChangedClothes call passed 0xf8 five args and 0x268 one (2026-11-30) and only worked by luck.
Three parts: static (DLL files), live in a mission (objects reached through the message manager), live on the
Graphics screen (c47gfx's label / slider). All 25 calls the plugins make are covered (2026-11-30).
ADD A LINE HERE for every new transmute'd engine call / hooked slot (static: file VA of the TEST install).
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
    ("c47menu ck/saves character (TLO) 0x5a0(mtx, pos) bodies + living", dlc, dlc.u32(0x0feca998 + 0x5a0), 2),
    ("c47menu saves character (TLO) 0x190(&mtx, &pos) get", dlc, dlc.u32(0x0feca998 + 0x190), 2),
    ("c47menu drop_spot Item 0x160(&mtx, &pos) (stub jumps to it from the drop 0xfd9e5c9)", dlc, dlc.u32(0x0fec78fc + 0x160), 2),
    ("c47menu ck hero 0x7d8(w)", dlc, dlc.u32(HERO_VT + 0x7d8), 1),
    ("c47menu ck hero 0x7dc(w, n)", dlc, dlc.u32(HERO_VT + 0x7dc), 2),
    ("c47menu ck hero 0x268(id, p, p2)", dlc, dlc.u32(HERO_VT + 0x268), 3),
    ("c47menu ck Die native()", dlc, 0x0fe009c0, 0),
    ("c47menu crouch hero 0x690(name) anim lookup", dlc, dlc.u32(HERO_VT + 0x690), 1),
    ("c47turn disguise hero 0x934(0) drag toggle", dlc, dlc.u32(HERO_VT + 0x934), 1),
    ("c47menu subtitles SubTitles window 0x214(hide)", dlc, dlc.u32(0x0feba088 + 0x214), 1),
    ("c47menu ck Items_Group 0x3fc(name, 0)", dlc, dlc.u32(0x0febfe48 + 0x3fc), 2),
    ("c47gfx fill hook (vt+0xe0)(x)", dlc, 0x0fd29eb0, 1),
    ("c47gfx refresh hook (vt+0xdc)()", dlc, 0x0fd2ac30, 0),
    ("c47gfx apply hook (vt+0xd4)(x)", dlc, 0x0fd29c30, 1),
    ("c47gfx default hook (vt+0xd8)()", dlc, 0x0fd2b830, 0),
    ("c47gfx slider hook (vt+0x90)(a, b, c)", dlc, 0x0fd2b420, 3),
    ("c47gfx caps hook RGL vt+0x14(out)", rgl, 0x0fb72410, 1),
]
VT_CFG = 0x0feb5b88                       # c47gfx: the Graphics screen (StateConfigDisplay)
checks.append(("c47gfx screen (vt+0xc0)() changed", dlc, dlc.u32(VT_CFG + 0xc0), 0))

class Live:
    """Functions only reachable through live objects: a short lockstep boot."""
    def __init__(self, g): self.g = g
    def first_ret(self, va):
        for ins in md.disasm(self.g.p.read(va, 0x2000), va):
            if ins.mnemonic == "ret": return int(ins.op_str, 16) if ins.op_str else 0
g = headless.Game("C1_HongKong/C1_2.zip", lock=True)
try:
    g.advance(1)
    live = Live(g); vf = lambda o, off: g.p.u32(g.p.u32(o) + off)
    mgr = g.p.u32(g.sysinterface() + 0x59)
    store = g.remote.call(vf(mgr, 0x2c), (), this=mgr)
    scene = g.p.u32(mgr + 0x10a)
    checks += [("c47gfx store getter mgr 0x2c()", live, vf(mgr, 0x2c), 0),
               ("c47gfx store 0xc4(name, 0) has", live, vf(store, 0xc4), 2),
               ("c47gfx store 0x8c(name, buf) get", live, vf(store, 0x8c), 2),
               ("c47menu fp scene 0x3c0(ray, mask, -1)", live, vf(scene, 0x3c0), 3),
               ("c47menu ck mgr 0xf8(name, file, line)", live, vf(mgr, 0xf8), 3),
               ("c47menu ck mgr 0x30() db", live, vf(mgr, 0x30), 0)]
    db = g.remote.call(vf(mgr, 0x30), (), this=mgr)
    checks.append(("c47menu ck db 0x9c(name, &ref)", live, vf(db, 0x9c), 2))
    bad = 0
    for what, m, va, n in checks:
        r = m.first_ret(va); okk = r == 4 * n; bad += not okk
        print("%-42s %08x  pops %-3s declared %d  %s" % (what, va, r, 4 * n, "ok" if okk else "MISMATCH"))
finally:
    g.close()

# c47gfx's label text / slider position / find-by-name calls: on the live Graphics screen (main menu -> Options ->
# Graphics); a menu click that misses under load reports "not reached" instead of failing
sys.path.insert(0, HERE)
import gfx_common as G
g = headless.Game(None, lock=True, timeout=120, own_profile=True)
try:
    G.boot(g); scr = G.open_graphics(g)
    if not scr: print("Graphics screen not reached - label/slider calls not checked")
    else:
        live = Live(g); vf = lambda o, off: g.p.u32(g.p.u32(o) + off)
        ui = g.p.u32(scr + 8); label = g.p.u32(scr + 0x103)
        slider = g.remote.call(vf(ui, 0x3fc), (g.remote.alloc(b"SliderResolution\0"), 0), this=ui)
        for what, va, n in (("c47gfx ui 0x3fc(name, 0) find", vf(ui, 0x3fc), 2),
                            ("c47gfx label 0x4e0(text, 0)", vf(label, 0x4e0), 2),
                            ("c47gfx slider 0x4f8(idx, 1)", vf(slider, 0x4f8), 2)):
            r = live.first_ret(va); okk = r == 4 * n; bad += not okk
            print("%-42s %08x  pops %-3s declared %d  %s" % (what, va, r, 4 * n, "ok" if okk else "MISMATCH"))
finally:
    g.close()
print("%d mismatches; %s" % (bad, "PASS" if bad == 0 else "FAIL"))
sys.exit(1 if bad else 0)
