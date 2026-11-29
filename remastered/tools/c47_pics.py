"""Export ZPICOBJ pictures (HUD icons, laptop screens...) from a Hitman: Codename 47 level ZIP to PNG.

Usage:
  python c47_pics.py LEVEL.zip OUTDIR [--match REGEX] [--list]

Picture pixels live inside the scene (Pack.SPK, DBL entry "Squares"), not in the texture packs.
Decoding follows c47edit's UnsplitDblImage (AdrienTD, GPL-3.0).
"""
import argparse, os, re, struct, sys, zipfile
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "mind palace", "tools"))
from c47_to_glb import load_chunk, read_header  # noqa: E402

def dbl_full(buf, off):
    """All entries of a DBL list as (type, value); DATA entries keep their bytes."""
    out = []
    ds = struct.unpack_from("<I", buf, off)[0] & 0xFFFFFF
    p = off + 4
    while p - off < ds:
        b = buf[p]
        if b == 0xFF: break
        t = b & 0x3F; p += 1
        v = None
        if t in (0, 6): pass
        elif t == 1: v = struct.unpack_from("<d", buf, p)[0]; p += 8
        elif t == 2: v = struct.unpack_from("<f", buf, p)[0]; p += 4
        elif t in (3, 8, 10, 11): v = struct.unpack_from("<I", buf, p)[0]; p += 4
        elif t in (4, 5):
            e = buf.index(b"\0", p); v = buf[p:e].decode("latin-1"); p = e + 1
        elif t == 7:
            n = struct.unpack_from("<I", buf, p)[0]; v = bytes(buf[p + 4:p + n]); p += n
        elif t == 9: p += struct.unpack_from("<I", buf, p)[0]
        elif t == 12: p += struct.unpack_from("<I", buf, p)[0] & 0xFFFFFF
        else: raise ValueError("unknown DBL type %d" % t)
        out.append((t, v))
    return out

def swap_rb(c):
    return (c & 0xFF00FF00) | ((c >> 16) & 0xFF) | ((c & 0xFF) << 16)

def unsplit(data, fmt, width, height, opacity):
    """Port of c47edit UnsplitDblImage -> HxWx4 uint8 RGBA."""
    out = np.full(width * height, 0xFFFF00FF, np.uint32)
    p = 0
    def r32():
        nonlocal p; v = struct.unpack_from("<i", data, p)[0]; p += 4; return v
    def r16():
        nonlocal p; v = struct.unpack_from("<h", data, p)[0]; p += 2; return v
    has_extra = False
    nq = r32()
    if nq == 0x40000001:
        nq = r32(); has_extra = True
    nq &= 0xFFFFFF
    nv = r32()
    quads = [[r32() for _ in range(4)] for _ in range(nq)]
    verts = [[r32() for _ in range(2)] for _ in range(nv)]
    pal = None
    if 2 <= fmt <= 4:
        npal = r32()
        pal = [swap_rb(struct.unpack_from("<I", data, p + 4 * i)[0]) for i in range(npal)]
        p += 4 * npal
    for q in quads:
        xs = [verts[i][0] for i in q]; ys = [verts[i][1] for i in q]
        lx, ly = min(xs), min(ys)
        if has_extra: r32()
        dw, dh, s2, s3 = r16(), r16(), r16(), r16()
        rw = s2 if s2 >= 0 else dw; rh = s3 if s3 >= 0 else dh
        def put(dx, dy, c):
            if dx < rw and dy < rh and 0 <= ly + dy < height and 0 <= lx + dx < width:
                out[(ly + dy) * width + lx + dx] = c
        if fmt in (0, 1):   # 1 = ARGB: same 32-bit layout (size matches); c47edit doesn't decode it
            px = np.frombuffer(data, np.uint32, dw * dh, p); p += 4 * dw * dh
            for dy in range(dh):
                for dx in range(dw):
                    put(dx, dy, swap_rb(int(px[dy * dw + dx])))
        elif fmt == 2:
            for dy in range(dh):
                for dx in range(dw):
                    put(dx, dy, pal[data[p]]); p += 1
        elif fmt == 3:
            idx = data[p:p + dw * dh]; p += dw * dh
            alp = data[p:p + dw * dh]; p += dw * dh
            for dy in range(dh):
                for dx in range(dw):
                    put(dx, dy, (pal[idx[dy * dw + dx]] & 0xFFFFFF) | (alp[dy * dw + dx] << 24))
        elif fmt == 4:
            for dy in range(dh):
                for dx in range(0, dw, 2):
                    b = data[p]; p += 1
                    put(dx, dy, pal[b & 15]); put(dx + 1, dy, pal[b >> 4])
        else:
            raise ValueError("picture format %d not supported" % fmt)
    if opacity: out ^= 0xFF000000
    else: out |= 0xFF000000
    return out.view(np.uint8).reshape(height, width, 4).copy()

FORMATS = {0: "RGB", 1: "ARGB", 2: "256", 3: "256A", 4: "16"}

def find_pictures(zpath):
    z = zipfile.ZipFile(zpath)
    names = {n.lower(): n for n in z.namelist()}
    spk = load_chunk(z.read(names["pack.spk"]))
    G = spk.find
    prot, phea, pnam, pdbl = G("TORP"), G("AEHP"), G("MANP"), G("LBDP")
    pics = []
    def visit(c, path):
        p = read_header(phea.maindata, c.tag & 0xFFFFFF)
        e = pnam.maindata.index(b"\0", p[2]); name = pnam.maindata[p[2]:e].decode("latin-1")
        here = path + [name]
        try:
            ents = dbl_full(pdbl.maindata, p[0])
        except Exception:
            ents = []
        for i, (t, v) in enumerate(ents):
            # ZPICOBJ: data Squares; subpic PicName; PicSize[2]; PicSplits[2]; Opacity; ... PictureFormat at +12
            if t == 7 and v and i + 13 < len(ents) and ents[i + 1][0] == 4 and ents[i + 2][0] == 3:
                w, h = ents[i + 2][1], ents[i + 3][1]
                pics.append({"path": "/".join(here), "name": name, "file": ents[i + 1][1],
                             "w": w, "h": h, "opacity": ents[i + 6][1], "fmt": ents[i + 12][1],
                             "data": v})
                break
        for sc in c.subchunks:
            visit(sc, here)
    for sc in prot.subchunks:
        visit(sc, [])
    return pics

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("zip"); ap.add_argument("outdir", nargs="?")
    ap.add_argument("--match", default="")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    pics = [q for q in find_pictures(a.zip) if re.search(a.match, q["path"], re.I)]
    seen = set()
    for q in pics:
        print("%-45s %4dx%-4d %-4s opac=%s %7d B  %s" % (q["name"], q["w"], q["h"], FORMATS.get(q["fmt"], q["fmt"]),
                                                     q["opacity"], len(q["data"]), q["path"]))
        if a.list or not a.outdir: continue
        os.makedirs(a.outdir, exist_ok=True)
        fn = q["name"] if q["name"] not in seen else q["name"] + "_" + str(len(seen))
        seen.add(q["name"])
        img = unsplit(q["data"], q["fmt"], q["w"], q["h"], q["opacity"])
        Image.fromarray(img, "RGBA").save(os.path.join(a.outdir, fn + ".png"))

if __name__ == "__main__":
    main()
