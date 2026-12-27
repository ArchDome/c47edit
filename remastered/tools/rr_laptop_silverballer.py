"""Laptop shop: the (i) preview of the loud pistol shows the Silverballer you get in game, not the stock Hardballer
(playtest 004: "they must match").

The preview (StateWeapon, HitmanDlc 0xfd408a0) loads the hi-res model named by the engine's item table
(GunHardBaller -> "Weapons\\Hardballer_Hires", rr_laptop_hires.py) from the laptop's Items_hires.zip clip group:
the ZGROUP Weapons/Hardballer_Hires with ONE mesh, Hardballer_Hires (1013 verts; length along x, muzzle at -x,
grip down at -z). The game's Silverballer is your c47edit import (mod/handmade/C1_HongKong/C1_3.zip, the
build's SILVERBALLER_DONOR): two meshes, Items/GunHardBaller/Hardballer (frame, 555 verts) and Hardballer_Slide
(280), length along z (muzzle at +z, grip at z ~ 9), up = +x, thickness y 0..4.2.
This clones Hardballer_Hires as a sibling (Hardballer_Hires_Slide: same position / matrix) and transplants the two
meshes into the pair (c47_transplant with a target map), each vertex turned into the hi-res axes - X = -z, Y = y,
Z = x (determinant +1: faces keep their winding) - scaled to fit the stock model's box (the larger of the two
ratios that keeps it inside) and centred on it. Textures come along (new ids in the laptop's packs).

python rr_laptop_silverballer.py LAPTOP.zip OUT.zip [DONOR.zip]
"""
import os, struct, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c47spk as S, c47mesh as M
from c47_transplant import transplant, find_by_suffix, path_key

HERE = os.path.dirname(os.path.abspath(__file__))
DONOR = os.path.join(os.path.dirname(HERE), "mod", "handmade", "C1_HongKong", "C1_3.zip")
FRAME, SLIDE = "Items/GunHardBaller/Hardballer", "Items/GunHardBaller/Hardballer_Slide"
HIRES = "Weapons/Hardballer_Hires/Hardballer_Hires"
HIRES_SLIDE = "Weapons/Hardballer_Hires/Hardballer_Hires_Slide"


def verts(lv, suffix):
    return np.frombuffer(M.mesh_raw(lv, find_by_suffix(lv, suffix))["verts"], "<f4").reshape(-1, 3).astype(np.float64)


# the silenced pistol's hi-res (Weapons/Beretta92_Silenced_Hires/Beretta92_Silenced_Hires01/BerettaSilencedHires, one
# mesh, 1014 verts) is turned differently: long along y, thick x, tall z. SD_SIGN = +1: muzzle at +y.
SD_FRAME, SD_SLIDE = "Items/GunBeretta92_Silenced/Beretta92Silenced", "Items/GunBeretta92_Silenced/Beretta92Silenced_Slide"
SD_HIRES = "Beretta92_Silenced_Hires/Beretta92_Silenced_Hires01/BerettaSilencedHires"
SD_HIRES_SLIDE = "Beretta92_Silenced_Hires/Beretta92_Silenced_Hires01/BerettaSilencedHires_Slide"
SD_SIGN = 1.0


def make_xform(donor_lv, laptop_lv, frame=FRAME, slide=SLIDE, hires=HIRES, kind="loud"):
    """fn(vertex bytes) -> vertex bytes: donor item axes -> the hi-res model's, fitted into its box."""
    d = np.vstack([verts(donor_lv, frame), verts(donor_lv, slide)])
    h = verts(laptop_lv, hires)
    if kind == "loud":      # donor (x up, y thick, z long, muzzle +z) -> hi-res (x long, muzzle -x; y thick; z up)
        turn = lambda v: np.stack([-v[:, 2], v[:, 1], v[:, 0]], axis=1)
        long_ax, up_ax = 0, 2
    elif np.ptp(h, 0).argmax() == 2:   # a hand-made laptop's SD hi-res (C1_2) already has the donor's axes: x up,
        turn = lambda v: v.copy()      # y thick, z long - keep them (a y fit squeezed it to a speck, 2026-12-10)
        long_ax, up_ax = 2, 0
    else:                   # -> hi-res (x thick, y long, muzzle +y * SD_SIGN; z up): X = y, Y = z, Z = x (det +1)
        turn = lambda v: np.stack([SD_SIGN * v[:, 1], SD_SIGN * v[:, 2], v[:, 0]], axis=1)
        long_ax, up_ax = 1, 2
    t = turn(d)
    dmin, dmax, hmin, hmax = t.min(0), t.max(0), h.min(0), h.max(0)
    s = float(min((hmax - hmin)[long_ax] / (dmax - dmin)[long_ax], (hmax - hmin)[up_ax] / (dmax - dmin)[up_ax]))
    dc, hc = (dmin + dmax) / 2, (hmin + hmax) / 2
    def fn(b):
        v = np.frombuffer(b, "<f4").reshape(-1, 3).astype(np.float64)
        return ((turn(v) - dc) * s + hc).astype("<f4").tobytes()
    return fn, s


