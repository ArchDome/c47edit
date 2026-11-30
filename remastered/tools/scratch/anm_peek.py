"""Scratch: dump tags 6/7/8 multidata sizes + heads and the start of 47's first animations in tag 5."""
import os, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import c47spk as S
c = S.read_chunk(zipfile.ZipFile(os.path.join(C47, "mod/handmade/C1_HongKong/C1_2.zip")).read("Pack.ANM"))
T = {}
for s in c.subchunks: T.setdefault(s.tag, []).append(s)
for t in (6, 7, 8):
    s = T[t][0]
    print("tag", t, "main", s.maindata.hex(), "multi sizes", [len(m) for m in s.multidata])
    for m in s.multidata: print("   ", m[:48].hex(" "))
blob = T[5][0].maindata
s01 = T[10][0]
for k in s01.subchunks[:4]:
    w = struct.unpack("<33I", k.maindata[:132])
    nm = k.maindata[:64].split(b"\0")[0].decode()
    off = w[32]
    print(nm, "off %x" % off, "fields", ["%x" % x for x in w[16:]])
    print("   ", blob[off:off + 96].hex(" "))
offs = sorted(struct.unpack("<I", k.maindata[128:132])[0] for s in T[10] for k in s.subchunks)
print("first offs", ["%x" % o for o in offs[:10]], "blob len %x" % len(blob))
