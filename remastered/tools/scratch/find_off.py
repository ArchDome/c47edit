"""find_off.py <hex offset> [dll]: every instruction in the DLL's code with a memory operand [reg + off] (linear sweep
of executable sections; good enough to find candidate writers)."""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
from pe_util import Bin
import capstone
ROOT = os.path.dirname(TOOLS)
dll = sys.argv[2] if len(sys.argv) > 2 else "HitmanDlc.dlc"
off = int(sys.argv[1], 16)
b = Bin(os.path.join(ROOT, "Hitman Codename 47 GOG FRESH", dll))
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32); md.skipdata = True
pat = re.compile(r"\[\w+ \+ 0x%x\]" % off)
for s in b.pe.sections:
    if not s.Characteristics & 0x20000000: continue
    va = b.base + s.VirtualAddress
    data = s.get_data()
    for ins in md.disasm(data, va):
        t = ins.mnemonic + " " + ins.op_str
        if pat.search(t): print("%08x  %s" % (ins.address, t))
