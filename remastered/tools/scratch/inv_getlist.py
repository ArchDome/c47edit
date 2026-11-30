"""Scratch: save system b - ask 47 for his inventory the way Doors.cpp does (HitmanDlc ~0xfd...: list init
FUN_0fe7e8f0 (fastcall, 28-byte growable array: vtable, data, count, cap 0x20, grow 0x20, 0, 1); msg =
[sysi+0x59] vfunc 0xf8("MSG_GETINVENTORYLIST" @0fedfc80, file @0fedfc98, line, &list, 0); hero vfunc 0x268(msg)).
Dumps the list after a plain boot and after giveall; for each entry: ref/pointer -> class, name, ammo (vfunc 0x7d8)."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
CR = []

g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], crash=CR)
try:
    g.advance(2); g.press("esc"); g.advance(1)
    dlc = g.p.modules()["hitmandlc.dlc"]; rb = dlc - 0x0fcc0000; R = lambda v: "%08x" % (v - rb)
    h = g.hero(); si = g.sysinterface(); msys = g.p.u32(si + 0x59)
    def call_this_cdecl(func, args, this):
        """ecx = this AND the caller cleans the stack (varargs member functions built as thiscall-ish)."""
        res = g.remote.alloc(bytes(4)); code = b"\x53\x89\xE3"                 # push ebx; mov ebx, esp
        for a in reversed(args): code += b"\x68" + struct.pack("<I", a)
        code += b"\xB9" + struct.pack("<I", this) + b"\xB8" + struct.pack("<I", func) + b"\xFF\xD0"
        code += b"\x89\xDC\x5B"                                                # mov esp, ebx; pop ebx (any convention)
        code += b"\xA3" + struct.pack("<I", res) + b"\xC2\x04\x00"
        return g.remote._run(code, res, 60)
    def getlist(tag):
        lst = g.remote.alloc(bytes(1024))
        call_this_cdecl(0x0fe7e8f0 + rb, (), this=lst); print('init', g.p.read(lst, 28).hex())
        msg = call_this_cdecl(g.p.u32(g.p.u32(msys) + 0xf8), (0x0fedfc80 + rb, 0x0fedfc98 + rb, 0x421), this=msys); print('msg %x' % msg, flush=True)
        call_this_cdecl(g.p.u32(g.p.u32(h) + 0x268), (msg, lst), this=h)    # thiscall(id, param)
        w = struct.unpack("<7I", g.p.read(lst, 28))
        print("%s: msg %08x list %s" % (tag, msg, " ".join("%08x" % x for x in w)))
        print('lst %08x raw:' % lst, g.p.read(lst + 28, 64).hex())
        n = g.p.u32(w[1] + 8); data = w[1] + 12
        if data and 0 < n < 100:
            for i in range(n):
                v = g.p.u32(data + 4 * i)
                o = v if 0x10000 < v < 0x7fff0000 and not (v >> 18) < 0x80 else g.obj(v)
                try:
                    vt = g.p.u32(o); nm = g.p.cstr(g.p.u32(o + 0x34), 40)
                    am = call_this_cdecl(g.p.u32(g.p.u32(h) + 0x7d8), (o,), this=h)
                    print("   [%d] %08x -> %08x vt %s %r ammo %s" % (i, v, o, R(vt), nm, am))
                    for k in ([0x70] if True else range(0, 0x100, 4)):
                        x = g.p.u32(o + k)
                        for cand in (x, g.obj(x) if 0x40000 <= x < 0x2000000 else 0):
                            try:
                                if cand and 0x10000 < cand < 0x7fff0000 and cand != o:
                                    nm2 = g.p.cstr(g.p.u32(cand + 0x34), 40)
                                    if nm2 and nm2.isprintable() and len(nm2) > 2: print("        +%02x %08x -> %r vt %s" % (k, x, nm2, R(g.p.u32(cand))))
                            except Exception: pass
                except Exception as e:
                    print("   [%d] %08x (%s)" % (i, v, e))
    g.cmd("giveall"); g.advance(1)
    getlist("giveall")
    g.advance(1); print("alive after 1 s:", g.alive())
finally:
    try: g.close()
    except Exception: pass
    for e in CR[:2]:
        if isinstance(e, dict) and 'addr' in e: print('EXC %08x' % (e['addr'] - rb), e['regs'])
