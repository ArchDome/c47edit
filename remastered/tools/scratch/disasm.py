"""disasm.py <module file in the game folder> <preferred VA hex> [bytes]: capstone listing (reference only)."""
import struct, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "re")); import headless
import capstone
b = open(os.path.join(headless.GAME, sys.argv[1]), "rb").read()
pe = struct.unpack_from("<I", b, 0x3c)[0]; ns = struct.unpack_from("<H", b, pe + 6)[0]; osz = struct.unpack_from("<H", b, pe + 20)[0]
base = struct.unpack_from("<I", b, pe + 24 + 28)[0]; sec = pe + 24 + osz
secs = [struct.unpack_from("<8sIIII", b, sec + 40 * i)[1:] for i in range(ns)]
v = int(sys.argv[2], 16); n = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x60
o = next(v - base - va + ra for vs, va, rs, ra in secs if va <= v - base < va + max(rs, vs))
for ins in capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32).disasm(b[o:o + n], v): print(hex(ins.address), ins.mnemonic, ins.op_str)
