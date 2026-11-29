"""Apply the "Say Hello To My Little Friend" broken-fence shortcut to any C4_3 (e.g. the HiRes one).

python c47_fence.py FENCE_MOD_C4_3.zip TARGET_C4_3.zip OUT.zip

The fence mod (made in c47edit on the vanilla level) differs from vanilla in exactly two ways:
  - the fence/barbed-wire segment "Barbe_09" (Camp_Fence_09) was deleted
  - a new top-level mesh "Broken Fence Shortcut" (jagged hole, texture C4_Wire_01) was added
This script appends the new object (keeping every existing object id) and turns Barbe_09 into an
empty, zero-area mesh instead of deleting it.
"""
import os, struct, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c47spk as S, c47mesh as M

def append_mesh(T, m):
    R = lambda t: T.root.find(t)
    rev, caf, xtf, cvu = (bytearray(R(t).maindata) for t in ("REVP", "CAFP", "XTFP", "CVUP"))
    voff = len(rev) // 4; rev += m["verts"]
    qoff = len(caf) // 2; caf += m["quads"]
    toff = len(caf) // 2; caf += m["tris"]
    ftxo = 0
    if m["ftx"]:
        nf = len(m["ftx"]) // 12
        uv1 = len(cvu) // 4; cvu += m["uv1"]; uv2 = len(cvu) // 4; cvu += m["uv2"]
        ftxo = len(xtf) + 1; xtf += struct.pack("<III", uv1, uv2, nf) + m["ftx"]
        T.add_ftx_faces(nf)
    R("REVP").maindata, R("CAFP").maindata, R("XTFP").maindata, R("CVUP").maindata = bytes(rev), bytes(caf), bytes(xtf), bytes(cvu)
    return voff, qoff, toff, ftxo

def apply(fence_zip, target_zip, out_zip, log=print, add=True, hide=True):
    F, T = S.Level(fence_zip), S.Level(target_zip)
    src = F.find("Broken Fence Shortcut")
    if T.find("Broken Fence Shortcut"): raise SystemExit("target already has the shortcut")
    m = M.mesh_raw(F, src); hf = F.header(src.hoff)
    assert not (hf[9] & 0x80000000)
    tex_ok = all(t in (260,) for t in M.texids(m))
    if not tex_ok: raise SystemExit("unexpected textures %s" % M.texids(m))
    if add:
     voff, qoff, toff, ftxo = append_mesh(T, m)
     header = list(hf); header[6], header[7], header[8], header[9] = voff, qoff, toff, ftxo
     pos = struct.unpack_from("<3f", F.root.find("SOPP").maindata, hf[4])
     mtx = F.root.find("XTMP").maindata[hf[3] * 16: hf[3] * 16 + 16]
     T.append_object("Broken Fence Shortcut", header, src.dbl, pos, mtx)
     log("  added 'Broken Fence Shortcut' (%d verts, %d tris)" % (hf[10], hf[12]))
    # neutralise the old fence segment: one degenerate triangle, no texture
    bar = [o for o in T.objects if o.name == "Barbe_09" and "/".join(o.path).endswith("C4_3_Camp_02.zip/C4-3_CampFence01_8a/Camp_Fence_09")]
    if len(bar) != 1: raise SystemExit("Barbe_09 not found uniquely")
    if hide:
     empty = {"verts": b"\0" * 36, "quads": b"", "tris": struct.pack("<3H", 0, 2, 4), "ftx": b"", "uv1": b"", "uv2": b""}
     voff, qoff, toff, _ = append_mesh(T, empty)
     heads = bytearray(T.phea.maindata); hb = list(T.header(bar[0].hoff))
     hb[6], hb[7], hb[8], hb[9], hb[10], hb[11], hb[12] = voff, qoff, toff, 0, 3, 0, 1
     struct.pack_into("<15I", heads, bar[0].hoff, *hb); T.phea.maindata = bytes(heads)
     log("  emptied Barbe_09 (Camp_02 / CampFence01_8a)")
    spk = T.build_spk()
    zt = zipfile.ZipFile(target_zip)
    with zipfile.ZipFile(out_zip, "w") as zout:
        for info in zt.infolist():
            zi = zipfile.ZipInfo(info.filename, info.date_time); zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zout.writestr(zi, spk if info.filename == T.spkname else zt.read(info.filename))
    V = S.Level(out_zip); o = V.find("Broken Fence Shortcut")
    if add: assert o and M.mesh_raw(V, o)["verts"] == m["verts"] and o.id == len(V.objects)

if __name__ == "__main__":
    apply(*sys.argv[1:4], add='--no-add' not in sys.argv, hide='--no-hide' not in sys.argv)
