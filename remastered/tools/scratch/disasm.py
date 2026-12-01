"""dis.py <dll name in the clean install> <va hex> [count] - disassemble at a preferred-base VA."""
import sys, struct, pathlib, capstone
ROOT = pathlib.Path(__file__).resolve().parents[2]
dll = ROOT / "Hitman Codename 47 GOG FRESH" / sys.argv[1]
data = dll.read_bytes()
pe = struct.unpack_from("<I", data, 0x3c)[0]
nsec = struct.unpack_from("<H", data, pe + 6)[0]
opt = struct.unpack_from("<H", data, pe + 20)[0]
base = struct.unpack_from("<I", data, pe + 24 + 28)[0]
secs = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    va, vs, raw, rs = struct.unpack_from("<IIII", data, o + 8)[0], 0, 0, 0
    vsz, va, rsz, raw = struct.unpack_from("<IIII", data, o + 8)
    secs.append((va, vsz, raw, rsz))
va = int(sys.argv[2], 16)
n = int(sys.argv[3]) if len(sys.argv) > 3 else 80
rva = va - base
for sva, vsz, raw, rsz in secs:
    if sva <= rva < sva + max(vsz, rsz):
        off = raw + rva - sva
        break
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
for k, ins in enumerate(md.disasm(data[off:off + n * 8], va)):
    if k >= n:
        break
    print(f"{ins.address:08x}  {ins.mnemonic:6} {ins.op_str}")
