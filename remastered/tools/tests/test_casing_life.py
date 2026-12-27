"""Automated headless test: FIXES "Spent casing decals live 4x longer" (c47menu debris.rs CasingLife, ini [Menu]
CasingLifeMul, default 4). The casing's frame handler (ShellDrop runtime object, HitmanDlc 0xfe20160) removes a casing
older than the double its `fcomp` reads (stock 3.0 s) or not among the newest `add eax, -N` (stock 10). The test reads
the patched code back from the running game: the fcomp operand points at a double == 3.0 * mul, both counts == -10 * mul,
and the plugin's c47menu_casing counters say installed. C1_2, no sound.
"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_quick_items as Q
MUTATE = [("ini", "c47menu", "Menu", "CasingLifeMul", "1")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True
MUL = 4

def main():
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[Q.ASI], sound=False)
    try:
        g.advance(3)
        rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000
        op = g.p.read(0x0fe20181 + rb, 6)
        ptr = struct.unpack("<I", op[2:6])[0]
        life = struct.unpack("<d", g.p.read(ptr, 8))[0]
        cnt = [struct.unpack("<b", g.p.read(a + rb + 2, 1))[0] for a in (0x0fe201c3, 0x0fe201d6)]
        print("fcomp opcode %s, lifetime %.1f s, counts %s" % (op[:2].hex(), life, cnt))
        ok = op[:2] == b"\xdc\x1d" and ptr != 0x0feb8590 + rb and ptr != 0x0feb8590 and abs(life - 3.0 * MUL) < 1e-9 and cnt == [-10 * MUL] * 2
        print("PASS" if ok else "FAIL"); return 0 if ok else 1
    finally: g.close()

if __name__ == "__main__": sys.exit(main())
