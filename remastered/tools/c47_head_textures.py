r"""Export 47's head texture(s) from a level pack as AI-upscale input, with a UV guide (read-only on game data; output stays local).

python tools/c47_head_textures.py [LEVEL.zip] [OUTDIR]
    LEVEL.zip  default: the clean C1_1 (47's suit mesh "Hero/Ground")
    OUTDIR     default: mod/assets/textures_src  (git-ignored: game data)

For every texture used by the faces of the bald head (the faces the smooth_head feature subdivides) it writes
    <name>.png      the game's own texture, decoded from the pack (palette + index image, mip level 0): the upscaler's INPUT
    <name>_uv.png   a 4x enlargement with the head faces' UV triangles drawn over it (what to repaint / where seams are)
and reports the replacement the texture hook would use: the upscaled file belongs in mod/assets/textures/<name>.png (any
power-of-two size, same aspect; build feature hd_textures, c47gfx [Render] TextureReplace=1) - which of those already exist.
The subdivision of smooth_head does not change the UV layout: new corners get the average UV of their edge, so a repainted
head texture applies unchanged to the smoothed head. Texture format (pack chunk 'PALN', read from the data): header
{id u32, h u16, w u16, 9, flags, random, name\0}, then mip levels each as {size u32, 8-bit indices} (w*h, w*h/4, ... 1 texel), then
{colour count u32, count x RGBA}.
"""
import os, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import c47spk as S, c47skin as K, c47_smooth_head as H, c47_unrepeat as U
from c47mesh import mesh_raw
from PIL import Image, ImageDraw

DEFAULT_LEVEL = os.path.join(K.FRESH, "C1_HongKong", "C1_1.zip")
DEFAULT_OUT = os.path.join(ROOT, "mod", "assets", "textures_src")

def pack_textures(zpath):
    """{texture id: chunk data} of the level's palette textures (a fresh pack holds an index into the global Repeat.PAL)."""
    z = zipfile.ZipFile(zpath); names = {n.lower(): n for n in z.namelist()}
    if "pack.pal" in names: root = S.read_chunk(z.read(names["pack.pal"]))
    else: root = S.read_chunk(U.expand(z.read(names["packrepeat.pal"]), open(os.path.join(K.FRESH, "Repeat.PAL"), "rb").read()))
    return {struct.unpack_from("<I", c.maindata, 0)[0]: c.maindata for c in root.subchunks}

def decode_paln(d):
    """-> (name, RGBA PIL image of mip level 0) or raises ValueError."""
    tid, h, w = struct.unpack_from("<IHH", d, 0)
    e = d.index(b"\0", 20); name = d[20:e].decode("latin-1")
    body = d[e + 1:]
    n0 = struct.unpack_from("<I", body, 0)[0]
    if n0 != w * h: raise ValueError("%s: level 0 is %d bytes, expected %dx%d" % (name, n0, w, h))
    idx = body[4:4 + n0]; p = 4 + n0
    while True:                                           # skip the remaining mip levels (each {size, bytes}) up to the palette
        n = struct.unpack_from("<I", body, p)[0]
        rest = len(body) - p - 4
        if rest == 4 * n: break                            # {colour count, count x RGBA}
        p += 4 + n
        if p >= len(body): raise ValueError("%s: palette not found" % name)
    n = struct.unpack_from("<I", body, p)[0]; pal = body[p + 4:p + 4 + 4 * n]
    if max(idx) >= n: raise ValueError("%s: index %d beyond %d colours" % (name, max(idx), n))
    rgba = bytearray(w * h * 4)
    for i, v in enumerate(idx): rgba[i * 4:i * 4 + 4] = pal[v * 4:v * 4 + 4]
    return name, Image.frombytes("RGBA", (w, h), bytes(rgba))

def head_faces(lv):
    """[(object path, [(texture id, [(u,v) corners])])] for the faces the smoother subdivides, per 47 head mesh."""
    out = []
    for off, (ch, raw, objs) in K.skins(lv).items():
        sk = K.Skin.parse(ch); hi = H.head_info(sk)
        if hi is None: continue
        bone, a0, cnt, nkeys = hi
        m = mesh_raw(lv, objs[0]); faces = H.read_faces(m)
        over = {g[0] for g in sk.hpvd} | {d // 3 for d, s in sk.vrmp}
        Hs = {i for i in range(a0, a0 + cnt) if i not in over}
        sel = [(f.rec[2], f.uv) for f in faces if f.uv and all(i in Hs for i in f.v)]
        out.append((K.objpath(objs[0]), sel))
    return out

def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    zpath = a[0] if a else DEFAULT_LEVEL; out = a[1] if len(a) > 1 else DEFAULT_OUT
    os.makedirs(out, exist_ok=True)
    lv = S.Level(zpath); tex = pack_textures(zpath)
    done = {}
    for path, sel in head_faces(lv)[:1]:
        by = {}
        for tid, uv in sel: by.setdefault(tid, []).append(uv)
        print("%s: %d head faces, textures %s" % (path, len(sel), {t: len(v) for t, v in by.items()}))
        for tid, uvs in by.items():
            name, img = decode_paln(tex[tid]); w, h = img.size
            img.convert("RGB").save(os.path.join(out, name + ".png"))
            g = img.convert("RGB").resize((w * 4, h * 4), Image.NEAREST); d = ImageDraw.Draw(g, "RGBA")
            for uv in uvs:                                  # (u, v) in 0..1 with v down (row 0 first), as the engine samples
                q = [(c[0] * w * 4, c[1] * h * 4) for c in uv]
                d.line(q + [q[0]], fill=(255, 40, 40, 200), width=1)
            g.save(os.path.join(out, name + "_uv.png"))
            up = os.path.join(ROOT, "mod", "assets", "textures", name + ".png")
            have = ""
            if os.path.exists(up):
                u = Image.open(up); have = "upscale present: %dx%d (%s)" % (u.size[0], u.size[1], "aspect OK" if u.size[0] * h == u.size[1] * w else "ASPECT DIFFERS")
            else: have = "no upscale yet: put it in mod/assets/textures/%s.png" % name
            print("  %s (%dx%d, texture id %d, %d faces) -> %s.png + _uv.png; %s" % (name, w, h, tid, len(uvs), name, have))
            done[name] = (w, h)
    print("written to", out)
    return 0 if done else 1

if __name__ == "__main__":
    sys.exit(main())
