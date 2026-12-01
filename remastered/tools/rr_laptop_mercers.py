"""Laptop money label: "CREDIT" -> "MERCERS" (the owner's wish, playtest 004).

The label is not text: it is painted into the laptop frame picture LaptopFrame_03 (640x480, 256 colours, ZWINOBJ
in the laptop's StateMain clip, AllLevels/LapTopMain.zip/StateMain/LaptopFrame_03) left of the LCD money counter,
"CREDIT" over "TIME", dark Bank Gothic capitals on the green LCD at x 111..176, y 431..439. Every laptop file
(C*_Laptop.zip, 11 stock + your 3 hand-made ones) carries its own copy. No locale key is involved (the laptop looks
up no "Credit" text: headless shown-text capture, scratch/credit_text.py).

The new word is drawn with the laptop's own font (Bitmaps/Fonts/BNKGOTHL.TTF from AllLevels/LapTopMain.zip,
emboldened to CREDIT's stroke), 9 px tall, squeezed to fit before the counter (x 111..182), in CREDIT's ink colour,
over LCD background taken from the same rows right of the label. Only that box changes: the picture keeps its
palette and every other pixel index (new pixels get the nearest palette colour), so its byte size stays the same.

python rr_laptop_mercers.py LAPTOP.zip OUT.zip [GAME_DIR]     (or apply(lv, game_dir) on a c47spk.Level)
"""
import io, os, struct, sys, zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c47spk as S

WORD = "MERCERS"
BOX = (109, 429, 183, 442)          # x0, y0, x1, y1 (exclusive): the "CREDIT" label and a margin
TEXT = (111, 431, 181, 440)         # where the new word goes (cap height 9 px)
BG_SHIFT = 78                       # background for the box: the same rows this far right (plain LCD)
NAME = "LaptopFrame_03"


def _layout(d):
    """Parse a 256-colour picture's DBL data: (palette offset, n colours, [(quad x, y, data offset, w, h, rw, rh)])."""
    p = 0
    has_extra = struct.unpack_from("<I", d, 0)[0] == 0x40000001
    if has_extra: p = 4
    nq = struct.unpack_from("<i", d, p)[0] & 0xFFFFFF; nv = struct.unpack_from("<i", d, p + 4)[0]; p += 8
    quads = [struct.unpack_from("<4i", d, p + 16 * i) for i in range(nq)]; p += 16 * nq
    verts = [struct.unpack_from("<2i", d, p + 8 * i) for i in range(nv)]; p += 8 * nv
    npal = struct.unpack_from("<i", d, p)[0]; pal_off = p + 4; p = pal_off + 4 * npal
    tiles = []
    for qd in quads:
        lx = min(verts[k][0] for k in qd); ly = min(verts[k][1] for k in qd)
        if has_extra: p += 4                                    # tile checksum (crc32)
        dw, dh, s2, s3 = struct.unpack_from("<hhhh", d, p); p += 8
        tiles.append((lx, ly, p, dw, dh, s2 if s2 >= 0 else dw, s3 if s3 >= 0 else dh, has_extra))
        p += dw * dh
    assert p == len(d), (p, len(d))
    return pal_off, npal, tiles


def decode(d, w, h):
    """(palette RGB n x 3, index image h x w)."""
    pal_off, npal, tiles = _layout(d)
    pal = np.frombuffer(bytes(d[pal_off:pal_off + 4 * npal]), np.uint8).reshape(-1, 4)[:, [2, 1, 0]].astype(int)
    idx = np.zeros((h, w), np.uint8)
    for lx, ly, off, dw, dh, rw, rh, _ in tiles:
        t = np.frombuffer(bytes(d[off:off + dw * dh]), np.uint8).reshape(dh, dw)
        y1, x1 = min(rh, h - ly), min(rw, w - lx)
        idx[ly:ly + y1, lx:lx + x1] = t[:y1, :x1]
    return pal, idx


