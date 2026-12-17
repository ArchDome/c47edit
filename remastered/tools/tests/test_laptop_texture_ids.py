"""Headless/static test: every face texture id of an imported mesh resolves in the level's own texture packs - also the
SECOND texture id f[4] of faces with flag 0x1000 (the Oyabun knife blade's shine map).

Playtest 032 crash (C4_1 "Find the Uwa Tribe", laptop scene push; also 030's C2_1 F11 restart, which reloads the C2_1
laptop): the armory import (rr_armory_groups -> c47lvl.import_subtree) copied CloseCombatKnifeOyabun's mesh from C1_1
into the laptop, mapped each face's texture id f[2] (1029 -> 122) but left f[4] = 1030, past the laptop's texture table
(IXTP last 145). Building the laptop scene (EngineData FUN_0ff6be00) then looked the id up past the table, got a garbage
handle and SysMem AddRef (System.dll+0x12baa) faulted on NULL - 8 of 9 headless runs of the real menu route crashed with
the playtest's C4_1_Laptop.zip, 0 of 4 with the fixed build (tools/tests notes: tasks/notes/crash-c4-1-laptop.md).

Default: builds the C4_1 laptop's armory import (the hand-made C4_1_Laptop.zip + armory_zip, as build_mod) into
test-results and checks every mesh face; also scans the test install's level zips if it exists.
--stock: scans the playtest 032 install instead (built before the fix; read-only) - expected FAIL.
exit 0 = pass
"""
import os, sys, glob, shutil, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
OUT = os.path.join(TOOLS, "test-results", "laptop_texture_ids")
PLAYTESTS = [d for d in (os.path.join(C47, "playtests"), os.path.join(C47, "..", "..", "..", "playtests")) if os.path.isdir(d)]
PT032 = os.path.join(PLAYTESTS[0] if PLAYTESTS else "", "032 2026-12-17 Fixes from 031 notes")   # worktrees: the main checkout's


def dangling(zpath):
    """[(object path, kind, id)] for face texture ids missing from the zip's packs (0x8000 = the global Repeat pack)."""
    import c47lvl as L, c47mesh as M
    lv = L.open_level(zpath)
    ids = set()
    for v in L.packs(lv).values(): ids |= set(L._texmap(v))
    bad, seen = [], set()
    for o in lv.objects:
        h = lv.header(o.hoff)
        if not ((h[5] >> 16) & 0x20) or not h[9] or h[9] in seen: continue
        seen.add(h[9])
        m = M.mesh_raw(lv, o)
        for i in range(len(m["ftx"]) // 12):
            f = struct.unpack_from("<6H", m["ftx"], i * 12)
            if f[0] & 0x30 and not f[2] & 0x8000 and f[2] not in ids: bad.append((L.path_of(o), "tex", f[2]))
            if f[0] & 0x1000 and not f[4] & 0x8000 and f[4] not in ids: bad.append((L.path_of(o), "tex2", f[4]))
    return sorted(set(bad))


def build_c41_laptop():
    os.makedirs(os.path.join(OUT, "tmp"), exist_ok=True)
    os.environ["TMP"] = os.environ["TEMP"] = os.path.join(OUT, "tmp")        # nothing on C:
    import tempfile; tempfile.tempdir = os.path.join(OUT, "tmp")
    import build_mod as B
    B.F = B.load_features(B.FEATURES)
    dst = os.path.join(OUT, "C4_1_Laptop.zip")                              # *_Laptop.zip: the armory's laptop rules
    shutil.copy2(os.path.join(B.HANDMADE, "C4_ColombianRainForest", "C4_1_Laptop.zip"), dst)
    print("  " + B.armory_zip(dst))
    return dst


def main():
    stock = "--stock" in sys.argv
    if stock:
        zips = sorted(glob.glob(os.path.join(PT032, "C*", "*_Lap[tT]op.zip")))
    else:
        zips = [build_c41_laptop()]
        import headless                                                   # the test install, if built
        zips += sorted(glob.glob(os.path.join(headless.GAME, "C*", "*.zip")))
    checks = {}
    for z in zips:
        try: bad = dangling(z)
        except Exception as e:                                            # (a few cut-scene zips have no level pack)
            print("  %s: not a level pack (%s)" % (os.path.basename(z), e)); continue
        print("  %-22s %s" % (os.path.basename(z), bad[:3] or "all face textures resolve"))
        checks["%s: every face texture id in its packs" % os.path.basename(z)] = not bad
    if not checks: checks["level zips found"] = False
    bad = [k for k, v in checks.items() if not v]
    print("PASS" if not bad else "FAIL: " + "; ".join(bad))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
