"""Scratch: what is the scripts' Ctrl object? Find the live interface entry (tools/re/gsc.py), print its bytes, and
look at every dword in it that is a pointer to an object with a HitmanDlc vtable whose slot 0x394 is in HitmanDlc."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, gsc
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"])
try:
    g.advance(1.5)
    mods = g.p.modules(); dlc = mods["hitmandlc.dlc"]
    def where(a):
        for n, b in mods.items():
            if b <= a < b + 0x400000: return "%s+%x" % (n, a - b)
        return hex(a)
    c = gsc.GSC(g.p)
    ent = c.find_interfaces(("Ctrl",))[0]
    print("entry", ent.hex())
    for i in range(0, 24, 4):
        v = struct.unpack_from("<I", ent, i)[0]
        try:
            vt = g.p.u32(v); s394 = g.p.u32(vt + 0x394)
            print("  +%02x %08x vt %s  slot394 %s" % (i, v, where(vt), where(s394)))
        except Exception:
            print("  +%02x %08x" % (i, v))
    c.restore()
finally:
    g.close()
