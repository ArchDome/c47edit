"""Scratch: read doubles from HitmanDlc.dlc (clean install, read in place) at preferred-base VAs."""
import glob, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(os.path.dirname(HERE))
path = glob.glob(os.path.join(C47, "Hitman Codename 47 GOG FRESH", "**", "HitmanDlc.dlc"), recursive=True)[0]
d = open(path, "rb").read()
pe = struct.unpack_from("<I", d, 0x3c)[0]
nsec = struct.unpack_from("<H", d, pe + 6)[0]; opt = struct.unpack_from("<H", d, pe + 20)[0]
base = struct.unpack_from("<I", d, pe + 24 + 28)[0]
secs = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vs, va, rs, ro = struct.unpack_from("<4I", d, o + 8)
    secs.append((va, max(vs, rs), ro))
def rd(va, fmt):
    rva = va - base
    for sva, sz, ro in secs:
        if sva <= rva < sva + sz: return struct.unpack_from(fmt, d, ro + rva - sva)[0]
for a in sys.argv[1:]:
    print(a, rd(int(a, 16), "<d"))
