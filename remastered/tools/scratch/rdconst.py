"""rdconst.py <dll> <va hex> <fmt e.g. d / f / I> [...more va:fmt] - read constants from the clean install."""
import sys, struct, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
data = (ROOT / "Hitman Codename 47 GOG FRESH" / sys.argv[1]).read_bytes()
pe = struct.unpack_from("<I", data, 0x3c)[0]
nsec = struct.unpack_from("<H", data, pe + 6)[0]
opt = struct.unpack_from("<H", data, pe + 20)[0]
base = struct.unpack_from("<I", data, pe + 24 + 28)[0]
secs = [struct.unpack_from("<IIII", data, pe + 24 + opt + i * 40 + 8) for i in range(nsec)]
for a in sys.argv[2:]:
    va, fmt = a.split(":")
    rva = int(va, 16) - base
    for vsz, sva, rsz, raw in secs:
        if sva <= rva < sva + max(vsz, rsz):
            off = raw + rva - sva
            print(va, fmt, struct.unpack_from("<" + fmt, data, off) if rva - sva < rsz else "(bss)")
            break
