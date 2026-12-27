"""Automated test: the .glb importer (tools/c47_glb.py) and the final Silverballer model it puts in the levels
(feature final_model; mod/assets/models/Silverballer.glb + Silverballer Slide.glb).

  1 same as c47edit: the owner's earlier c47edit import (the hand-made C1_3's Hardballer + Hardballer_Slide came
    from `long slide silverballer.glb` / `long slide slide.glb`, source-art/HiRes/Hardballer/Final Silverballer)
    re-imported by c47_glb into that level - vertices, triangles, UVs and face flags byte-identical, every face's
    texture the same pixels. Skipped when source-art is not there (a worktree without it).
  2 the final model in the test install's C1_2: the base (Hardballer, silencer meshes left out) and the slide
    (Hardballer_Slide + its _MatPos_Activate twin) - vertex / triangle counts as in the .glb files (merged by
    position), UVs finite and within +-25, the gun the stock Hardballer's size (length 20-30 cm), the base's
    triangles (nearly) all textured, the slide sitting along the top of the base;
    test-results/glb/render.png draws base + slide from the level's own data.
  3 in the game (headless, C1_2 copy with the import): the level loads, 47 takes the loud Silverballer from the
    item menu, first person, fires 3 shots - the game keeps running; screenshots test-results/glb/*.png.
`--no-game`: parts 1-2 only.   exit 0 = pass
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import numpy as np
import c47spk as S, c47mesh as M, c47_glb as G
from c47_transplant import find_by_suffix, tex_ids
import zipfile
import build_mod as B

RUN_ALONE = True      # item menu timing (as test_quick_items)
OUT = os.path.join(TOOLS, "test-results", "glb")
_ART = ("source-art", "HiRes", "Hardballer", "Final Silverballer")
SRC_ART = os.path.join(B.C47, *_ART)                           # the main checkout; a worktree: its sibling C47 folder
if not os.path.isdir(SRC_ART): SRC_ART = os.path.join(os.path.dirname(os.path.dirname(B.C47)), "C47", *_ART)
TMP = os.path.join(TOOLS, "test-results", "glb")

def texpix(zp):
    z = zipfile.ZipFile(zp); pal = tex_ids(S.read_chunk(z.read("Pack.PAL")))
    def pix(t):
        d = pal[t].maindata; p = d.index(b"\0", 20) + 1
        return d[4:8] + d[p:]                                  # size + pixels (the name and header flags aside)
    return pix

def faces(m): return [struct.unpack_from("<6H", m["ftx"], i * 12) for i in range(len(m["ftx"]) // 12)]

def part1():
    if not os.path.isdir(SRC_ART):
        print("1 skipped: no source-art"); return True
    out = os.path.join(TMP, "fidelity.zip")
    jobs = [("Items/GunHardBaller/Hardballer", os.path.join(SRC_ART, "long slide silverballer.glb"), None),
            ("Items/GunHardBaller/Hardballer_Slide", os.path.join(SRC_ART, "long slide slide.glb"), None)]
    G.apply(B.SILVERBALLER_DONOR, out, jobs, log=lambda m: None, fill=False)   # c47edit left 6 slide faces untextured
    D, V = S.Level(B.SILVERBALLER_DONOR), S.Level(out)
    pd, pv = texpix(B.SILVERBALLER_DONOR), texpix(out)
    ok = True
    for suf, _, _ in jobs:
        a, b = M.mesh_raw(D, find_by_suffix(D, suf)), M.mesh_raw(V, find_by_suffix(V, suf))
        same = {k: a[k] == b[k] for k in ("verts", "tris", "quads", "uv1")}
        fa, fb = faces(a), faces(b)
        flags = [f[0] for f in fa] == [f[0] for f in fb]
        texsame = len(fa) == len(fb) and all(pd(x[2]) == pv(y[2]) for x, y in zip(fa, fb) if x[0] & 0x30)
        print("1 %s: %d verts, %d faces; identical to the c47edit import: %s, flags %s, textures %s"
              % (suf.split("/")[-1], a["p"][10], len(fa), same, flags, texsame))
        ok = ok and all(same.values()) and flags and texsame
    return ok

def render(V, zp, sufs, png):
    """Draw the imported meshes from the level's own data (vertices, UVs, Pack.PAL textures) side-on: a look at
    what the game got (tools/render_icon.render)."""
    import render_icon
    from PIL import Image
    pal = tex_ids(S.read_chunk(zipfile.ZipFile(zp).read("Pack.PAL"))); imgs = {}
    def img(t):
        if t not in imgs:
            d = pal[t].maindata; h, w = struct.unpack_from("<HH", d, 4); p = d.index(b"\0", 20) + 5
            imgs[t] = np.frombuffer(d[p:p + w * h * 4], np.uint8).reshape(h, w, 4)[:, :, :3].astype(np.float32) / 255
        return imgs[t]
    tris, uvs, texs, cols = [], [], [], []
    for suf in sufs:
        m = M.mesh_raw(V, find_by_suffix(V, suf))
        v = np.frombuffer(m["verts"], "<f4").reshape(-1, 3) * [1, 1, -1]   # back to right-handed for the renderer
        ix = np.frombuffer(m["tris"], "<u2").reshape(-1, 3) // 2
        uv = np.frombuffer(m["uv1"], "<f4").reshape(-1, 8); k = 0
        for f, t in zip(faces(m), ix):
            tris.append(v[t])
            if f[0] & 0x30:
                c = uv[k, :6].reshape(3, 2).copy(); c[:, 1] = 1 - c[:, 1]; k += 1     # the renderer's v is bottom-up
                uvs.append(c); texs.append(img(f[2]))
            else: uvs.append(None); texs.append(None)
            cols.append(np.array([0.6, 0.6, 0.6]))
    rgb, mask = render_icon.render(tris, uvs, texs, cols, 900, False, False, 0)
    Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).save(png)

def part2():
    import headless
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    out = os.path.join(TMP, "C1_2_final.zip")
    st = G.apply(src, out, B.SILVERBALLER_GLB, log=print)
    V = S.Level(out); ok = True
    vb = {}
    for suf, glb, excl in B.SILVERBALLER_GLB:
        m = M.mesh_raw(V, find_by_suffix(V, suf)); s = st[suf]
        v = np.frombuffer(m["verts"], "<f4").reshape(-1, 3); vb[suf] = v
        uv = np.frombuffer(m["uv1"], "<f4").reshape(-1, 8)[:, :6]
        fl = faces(m)
        parts = G.load_parts(glb, excl)
        nv = len({tuple(np.float32(x) for x in p) for q in parts for p in q["pos"]})
        nt = sum(len(q["tris"]) for q in parts)
        good = (m["p"][10] == nv and m["p"][12] == nt and np.isfinite(uv).all() and np.abs(uv).max() <= 25
                and sum(1 for f in fl if f[0] & 0x20) >= 0.95 * len(fl))      # (the slide.glb has 6 faces without UVs: G.fill_untextured)
        print("2 %s: %d verts (glb %d), %d tris (glb %d), UVs %.2f..%.2f, bbox %s - %s, textures %s"
              % (suf.split("/")[-1], m["p"][10], nv, m["p"][12], nt, uv.min(), uv.max(), v.min(0).round(1), v.max(0).round(1),
                 M.texids(m)))
        ok = ok and good
    render(V, out, [s for s, _, _ in B.SILVERBALLER_GLB[:2]], os.path.join(OUT, "render.png"))
    base, slide = vb["Items/GunHardBaller/Hardballer"], vb["Items/GunHardBaller/Hardballer_Slide"]
    length = base[:, 2].max() - base[:, 2].min()
    on_top = (slide[:, 2].min() >= base[:, 2].min() - 1 and slide[:, 2].max() <= base[:, 2].max() + 1
              and slide[:, 0].mean() > base[:, 0].mean())
    print("2 base length %.1f cm (stock Hardballer 21.8), slide along the base: %s" % (length, on_top))
    return ok and 20 < length < 30 and on_top, out

def part3(level_zip, key="glb_final", out=OUT, chapter="C1_HongKong", item="hardballer", fp_keys=("v", "v")):
    """In the game: level_zip loads, 47 takes the gun whose item-menu row contains `item` (GunHardBaller), fires 3 shots
    in first person."""
    import headless
    from test_quick_items import bar_row
    u32 = headless.u32
    os.makedirs(out, exist_ok=True)
    path, rel = headless.cached_level(chapter, lambda p: __import__("shutil").copy2(level_zip, p),
                                      key=(key, ), depends=[level_zip])
    ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
    ok = False
    try:
        g.advance(2)
        got = None; seen = []
        for _ in range(40):                                    # menu rows are the item objects' names: GunHardBaller...
            g.press("pagedown"); g.step(3)
            _, name = bar_row(g); seen.append(name)
            if item in name.lower(): got = name; break
        if not got: print("3 item menu rows seen:", seen)
        u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
        g.advance(1.5); g.shot(os.path.join(out, "third_person.png"))
        for k in fp_keys: g.press(k); g.advance(1)
        g.advance(0.5)
        r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
        for k in range(3):
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(2); g.shot(os.path.join(out, "fire_%d.png" % k))
            u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(0.6)
        alive = g.alive()
        print("3 item menu: %s taken; three shots in first person, game still running: %s" % (got, alive))
        ok = bool(got) and alive
    finally:
        g.close()
    return ok

def main():
    os.makedirs(OUT, exist_ok=True)
    ok1 = part1()
    ok2, lvl = part2()
    ok3 = True if "--no-game" in sys.argv else part3(lvl)
    ok = ok1 and ok2 and ok3
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
