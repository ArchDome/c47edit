"""Static test (no game run): tools/c47_head_textures.py decodes the palette texture of 47's bald head in every level that has it (size, palette
indices, UV coordinates of the head faces inside 0..1) and the decoded image is not blank. `--stock` = a decoder that returns black (expected FAIL)."""
import os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..")))
import c47spk as S, c47skin as K, c47_head_textures as T
from PIL import Image

STOCK = "--stock" in sys.argv   # its --stock as a module switch
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)

def main():
    stock = STOCK
    n = bad = 0
    for z in K.levels(K.FRESH):
        if "Cutscenes" in z or "_Laptop" in z or "_Pre" in z: continue
        if not any(x.lower() == "pack.spk" for x in zipfile.ZipFile(z).namelist()): continue
        lv = S.Level(z); hf = T.head_faces(lv)
        if not hf: continue
        tex = T.pack_textures(z)
        for path, sel in hf[:1]:
            for tid in {t for t, uv in sel}:
                try:
                    name, img = T.decode_paln(tex[tid])
                    if stock: img = Image.new("RGBA", img.size, (0, 0, 0, 255))
                    lum = sum(img.convert("L").resize((16, 16)).getdata()) / 256
                    uvs = [c for t, uv in sel if t == tid for c in uv]
                    ok = img.size[0] >= 128 and lum > 40 and all(-0.01 <= c[0] <= 1.01 and -0.01 <= c[1] <= 1.01 for c in uvs)
                except Exception as e:
                    ok = False; name = str(e)
                n += 1; bad += (not ok)
                if not ok: print("  FAIL", os.path.basename(z), tid, name)
    print("%d head textures decoded, %d failures" % (n, bad))
    ok = n >= 10 and bad == 0
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