def stock_pistols(zip_path, clean_zip, game_dir, log=lambda m: None):
    """Gun choice "original": the shop's Hardballer and Beretta 92SD previews are the game's own again (in place). The
    hand-made C1_2 laptop (c47edit) holds a Silverballer in both, so its shop showed a Silverballer SD on the Beretta 92SD
    row; its other models (Desert Eagle, R93) stay. clean_zip: the same laptop of the clean install. Returns the parts."""
    import c47_unrepeat, c47lvl
    lv, C = S.Level(zip_path), S.Level(clean_zip)
    one = lambda l, s: ([o for o in l.objects if path_key(o, 3) == s and M.has_mesh(l, o)] + [None])[0]
    parts = [s for s in (HIRES, SD_HIRES) if one(lv, s) and one(C, s)
             and M.mesh_raw(lv, one(lv, s))["verts"] != M.mesh_raw(C, one(C, s))["verts"]]
    if not parts: return []
    full, tmp = zip_path + ".clean.zip", zip_path + ".stock.zip"
    try:
        c47_unrepeat.convert(clean_zip, full, game_dir)      # the clean laptop's textures are in the shared Repeat packs
        transplant(full, zip_path, tmp, parts, log=log)
        lv, C = S.Level(tmp), S.Level(clean_zip)             # the hand-made SD also lies another way round: placement too
        for s in parts:
            a, b = one(lv, s), one(C, s); h = C.header(b.hoff)
            xt = lv.root.find("XTMP"); x = bytearray(xt.maindata); x += bytes(-len(x) % 16)
            x += C.root.find("XTMP").maindata[h[3] * 16: h[3] * 16 + 16]; xt.maindata = bytes(x)
            c47lvl._set_hword(lv, a, 3, len(x) // 16 - 1)
            c47lvl.set_pos(lv, a, list(struct.unpack_from("<3f", C.root.find("SOPP").maindata, h[4])))
        lv.dirty.add(lv.objects[0]); lv.save(full); os.replace(full, zip_path)
    finally:
        for f in (full, tmp):
            if os.path.exists(f): os.remove(f)
    return parts


def texture_all_faces(zip_path, suffixes, log=lambda m: None):
    """Give every untextured face of these meshes a texture and its own UV record (in place). The engine reads
    the UV list by FACE NUMBER, while the file holds records for the textured faces only: each untextured face shifts the
    UVs of every face after it by one (c47_glb.fill_untextured, which fixes the models the build imports). This does the
    same for meshes made by hand in c47edit: C1_2's laptop, and C1_3's slide when final_model is off.
    A filled face takes the texture and one plain texel of a textured face that shares a corner with it (else the first
    textured face). Vertices, triangles and all other faces' UVs stay. Returns the number of faces filled."""
    lv = S.Level(zip_path); heads = bytearray(lv.phea.maindata); total = 0
    R = lambda t: lv.root.find(t)
    for suf in suffixes:
        hits = [o for o in lv.objects if path_key(o, suf.count("/") + 1) == suf and M.has_mesh(lv, o)]
        if len(hits) != 1: continue
        m = M.mesh_raw(lv, hits[0]); p = m["p"]
        faces = [list(struct.unpack_from("<6H", m["ftx"], i * 12)) for i in range(len(m["ftx"]) // 12)]
        bare = [i for i, f in enumerate(faces) if not f[0] & 0x30]
        if not bare or len(bare) == len(faces): continue
        if p[9] & 0x80000000 or m["quads"] or m["uv2"]:
            log("  %s: quads / lightmaps / animated textures, untextured faces left" % suf); continue
        tri = np.frombuffer(m["tris"], "<u2").reshape(-1, 3)
        recs = np.frombuffer(m["uv1"], "<f4").reshape(-1, 8); uv = np.zeros((len(faces), 8), "<f4")
        uv[[i for i in range(len(faces)) if i not in set(bare)]] = recs
        solid = [i for i in range(len(faces)) if i not in set(bare)]
        for i in bare:
            j = next((k for k in solid if set(tri[k]) & set(tri[i])), solid[0])
            faces[i][0], faces[i][2] = faces[j][0], faces[j][2]
            uv[i, :6] = np.tile(uv[j, :6].reshape(3, 2).mean(0), 3)
        xtf, cvu = bytearray(R("XTFP").maindata), bytearray(R("CVUP").maindata)
        uvo = len(cvu) // 4; cvu += uv.tobytes()
        ftxo = len(xtf) + 1
        xtf += struct.pack("<III", uvo, len(cvu) // 4, len(faces)) + b"".join(struct.pack("<6H", *f) for f in faces)
        lv.add_ftx_faces(len(faces))
        R("XTFP").maindata, R("CVUP").maindata = bytes(xtf), bytes(cvu)
        struct.pack_into("<I", heads, hits[0].hoff + 36, ftxo)
        total += len(bare); log("  %s: %d untextured faces filled" % (suf, len(bare)))
    if total:
        lv.phea.maindata = bytes(heads); lv.dirty.add(lv.objects[0])
        tmp = zip_path + ".uv.zip"; lv.save(tmp); os.replace(tmp, zip_path)
    return total


def apply_zip(laptop_zip, out_zip, donor_zip=DONOR, game_dir=None, log=lambda m: None, hires=HIRES, hires_slide=HIRES_SLIDE,
              silenced=True, sd_hires=None, sd_hires_slide=None):
    """True when the laptop's preview model was replaced. A laptop without its own Pack.PAL / Pack.DXT (it uses the
    global Repeat packs) is expanded first (c47_unrepeat, as rr_laptop_hires does; game_dir = the clean install)."""
    import zipfile
    if "Pack.PAL" not in zipfile.ZipFile(laptop_zip).namelist():
        import c47_unrepeat
        full = os.path.join(tempfile.gettempdir(), "c47_sbu_%d_%s" % (os.getpid(), os.path.basename(laptop_zip)))
        c47_unrepeat.convert(laptop_zip, full, game_dir or os.path.join(os.path.dirname(HERE), "Hitman Codename 47 GOG FRESH"))
        try: return apply_zip(full, out_zip, donor_zip, game_dir, log, hires, hires_slide, silenced, sd_hires, sd_hires_slide)
        finally: os.remove(full)
    lv = S.Level(laptop_zip)
    hits = [o for o in lv.objects if path_key(o, 3) == hires]
    if len(hits) != 1: return False
    if not any(path_key(o, 3) == hires_slide for o in lv.objects):
        lv.clone_subtree(hits[0], name=hires_slide.rsplit("/", 1)[1])
    tmp = os.path.join(tempfile.gettempdir(), "c47_sb_%d_%s" % (os.getpid(), os.path.basename(laptop_zip)))
    lv.save(tmp)
    D = S.Level(donor_zip)
    fn, s = make_xform(D, S.Level(tmp), hires=hires)
    out_tmp = out_zip + ".sb.zip"
    transplant(donor_zip, tmp, out_tmp, [FRAME, SLIDE], log=log, target_of={FRAME: hires, SLIDE: hires_slide},
               vert_xform={FRAME: fn, SLIDE: fn})
    os.replace(out_tmp, out_zip); os.remove(tmp)
    texture_all_faces(out_zip, [hires, hires_slide], log)
    log("  Silverballer preview model (scale %.3f)" % s)
    if silenced: apply_silenced(out_zip, donor_zip, log, sd_hires or SD_HIRES, sd_hires_slide or SD_HIRES_SLIDE)
    return True


def apply_silenced(zip_path, donor_zip=DONOR, log=lambda m: None, sd_hires=SD_HIRES, sd_hires_slide=SD_HIRES_SLIDE,
                   frame=SD_FRAME, slide=SD_SLIDE):
    """The same for the silenced pistol's preview (Silverballer SD): its hi-res is the Beretta92_Silenced_Hires clip
    group (the engine's item table: GunBeretta92_Silenced). Returns True when replaced. frame / slide: the donor's
    parts to show (default its GunBeretta92_Silenced - in C1_3 that is the Beretta 92SD; rr_new_pistols passes the
    Hardballer parts of a donor that carries the Silverballer WITH its silencer). Both item frames have the same mesh
    axes (x up, y thick, z long, muzzle +z), so make_xform's "sd" turn fits either."""
    lv = S.Level(zip_path)
    hits = [o for o in lv.objects if path_key(o, 3) == sd_hires]
    if len(hits) != 1: return False
    if not any(path_key(o, 3) == sd_hires_slide for o in lv.objects):
        lv.clone_subtree(hits[0], name=sd_hires_slide.rsplit("/", 1)[1])
    tmp = zip_path + ".sd.zip"
    lv.save(tmp)
    D = S.Level(donor_zip)
    fn, s = make_xform(D, S.Level(tmp), frame, slide, sd_hires, "sd")
    out_tmp = zip_path + ".sd2.zip"
    transplant(donor_zip, tmp, out_tmp, [frame, slide], log=log, target_of={frame: sd_hires, slide: sd_hires_slide},
               vert_xform={frame: fn, slide: fn})
    os.replace(out_tmp, zip_path); os.remove(tmp)
    texture_all_faces(zip_path, [sd_hires, sd_hires_slide], log)
    log("  Silverballer SD preview model (scale %.3f)" % s)
    return True


if __name__ == "__main__":
    print(apply_zip(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else DONOR, log=print))
