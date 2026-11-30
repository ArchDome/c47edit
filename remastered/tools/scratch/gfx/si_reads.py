"""Scratch: which code in a DLL reads given ZSysInterface fields ([[g_pSysInterface] + off]).
python si_reads.py <dll> off1,off2,...   (hex offsets)"""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, "re"))
from pe_util import Bin
GAME = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")
b = Bin(os.path.join(GAME, sys.argv[1]))
offs = {int(x, 16) for x in sys.argv[2].split(",")}
iat = [a for a, (d, n) in b.imports.items() if "g_pSysInterface" in n][0]
text = [s for s in b.pe.sections if s.Name.startswith(b".text")][0]
a0 = b.base + text.VirtualAddress
b.md.skipdata = True
ins = list(b.md.disasm(b.data[text.VirtualAddress:text.VirtualAddress + text.Misc_VirtualSize], a0))
for i, x in enumerate(ins):
    if ("0x%x" % iat) in x.op_str:
        # follow: reg = [iat]; reg2 = [reg]; then [reg2 + off]
        regs = {x.op_str.split(",")[0].strip()}
        lvl2 = set()
        for y in ins[i + 1:i + 8]:
            m = re.match(r"(\w+), dword ptr \[(\w+)\]$", y.op_str)
            if y.mnemonic == "mov" and m and m.group(2) in regs: lvl2.add(m.group(1)); continue
            for r in lvl2:
                m2 = re.search(r"\[%s \+ (0x[0-9a-f]+)\]" % r, y.op_str)
                if m2 and int(m2.group(1), 16) in offs:
                    print("%08x  %s %s" % (y.address, y.mnemonic, y.op_str))
