"""Scratch: disassemble HitmanDlc.dlc (clean install) at VA. python dis.py VA [bytes]"""
import struct, sys, capstone
d = open(r"J:\GameDev\C47\Hitman Codename 47 GOG FRESH\HitmanDlc.dlc", "rb").read()
pe = struct.unpack_from("<I", d, 0x3c)[0]; n = struct.unpack_from("<H", d, pe + 6)[0]; so = struct.unpack_from("<H", d, pe + 20)[0]; base = struct.unpack_from("<I", d, pe + 52)[0]
secs = [struct.unpack_from("<8sIIII", d, pe + 24 + so + 40 * i) for i in range(n)]
def off(va):
    rva = va - base
    for _, vs, va0, rs, ro in secs:
        if va0 <= rva < va0 + max(vs, rs): return ro + rva - va0
a = int(sys.argv[1], 16); nb = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x80
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
for i in md.disasm(d[off(a):off(a) + nb], a): print("%08x %s %s" % (i.address, i.mnemonic, i.op_str))
