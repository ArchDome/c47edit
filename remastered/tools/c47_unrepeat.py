"""Expand a fresh GOG level's texture index (PackRepeat.PAL / .DXT) into full Pack.PAL / Pack.DXT, like c47edit does
when it saves a level. Needed to graft meshes + textures onto fresh levels (splitting the hand-made work).

python c47_unrepeat.py IN.zip OUT.zip [--game GAME_DIR]     (GAME_DIR holds the global Repeat.PAL / Repeat.DXT;
                                                             default: the fresh GOG install)
PackRepeat.<KIND> layout (all little-endian):
  u32 full_size, u32 header_len                     then, verbatim, the header of the full pack chunk:
  u32 tag ("LAP"/"TXD"), u32 info (full_size | 0x80000000), u32 odat, u32 nsub
  nsub x (u32 sub_tag, u32 sub_info)                one per texture, in texture-id order (sub_info = data len + 8)
  nsub x (u32 repeat_off, u32 other_off, u32 len, u32 texid)   sorted by repeat_off
A texture's data = texid (u32) + Repeat.<KIND>[repeat_off + 4 : repeat_off + len].
Sounds (PackRepeat.WAV) and animations (PackRepeat.ANM) use other layouts and are left as they are.
"""
import os, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import c47spk as S
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")

def expand(index, repeat):
    """index = PackRepeat.<KIND> bytes, repeat = Repeat.<KIND> bytes -> full Pack.<KIND> bytes."""
    tag, info, odat, nsub = struct.unpack_from("<4I", index, 8)
    heads = [struct.unpack_from("<II", index, 24 + i * 8) for i in range(nsub)]
    base = 24 + nsub * 8
    recs = sorted((struct.unpack_from("<4I", index, base + i * 16) for i in range(nsub)), key=lambda r: r[3])
    root = S.Chunk(); root.tag = tag; root.has_sub = True; root.has_multi = False
    root.maindata = b""; root.multidata = []; root.subchunks = []
    for (stag, sinfo), (off, _, ln, texid) in zip(heads, recs):
        if (sinfo & 0x3FFFFFFF) - 8 != ln: raise ValueError("texture %d: header size %d != record length %d" % (texid, sinfo & 0x3FFFFFFF, ln))
        c = S.Chunk(); c.tag = stag; c.has_sub = c.has_multi = False; c.subchunks = []; c.multidata = []
        c.maindata = struct.pack("<I", texid) + repeat[off + 4: off + ln]
        root.subchunks.append(c)
    out = bytes(S.write_chunk(root, bytearray()))
    if len(out) != info & 0x3FFFFFFF: raise ValueError("rebuilt pack is %d bytes, index says %d" % (len(out), info & 0x3FFFFFFF))
    return out

def convert(src, dst, game=FRESH, kinds=("PAL", "DXT")):
    zi = zipfile.ZipFile(src); names = zi.namelist(); new = {}
    for k in kinds:
        n = [x for x in names if x.lower() == "packrepeat.%s" % k.lower()]
        if not n: continue
        new[n[0]] = ("Pack." + k, expand(zi.read(n[0]), open(os.path.join(game, "Repeat." + k), "rb").read()))
    with zipfile.ZipFile(dst, "w") as zo:
        for i in zi.infolist():
            if i.filename in new:
                name, data = new[i.filename]
                z = zipfile.ZipInfo(name, i.date_time); z.compress_type = zipfile.ZIP_DEFLATED; zo.writestr(z, data)
            else:
                z = zipfile.ZipInfo(i.filename, i.date_time); z.compress_type = i.compress_type; zo.writestr(z, zi.read(i))
    return {k: len(v[1]) for k, v in new.items()}

if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    game = sys.argv[sys.argv.index("--game") + 1] if "--game" in sys.argv else FRESH
    print(convert(a[0], a[1], game))
