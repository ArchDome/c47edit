r"""Extract EVERY texture of the game (all level packs, laptop / menu / intro packs) as PNG, plus a manifest.

python tools/c47_tex_extract.py [--out DIR] [--game DIR] [--only LEVEL_ZIP_SUBSTRING]
    --out   default J:\GameDev\C47\source-art\textures\original_all   (git-ignored: game data, rule 2 of AGENTS.md)
    --game  default the clean GOG install (read-only)

Texture storage (read from the data, see c47_head_textures.decode_paln for PALN):
  Pack.PAL  chunk 'PALN' (palette: header, 8-bit index mips, palette) and 'RGBA' (tag stored "ABGR": header, {size, w*h*4} mips)
  Pack.DXT  chunk 'DXT1' / 'DXT3' (header, {size, BC1 / BC2 blocks} mips) and a few 'PALN'
  header = {id u32, h u16, w u16, mip count u32, flags u32, random u32, name\0}; fresh packs hold only an index into the
  global Repeat.PAL / Repeat.DXT (expanded with c47_unrepeat.expand).
The engine matches texrep.rs replacements by the name without folder / extension, lower-cased by the file system, so one PNG per
name is written: <out>/<name>.png (best source: RGBA > PALN > DXT3 > DXT1). A name whose pixels differ between levels keeps its
first version in <out>/ and the others in <out>/_variants/<level>/<name>.png (the hook can only use one of them).
manifest.json: {name: {w, h, mode (source kind), alpha, levels, tile_score, variants, sources}}; tile_score = how much
smaller the wrap-around seam difference is than the inner neighbour difference (>= ~0.8 looks tileable).
"""
import glob, hashlib, io, json, os, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c47spk as S, c47_unrepeat as U
import numpy as np
from PIL import Image

GAME = "J:/GameDev/C47/Hitman Codename 47 GOG FRESH"
BADCH = '<>:"/' + chr(92) + '|?*'
RANK = {"RGBA": 0, "PALN": 1, "DXT3": 2, "DXT1": 3}
TAGS = {b"NLAP": "PALN", b"ABGR": "RGBA", b"1TXD": "DXT1", b"3TXD": "DXT3"}

def dds(w, h, fourcc, blocks):
    hdr = b"DDS " + struct.pack("<7I44x", 124, 0x81007, h, w, len(blocks), 0, 0)
    hdr += struct.pack("<2I4s5I", 32, 4, fourcc, 0, 0, 0, 0, 0) + struct.pack("<5I", 0x1000, 0, 0, 0, 0)
    assert len(hdr) == 128
    return hdr + blocks

def decode(kind, d):
    """-> (name, flags, RGBA image of mip 0)."""
    tid, h, w, nmip, flags, rnd = struct.unpack_from("<IHHIII", d, 0)
    e = d.index(b"\0", 20); name = d[20:e].decode("latin-1"); body = d[e + 1:]
    n0 = struct.unpack_from("<I", body, 0)[0]
    if kind == "PALN":
        if n0 != w * h: raise ValueError("%s: PALN level 0 is %d bytes for %dx%d" % (name, n0, w, h))
        idx = np.frombuffer(body, np.uint8, n0, 4); p = 4 + n0
        while True:
            n = struct.unpack_from("<I", body, p)[0]
            if len(body) - p - 4 == 4 * n: break
            p += 4 + n
            if p >= len(body): raise ValueError("%s: palette not found" % name)
        pal = np.frombuffer(body, np.uint8, 4 * n, p + 4).reshape(n, 4)
        if idx.max() >= n: raise ValueError("%s: index beyond palette" % name)
        return name, flags, Image.fromarray(pal[idx].reshape(h, w, 4), "RGBA")
    if kind == "RGBA":
        if n0 != w * h * 4: raise ValueError("%s: RGBA level 0 is %d bytes for %dx%d" % (name, n0, w, h))
        return name, flags, Image.fromarray(np.frombuffer(body, np.uint8, n0, 4).reshape(h, w, 4).copy(), "RGBA")
    bs = 8 if kind == "DXT1" else 16
    need = max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * bs
    if n0 != need: raise ValueError("%s: %s level 0 is %d bytes, expected %d for %dx%d" % (name, kind, n0, need, w, h))
    im = Image.open(io.BytesIO(dds(w, h, kind.encode(), body[4:4 + n0])))
    return name, flags, im.convert("RGBA")