def encode(d, idx):
    """Write the index image back into the tiles of `d` (palette untouched; checksums redone)."""
    import zlib
    d = bytearray(d)
    pal_off, npal, tiles = _layout(d)
    pal_raw = bytes(d[pal_off:pal_off + 4 * npal])
    H, W = idx.shape
    for lx, ly, off, dw, dh, rw, rh, extra in tiles:
        t = np.frombuffer(bytes(d[off:off + dw * dh]), np.uint8).reshape(dh, dw).copy()
        y1, x1 = min(rh, H - ly), min(rw, W - lx)
        if np.array_equal(t[:y1, :x1], idx[ly:ly + y1, lx:lx + x1]): continue   # untouched tile: bytes kept
        t[:y1, :x1] = idx[ly:ly + y1, lx:lx + x1]
        d[off:off + dw * dh] = t.tobytes()
        # the tile word before the size is not a crc32 we could reproduce; c47_icon_patch writes crc32 there for
        # changed tiles (shipped HUD icons render fine), so changed tiles get one too - a new value either way
        if extra:                                             # same checksum rule as c47_icon_patch.encode_like
            pal = np.frombuffer(pal_raw, np.uint8).reshape(-1, 4)[:, [2, 1, 0, 3]]
            struct.pack_into("<I", d, off - 12, zlib.crc32(t.tobytes() + pal.tobytes()) & 0xFFFFFFFF)
    return bytes(d)


def font(game_dir, px):
    z = zipfile.ZipFile(os.path.join(game_dir, "AllLevels", "LapTopMain.zip"))
    return ImageFont.truetype(io.BytesIO(z.read("Bitmaps/Fonts/BNKGOTHL.TTF")), px)


def word_alpha(game_dir, w, h, k=8):
    """Coverage (h x w, 0..1) of WORD, cap height h, squeezed to width w (rendered k times larger, emboldened)."""
    f = font(game_dir, int(h * k / 0.70))
    stroke = max(1, int(0.028 * h * k))
    big = Image.new("L", (len(WORD) * h * k * 2, h * k * 3), 0)
    ImageDraw.Draw(big).text((stroke * 2, h * k // 2), WORD, font=f, fill=255, stroke_width=stroke, stroke_fill=255)
    bb = big.getbbox()
    return np.asarray(big.crop(bb).resize((w, h), Image.LANCZOS), np.float64) / 255.0


def relabel(pal, idx, game_dir):
    """New index image with WORD instead of CREDIT."""
    rgb = pal[idx].astype(np.float64)
    x0, y0, x1, y1 = BOX
    out = rgb.copy()
    # background: per column a smooth blend from the row above the box to the row below (the LCD's gradient), plus
    # the fine dither of the plain LCD further right (its own pixels minus their local mean)
    top = rgb[y0 - 1, x0:x1]; bot = rgb[y1, x0:x1]
    f = np.linspace(0.0, 1.0, y1 - y0)[:, None, None]
    smooth = top[None] * (1 - f) + bot[None] * f
    src = rgb[y0:y1, x0 + BG_SHIFT:x1 + BG_SHIFT]
    k = np.ones(5) / 5.0
    local = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 2, mode="edge"), k, mode="valid"), 1, src)
    out[y0:y1, x0:x1] = smooth + (src - local)
    # ink: CREDIT's darkest pixels
    lab = rgb[431:440, 111:177].reshape(-1, 3)
    ink = lab[np.argsort(lab.sum(1))[:40]].mean(axis=0)
    tx0, ty0, tx1, ty1 = TEXT
    a = word_alpha(game_dir, tx1 - tx0, ty1 - ty0)[..., None]
    out[ty0:ty1, tx0:tx1] = out[ty0:ty1, tx0:tx1] * (1 - a) + ink * a
    # nearest palette colour for the changed box only
    box = out[y0:y1, x0:x1].reshape(-1, 1, 3)
    near = np.argmin(((box - pal[None, :, :]) ** 2).sum(2), axis=1).astype(np.uint8)
    new = idx.copy(); new[y0:y1, x0:x1] = near.reshape(y1 - y0, x1 - x0)
    return new


def apply(lv, game_dir):
    """Relabel every LaptopFrame_03 in a c47spk.Level. Returns how many were changed."""
    n = 0
    for o in lv.objects:
        if o.name != NAME or o.classname != "ZWINOBJ" or o.get("PictureFormat") != 2: continue
        w, h = o.get("PicSize[0]"), o.get("PicSize[1]")
        if (w, h) != (640, 480): continue
        d = o.get("Squares")
        pal, idx = decode(d, w, h)
        o.set("Squares", encode(d, relabel(pal, idx, game_dir))); lv.dirty.add(o); n += 1
    return n


def apply_zip(src, dst, game_dir):
    lv = S.Level(src)
    n = apply(lv, game_dir)
    if n:
        t = dst + ".tmp.zip"; lv.save(t); os.replace(t, dst)
    return n


if __name__ == "__main__":
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    gd = sys.argv[3] if len(sys.argv) > 3 else os.path.join(here, "Hitman Codename 47 GOG FRESH")
    print(apply_zip(sys.argv[1], sys.argv[2], gd))
