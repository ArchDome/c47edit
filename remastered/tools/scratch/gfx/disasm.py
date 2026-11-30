"""Scratch: disassemble a range of a game DLL to stdout. python disasm.py <dll> <start-va> <end-va>"""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, "re"))
from pe_util import Bin
GAME = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")
b = Bin(os.path.join(GAME, sys.argv[1]))
a, e = int(sys.argv[2], 16), int(sys.argv[3], 16)
b.md.skipdata = True
for ins in b.md.disasm(b.data[b.rva(a):b.rva(e)], a):
    txt = "%08x  %-6s %s" % (ins.address, ins.mnemonic, ins.op_str)
    for m in re.findall(r"0x[0-9a-f]+", ins.op_str):
        v = int(m, 16)
        if v in b.imports: txt += "   ; " + "!".join(b.imports[v])
        s = b.cstr(v)
        if s: txt += '   ; "%s"' % s[:70]
    print(txt)
