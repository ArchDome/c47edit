"""dis.py <va_hex> [count|end_hex] [dll]: disassemble the clean install's HitmanDlc (or another DLL) at a VA."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
from pe_util import Bin
import capstone
ROOT = os.path.dirname(TOOLS)
dll = sys.argv[3] if len(sys.argv) > 3 else "HitmanDlc.dlc"
b = Bin(os.path.join(ROOT, "Hitman Codename 47 GOG FRESH", dll))
va = int(sys.argv[1], 16)
arg = sys.argv[2] if len(sys.argv) > 2 else "60"
end = int(arg, 16) if arg.startswith("0x") else None
n = int(arg) if end is None else 100000
data = b.data[b.rva(va):b.rva(va) + ((end - va + 16) if end else n * 15)]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
for i, ins in enumerate(md.disasm(data, va)):
    if end is not None and ins.address >= end: break
    if end is None and i >= n: break
    print("%08x  %-24s %s %s" % (ins.address, ins.bytes.hex(), ins.mnemonic, ins.op_str))