def tile_score(a):
    """a: HxWx3 float. wrap seam diff / mean inner neighbour diff, inverted to 0..1 (1 = seamless)."""
    h, w = a.shape[:2]
    if h < 8 or w < 8: return 0.0
    ix = np.abs(a[:, 1:] - a[:, :-1]).mean(); iy = np.abs(a[1:] - a[:-1]).mean()
    sx = np.abs(a[:, 0] - a[:, -1]).mean(); sy = np.abs(a[0] - a[-1]).mean()
    inner = (ix + iy) / 2 + 1e-3; seam = (sx + sy) / 2
    return float(max(0.0, min(1.0, 1.0 - (seam - inner) / (inner + 20.0))))

def packs(game):
    rep = {k: open(os.path.join(game, "Repeat." + k), "rb").read() for k in ("PAL", "DXT")}
    for zp in sorted(glob.glob(game + "/**/*.zip", recursive=True)):
        z = zipfile.ZipFile(zp); names = {n.lower(): n for n in z.namelist()}
        for k in ("PAL", "DXT"):
            try:
                if "pack." + k.lower() in names: root = S.read_chunk(z.read(names["pack." + k.lower()]))
                elif "packrepeat." + k.lower() in names: root = S.read_chunk(U.expand(z.read(names["packrepeat." + k.lower()]), rep[k]))
                else: continue
            except Exception: continue            # empty index (Pre packs)
            yield os.path.splitext(os.path.basename(zp))[0], k, root

def main():
    a = sys.argv[1:]
    def opt(n, d):
        return a[a.index(n) + 1] if n in a else d
    out = opt("--out", r"J:\GameDev\C47\source-art\textures\original_all"); game = opt("--game", GAME); only = opt("--only", "")
    os.makedirs(out, exist_ok=True)
    best = {}                                       # lname -> dict(rank, name, img, hash, levels, variants)
    errors = []; seen_level = {}
    for level, k, root in packs(game):
        if only and only not in level: continue
        for c in root.subchunks:
            kind = TAGS.get(struct.pack("<I", c.tag))
            if not kind: continue
            try: name, flags, img = decode(kind, c.maindata)
            except Exception as e: errors.append("%s %s: %s" % (level, kind, e)); continue
            if not name.strip() or any(ch in name for ch in BADCH): errors.append("%s %s: unusable name %r" % (level, kind, name)); continue
            key = name.lower(); hsh = hashlib.md5(img.tobytes() + repr(img.size).encode()).hexdigest()
            e = best.get(key)
            if e is None:
                e = best[key] = dict(rank=RANK[kind], name=name, img=img, hash=hsh, kinds={kind}, levels=set(), variants={}, flags=flags)
            e["levels"].add(level); e["kinds"].add(kind)
            if hsh != e["hash"]:
                # same name, different pixels. DXT/palette copies of one texture differ slightly (lossy); only keep a variant when the size differs
                if img.size != e["img"].size or RANK[kind] == e["rank"]:
                    e["variants"].setdefault(hsh, (level, img))
                if RANK[kind] < e["rank"] and img.size == e["img"].size:
                    e.update(rank=RANK[kind], img=img, hash=hsh, flags=flags)
    manifest = {}
    for key, e in sorted(best.items()):
        img = e["img"]; arr = np.asarray(img)
        alpha = bool((arr[..., 3] < 255).any())
        mode = [m for m, r in RANK.items() if r == e["rank"]][0]
        img.save(os.path.join(out, e["name"] + ".png"))
        vl = []
        for hsh, (lv, vi) in e["variants"].items():
            os.makedirs(os.path.join(out, "_variants", lv), exist_ok=True)
            vi.save(os.path.join(out, "_variants", lv, e["name"] + ".png")); vl.append("%s:%dx%d" % (lv, *vi.size))
        manifest[e["name"]] = dict(w=img.size[0], h=img.size[1], mode=mode, alpha=alpha, kinds=sorted(e["kinds"]), flags=e["flags"],
                                   levels=sorted(e["levels"]), tile_score=round(tile_score(arr[..., :3].astype(np.float32)), 3),
                                   n_colors=int(len(np.unique(arr.reshape(-1, 4), axis=0))) if arr.size <= 256 * 256 * 4 else -1,
                                   variants=vl)
    json.dump(manifest, open(os.path.join(out, "manifest.json"), "w"), indent=1)
    print("%d unique texture names -> %s; %d decode errors; %d with variants" % (len(manifest), out, len(errors), sum(1 for m in manifest.values() if m["variants"])))
    for e in errors[:15]: print("  error", e)

if __name__ == "__main__":
    main()
