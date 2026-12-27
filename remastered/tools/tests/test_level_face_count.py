"""Static test (no game run): in every level pack of the TEST install, scene header word 1 is not below the number of face records in XTFP
(the clean install: always equal; a higher count is printed as a note).

python tools/tests/test_level_face_count.py            # every level of build/Hitman Codename 47 TEST: PASS if all counts match
python tools/tests/test_level_face_count.py --stock    # C3_1 smoothed the old way (count raised by new - old textured faces): expected FAIL

Why (playtest 015): tools that append a mesh copy (c47_smooth_head, c47_transplant, c47_glb ...) leave the old XTFP block in the pack, so the
header must grow by EVERY appended record. smooth_head added only (new - old textured faces): C3_1 came out 4688 short and the engine left
the objects at the end of the list untextured (the sky, the city backdrop and the harbour wall became flat colour). Frame test:
test_world_textures.py.
"""
import os, sys, struct, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import c47spk as S

TEST = os.path.join(C47, "build", "Hitman Codename 47 TEST")
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
STOCK = "--stock" in sys.argv   # C3_1 with the playtest 015 count rule: expected FAIL
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 6 notes: tasks/notes/test-audit-antigravity.md)

def counts(lv):
    """(header word 1, face records in XTFP)."""
    x = lv.root.find("XTFP").maindata
    i = tot = 0
    while i + 12 <= len(x):
        n = struct.unpack_from("<I", x, i + 8)[0]; tot += n; i += 12 + 12 * n
    return struct.unpack_from("<2I", lv.root.maindata, 0)[1], tot

def stock_level():
    """C3_1 smoothed with the playtest 015 count rule (for --stock)."""
    import c47_smooth_head as SH
    lv = S.Level(os.path.join(FRESH, "C3_BudapestHotel", "C3_1.zip"))
    res = SH.apply(lv, log=lambda *a: None)
    lv.add_ftx_faces(-sum(st["faces_total"][0] for n, st in res))       # = adding new - old textured faces (47's 4 untextured faces cancel)
    return [("C3_1 (old count rule)", lv)]

def levels():
    for root, dirs, files in os.walk(TEST):
        for f in sorted(files):
            if not f.lower().endswith(".zip"): continue
            if f.lower().startswith("rrtest_"): continue       # headless.private_level scratch copies (other tests' private edits)
            z = os.path.join(root, f)
            try:
                if not any(n.lower() == "pack.spk" for n in zipfile.ZipFile(z).namelist()): continue
            except zipfile.BadZipFile: continue
            yield os.path.relpath(z, TEST), S.Level(z)

def main():
    stock = STOCK
    bad = []; over = []; n = 0
    for name, lv in (stock_level() if stock else levels()):
        if lv.root.find("XTFP") is None: continue
        n += 1; h, t = counts(lv)
        if h < t: bad.append("%s: header %d, XTFP records %d (%+d)" % (name, h, t, h - t))
        elif h > t: over.append("%s: header %d > XTFP records %d (not checked: the built _Laptop packs, fine in the clean install)" % (name, h, t))
    print("%d level packs checked, %d with a wrong face count" % (n, len(bad)))
    for b in bad: print("  " + b)
    for o in over: print("  note: " + o)
    ok = n > 0 and not bad and (stock or n >= 20)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
