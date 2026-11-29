"""Scratch: disassemble ZSysInterface vtable +0x48 (key query) in a running game."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, pe_util
g = headless.Game("C1_HongKong/C1_2.zip", lock=True)
try:
    g.advance(1)
    sysi = g.sysinterface(); vt = g.p.u32(sysi)
    mods = g.p.modules()
    for off in (0x44, 0x48, 0x4c):
        fn = g.p.u32(vt + off)
        owner = [(n, b) for n, b in mods.items() if b <= fn < b + 0x200000]
        print(hex(off), hex(fn), owner[:1])
    n, b = [(n, b) for n, b in mods.items() if b <= g.p.u32(vt + 0x48) < b + 0x200000][0]
    pb = pe_util.Bin(os.path.join(headless.GAME, n))
    fn = g.p.u32(vt + 0x48) - b + pb.base
    print("\n".join(pb.dis(fn, 30)))
finally:
    g.close()
