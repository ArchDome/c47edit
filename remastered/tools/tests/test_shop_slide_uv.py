"""Test: the Silverballer's slide carries the insignia and lettering where the model has them, in the laptop shop's (i)
previews and in the missions (owner 2026-12-24: "The hitman insignia is distorted and way off to the side. And the usual
text that is written on the slide is gone!").

The engine reads a mesh's UV list by FACE NUMBER; the list holds records for the textured faces only. Silverballer
Slide.glb has six faces without a texture (0, 1, 72-75), so all its other faces took a neighbour's UVs, in the shop and in the
missions (tasks/notes/shop-ballers-1224.md). Here every slide is read as the engine reads it and compared per face with
the .glb: texture (name + pixels) and the three corners' UVs; every face must have a texture.

Default: C2_1's clean laptop through rr_new_pistols.preview_zip and C2_1's clean mission through rr_new_pistols.apply_zip,
then build/release. --dir DIR: a built folder (a playtest copy) only: every laptop and mission in it, also hand-made shop
models that carry the slide's texture (C1_2's silenced pistol: a texture on every face).
Static, no game run. --old: without the fix (expected FAIL).

python test_shop_slide_uv.py [--dir BUILT_LEVELS_DIR] [--old]
"""
import glob, os, shutil, struct, sys, tempfile, zipfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import c47spk as S, c47mesh as M, c47_glb as G
from c47_transplant import path_key, tex_ids

FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
SLIDE_TEX = "flipped baller texture"                  # the slide's sides: insignia, lettering, serrations
ok = True

def check(name, cond, extra=""):
    global ok; ok &= bool(cond)
    if not cond or "--verbose" in sys.argv or "--dir" not in sys.argv: print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def model():
    """Per face of the slide's .glb: (texture name, pixels, 6 UV floats), or None for a face without a texture."""
    out = []
    for p in G.load_parts(os.path.join(C47, "mod", "assets", "models", "Silverballer Slide.glb")):
        for t in p["tris"]:
            out.append((p["texname"], p["image"].tobytes(), np.array([p["uv"][int(i)] for i in t], "<f4").ravel())
                       if p["uv"] is not None and p["image"] is not None else None)
    return out

def textures(path):
    """texture id -> (name, pixels)."""
    if "Pack.PAL" not in zipfile.ZipFile(path).namelist(): return {}
    out = {}
    for i, c in tex_ids(S.read_chunk(zipfile.ZipFile(path).read("Pack.PAL"))).items():
        d = c.maindata; e = d.find(b"\0", 20)
        if e > 0: out[i] = (d[20:e].decode("latin-1"), d[e + 5:])
    return out

def engine_faces(lv, o, tex):
    """Per face (texture name, pixels, 6 UV floats) as the engine reads it: UV record = face number. None: no texture."""
    m = M.mesh_raw(lv, o); u = lv.root.find("CVUP").maindata
    f0 = m["p"][9] & 0x7FFFFFFF
    if not f0 or m["p"][9] & 0x80000000: return []
    uvo = struct.unpack_from("<I", lv.root.find("XTFP").maindata, f0 - 1)[0] * 4; out = []
    for i in range(len(m["ftx"]) // 12):
        f = struct.unpack_from("<6H", m["ftx"], 12 * i); a = uvo + 32 * i
        out.append(tex.get(f[2], ("?", b"")) + (np.frombuffer(u[a: a + 24], "<f4"),) if f[0] & 0x30 else None)
    return out

def level(path, want):
    """Every slide in one laptop or mission; returns how many were compared."""
    lv = S.Level(path); tex = textures(path); n = 0
    if not any(v[0] == SLIDE_TEX for v in tex.values()): return 0
    laptop = "_laptop" in path.lower()
    for o in lv.objects:
        full = "/".join(o.path + [o.name])
        if not M.has_mesh(lv, o) or ("_Hires" if laptop else "Items/Gun") not in full: continue
        got = engine_faces(lv, o, tex)
        if not any(f and f[0] == SLIDE_TEX for f in got): continue
        tag = "%s: %s" % (os.path.basename(path), path_key(o, 3)); bare = sum(f is None for f in got)
        if len(got) != len(want):                     # another model with the slide in it (hand-made, or a baked frame)
            check(tag + " has a texture on every face", not bare, "(%d without)" % bare); continue
        side = [k for k, w in enumerate(want) if w and w[0] == SLIDE_TEX]
        good = [bool(w and g and g[:2] == w[:2] and np.array_equal(g[2], w[2])) for g, w in zip(got, want)]
        check(tag, sum(good) == sum(w is not None for w in want) and not bare,
              "(%d of %d textured faces as in the model, %d of the %d with the insignia's texture; %d without a texture)"
              % (sum(good), sum(w is not None for w in want), sum(good[k] for k in side), len(side), bare))
        n += 1
    return n

def built(d, want):
    n = 0
    for z in sorted(glob.glob(os.path.join(d, "C*", "C?_?*.zip"))):
        if any(x.lower() == "pack.spk" for x in zipfile.ZipFile(z).namelist()): n += level(z, want)
    print("     %s: %d slides compared%s" % (d, n, "" if n else " (new_silverballers and silverballer are off)"))

def main():
    want = model()
    if "--old" in sys.argv:
        import rr_laptop_silverballer as R
        R.texture_all_faces = lambda *a, **k: 0; G.fill_untextured = lambda parts: parts
    if "--dir" in sys.argv: built(sys.argv[sys.argv.index("--dir") + 1], want)
    else:
        import build_mod as B, rr_new_pistols as N
        tmp = tempfile.mkdtemp(prefix="c47_slideuv_"); src = os.path.join(FRESH, "C2_RotterdamHarbor")
        try:
            z = os.path.join(tmp, "C2_1_Laptop.zip"); shutil.copy2(os.path.join(src, "C2_1_Laptop.zip"), z)
            made = N.preview_zip(z, B.preview_donor(), FRESH, B.sd_preview_donor())
            n = level(z, want); check("shop: both previews made and compared", made == 2 and n == 2, "(%d, %d)" % (made, n))
            z = os.path.join(tmp, "C2_1.zip")
            import c47_unrepeat                       # the clean missions use the shared Repeat packs (build_mod expands them)
            c47_unrepeat.convert(os.path.join(src, "C2_1.zip"), z, FRESH)
            note = N.apply_zip(z, z, glb_jobs=B.SILVERBALLER_GLB, repeat_dir=FRESH)
            n = level(z, want); check("mission: slides compared", n >= 2, "(%d; %s)" % (n, note))
        finally: shutil.rmtree(tmp, ignore_errors=True)
        if "--old" not in sys.argv: built(os.path.join(C47, "build", "release"), want)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
