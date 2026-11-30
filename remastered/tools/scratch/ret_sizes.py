"""Scratch: how many stack bytes do these virtual functions pop (first `ret n` found)? Static (file) for HitmanDlc
vtables; live (running game) for the message manager / object database. Guards our Rust extern declarations."""
import os, sys, struct
import capstone
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
def rets(read, fn):
    out = []
    for ins in md.disasm(read(fn, 0x600), fn):
        if ins.mnemonic == "ret": out.append("%x@+%x" % (int(ins.op_str, 16) if ins.op_str else 0, ins.address - fn))
        if len(out) >= 3: break
    return out
g = headless.Game("C1_HongKong/C1_2.zip", lock=True)
try:
    g.advance(2)
    rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000
    h = g.hero(); mgr = g.p.u32(g.sysinterface() + 0x59)
    vf = lambda o, off: g.p.u32(g.p.u32(o) + off)
    items = [("hero 0x268", vf(h, 0x268)), ("hero 0x7d8", vf(h, 0x7d8)), ("hero 0x7dc", vf(h, 0x7dc)),
             ("mgr 0xf8", vf(mgr, 0xf8)), ("mgr 0x30", vf(mgr, 0x30)),
             ("group 0x3fc", g.p.u32(0x0febfe48 + rb + 0x3fc)), ("list init", 0x0fe7e8f0 + rb), ("list dtor", g.p.u32(0x0feced70 + rb))]
    db = g.remote.call(vf(mgr, 0x30), (), this=mgr)
    items.append(("db 0x9c", vf(db, 0x9c)))
    for nm, fn in items: print("%-12s %08x pops %s" % (nm, fn, rets(g.p.read, fn)))
finally:
    g.close()
