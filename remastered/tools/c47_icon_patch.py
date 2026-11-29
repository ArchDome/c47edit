"""Replace a ZPICOBJ picture (e.g. a green HUD weapon icon) inside a C47 level ZIP, in place.

python c47_icon_patch.py LEVEL.zip OBJECT_NAME NEW.png OUT.zip [--disable-checksum]

The new image is re-encoded in the picture's existing 256-colour tiled layout with the same palette
size, so the DBL data keeps its exact byte length and nothing else in Pack.SPK moves.
Only 256-colour pictures (format 2) are supported. OUT.zip must differ from LEVEL.zip.
"""
import argparse, struct, sys, os, zipfile, zlib
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c47_pics as P

def encode_like(old, img, opacity):
    d = bytearray(old)
    p = 0
    tag = struct.unpack_from("<I", d, 0)[0]
    has_extra = tag == 0x40000001
    if has_extra: p = 4
    nq = struct.unpack_from("<i", d, p)[0] & 0xFFFFFF; nv = struct.unpack_from("<i", d, p + 4)[0]; p += 8
    quads = [struct.unpack_from("<4i", d, p + 16 * i) for i in range(nq)]; p += 16 * nq
    verts = [struct.unpack_from("<2i", d, p + 8 * i) for i in range(nv)]; p += 8 * nv
    npal = struct.unpack_from("<i", d, p)[0]; pal_off = p + 4; p = pal_off + 4 * npal
    # quantize to the same palette size
    rgba = np.asarray(img.convert("RGBA"))
    q = img.convert("RGBA").quantize(colors=npal, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    pal = np.array(q.getpalette(rawmode="RGBA")[:npal * 4], np.uint8).reshape(-1, 4)
    if len(pal) < npal: pal = np.vstack([pal, np.zeros((npal - len(pal), 4), np.uint8)])
    idx = np.asarray(q)
    for i, (r, g, b, a) in enumerate(pal):
        stored_a = (255 - a) if opacity else a
        d[pal_off + 4 * i:pal_off + 4 * i + 4] = bytes((b, g, r, stored_a))
    H, W = idx.shape
    for t, qd in enumerate(quads):
        xs = [verts[k][0] for k in qd]; ys = [verts[k][1] for k in qd]; lx, ly = min(xs), min(ys)
        sum_off = None
        if has_extra: sum_off = p; p += 4
        dw, dh, s2, s3 = struct.unpack_from("<hhhh", d, p); p += 8
        rw = s2 if s2 >= 0 else dw; rh = s3 if s3 >= 0 else dh
        tile = np.zeros((dh, dw), np.uint8)
        y1, x1 = min(rh, H - ly), min(rw, W - lx)
        tile[:y1, :x1] = idx[ly:ly + y1, lx:lx + x1]
        d[p:p + dw * dh] = tile.tobytes()
        if sum_off is not None:
            struct.pack_into("<I", d, sum_off, zlib.crc32(tile.tobytes() + pal.tobytes()) & 0xFFFFFFFF)
        p += dw * dh
    assert p == len(d), (p, len(d))
    return bytes(d)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("zip"); ap.add_argument("name"); ap.add_argument("png"); ap.add_argument("out")
    ap.add_argument("--disable-checksum", action="store_true")
    a = ap.parse_args()
    assert os.path.abspath(a.zip) != os.path.abspath(a.out)
    pics = [x for x in P.find_pictures(a.zip) if x["name"] == a.name]
    if len(pics) != 1: sys.exit("expected exactly one picture named %s, found %d" % (a.name, len(pics)))
    pic = pics[0]
    if pic["fmt"] != 2: sys.exit("picture format %s not supported (only 256-colour)" % pic["fmt"])
    img = Image.open(a.png).convert("RGBA")
    if img.size != (pic["w"], pic["h"]): sys.exit("image is %s, picture is %dx%d" % (img.size, pic["w"], pic["h"]))
    new = encode_like(pic["data"], img, pic["opacity"])
    zin = zipfile.ZipFile(a.zip)
    spk = zin.read("Pack.SPK")
    if spk.count(pic["data"]) != 1: sys.exit("picture data not unique in Pack.SPK; refusing to patch")
    at = spk.index(pic["data"])
    spk = spk[:at] + new + spk[at + len(new):]
    if a.disable_checksum:
        sys.exit("--disable-checksum not implemented yet")
    with zipfile.ZipFile(a.out, "w") as zout:
        for info in zin.infolist():
            data = spk if info.filename == "Pack.SPK" else zin.read(info.filename)
            zi = zipfile.ZipInfo(info.filename, info.date_time); zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zout.writestr(zi, data)
    # verify by decoding back
    back = [x for x in P.find_pictures(a.out) if x["name"] == a.name][0]
    dec = P.unsplit(back["data"], back["fmt"], back["w"], back["h"], back["opacity"])
    err = np.abs(dec.astype(int) - np.asarray(img).astype(int)).mean()
    print("patched %s in %s -> %s (mean abs error after re-decode %.2f)" % (a.name, a.zip, a.out, err))

if __name__ == "__main__":
    main()
