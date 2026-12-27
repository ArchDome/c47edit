"""Static test (no game run): tools/c47skin.py parses and rewrites the HEAD (skinned character) block of every level pack in the clean install
byte-identically. `--stock` = a deliberately wrong rewrite (expected FAIL)."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..")))
import c47skin as K
STOCK = "--stock" in sys.argv   # a deliberately wrong rewrite (writes nothing)
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)

def main():
    if STOCK:
        K.Skin.to_bytes = lambda self: b""            # a tool that writes nothing: must fail
    bad = tot = 0
    import zipfile, c47spk as S
    for z in K.levels(K.FRESH):
        if not any(n.lower() == "pack.spk" for n in zipfile.ZipFile(z).namelist()): continue
        ok, n, errs = K.roundtrip(S.Level(z)); tot += n; bad += len(errs)
    print("%d blocks, %d failures" % (tot, bad))
    ok = tot >= 300 and bad == 0
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
