"""Scratch: animation research - C47's Pack.ANM (hand-made C1_2, full pack saved by c47edit) next to Contracts'
C02-1_MAIN.ANM (owner's copy, read locally only). Both parse as the same chunk container (c47spk.read_chunk):
print each top-level subchunk (tag, sizes, kid tags, names found in it)."""
import collections, os, re, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import c47spk as S

def tstr(t): return "%d" % t if t < 0x1000 else struct.pack(">I", t).decode("latin-1")
NAME = re.compile(rb"[A-Za-z][A-Za-z0-9_ \\]{3,}")
def names(c, n=6):
    b = c.maindata + b"".join(c.multidata)
    return [m.decode() for m in NAME.findall(b)][:n]
def show(label, c):
    print("==", label, tstr(c.tag), "subs", len(c.subchunks))
    for s in c.subchunks:
        kids = collections.Counter(tstr(k.tag) for k in s.subchunks)
        sizes = [len(k.maindata) + sum(map(len, k.multidata)) for k in s.subchunks]
        nm = names(s) or (names(s.subchunks[0]) if s.subchunks else [])
        print("  %-4s main %7d multi %4d kids %5d %s sizes %s.. names %s" % (tstr(s.tag), len(s.maindata), len(s.multidata),
              len(s.subchunks), dict(list(kids.items())[:3]), sizes[:3], nm))
    return c

c47 = show("C47 C1_2 Pack.ANM", S.read_chunk(zipfile.ZipFile(os.path.join(C47, "mod/handmade/C1_HongKong/C1_2.zip")).read("Pack.ANM")))
hc = show("Contracts C02-1 ANM", S.read_chunk(zipfile.ZipFile(os.path.join(C47, "other hitman titles/Hitman Contracts/Scenes/C02-1/C02-1_MAIN.ZIP")).read("SCENES/C02-1/C02-1_MAIN.ANM")))

def bones(c):
    b = [s for s in c.subchunks if s.tag == 4][0].maindata
    return [x.decode("latin-1") for x in b.split(b"\0") if x]
bc, bh = bones(c47), bones(hc)
print("\nC47 bones (%d): %s" % (len(bc), bc))
print("Contracts bone list (%d entries): %s" % (len(bh), bh[:80]))
anims = [x for x in bh[52:] if x[:1].isalpha() or x[:1] == "_"]
print("\nContracts animation names after the 52 bones: %d" % len(anims))
print([a for a in anims if re.search("(?i)sneak|crouch|kneel|squat|duck|cover", a)])
print(anims[:200])

print("\n--- C47 47-set (Skeleton_01) first animation headers")
s01 = [s for s in c47.subchunks if s.tag == 10][0]
print("set main:", s01.maindata.hex(" "))
for k in s01.subchunks[:3]:
    w = struct.unpack("<33I", k.maindata[:132])
    print("kid tag %d:" % k.tag, " ".join("%x" % x for x in w))
print("--- Contracts Hero set")
hs = [s for s in hc.subchunks if s.tag == 10][0]
print("set main:", hs.maindata.hex(" "))
k = hs.subchunks[0]; print("kid tag %d len %d:" % (k.tag, len(k.maindata)), " ".join("%x" % x for x in struct.unpack("<24I", k.maindata[:96])))
s14 = [s for s in hc.subchunks if s.tag == 14][0]; print("Contracts tag 14 (168 B):", s14.maindata[:84].hex(" "))
