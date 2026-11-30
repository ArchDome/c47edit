"""Scratch: expand stock GOG C1_2 PackRepeat.ANM and compare with the c47edit-saved full Pack.ANM in mod/handmade."""
import os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import anm_expand as E, anm_decode as A

FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
z = zipfile.ZipFile(os.path.join(FRESH, "C1_HongKong", "C1_2.zip"))
full = E.expand_anm(z.read(E.member(z, "PackRepeat.ANM")), open(os.path.join(FRESH, "Repeat.ANM"), "rb").read())
ref = zipfile.ZipFile(os.path.join(C47, "mod", "handmade", "C1_HongKong", "C1_2.zip")).read("Pack.ANM")
print("expanded %d bytes, handmade %d bytes, byte-identical: %s" % (len(full), len(ref), full == ref))
a, b = A.Anm(full), A.Anm(ref)
print("sets", len(a.sets), len(b.sets), "top-level tags", [s.tag for s in a.root.subchunks] == [s.tag for s in b.root.subchunks])
for sa, sb in zip(a.root.subchunks, b.root.subchunks):
    if sa.maindata != sb.maindata or sa.multidata != sb.multidata:
        print("  tag %d differs: main %d/%d multi %s/%s" % (sa.tag, len(sa.maindata), len(sb.maindata),
              [len(x) for x in sa.multidata], [len(x) for x in sb.multidata]))
n = bad = 0
for si in range(len(a.sets)):
    ra = list(a.records(si)); rb = list(b.records(si))
    if [x[0] for x in ra] != [x[0] for x in rb]:
        print("  set %d clip lists differ" % si)
    for (nm, ma), (_, mb) in zip(ra, rb):
        da, db = A.decode(a, si, ma), A.decode(b, si, mb)
        n += 1
        if da[2] != db[2] or da[3] != db[3] or da[0] != db[0]:
            bad += 1; print("  differs:", si, nm)
print("clips compared %d, decode differences %d" % (n, bad))
