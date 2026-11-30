"""Expand a level's PackRepeat.ANM (index into the game folder's global Repeat.ANM) into a full Pack.ANM.

python tools/anm_expand.py LEVEL.zip OUT_Pack.ANM [--game DIR]     (DIR holds Repeat.ANM; default: TEST install)

Port of c47edit's Chunk::reconstructPackFromRepeat (editors/c47edit-master/c47edit-master/chunk.cpp, AdrienTD,
GPL-3.0). PackRepeat layout (little-endian):
  u32 ?, u32 recons_off                      then, from byte 8, the HEADERS of the full chunk tree (tag, info,
                                             [odat], [nsub], [nmulti, lens...], recursively, no data)
  from 8 + recons_off: records (u32 repeat_off, u32 data_pos, u32 size, u32 first_dword) up to the end:
  the data block (maindata, or one multidata entry) that sits at data_pos in the full file = size bytes of
  Repeat.ANM at repeat_off, with its first dword replaced by first_dword.
"""
import argparse, os, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import c47spk as S

TEST_GAME = os.path.join(C47, "build", "Hitman Codename 47 TEST")


def expand_chunk(packrep, repeat):
    """-> c47spk.Chunk tree of the full pack."""
    reconsoff = struct.unpack_from("<I", packrep, 4)[0]
    p = [8]                 # read pointer into the header area
    currp = [0]             # position the chunk would have in the full file
    slots = {}              # full-file data position -> (chunk, multidata index or -1)

    def u32():
        v = struct.unpack_from("<I", packrep, p[0])[0]; p[0] += 4; return v

    def rec():
        c = S.Chunk()
        beg = currp[0]
        c.tag = u32(); info = u32()
        csize = info & 0x3FFFFFFF
        c.has_sub = bool(info & 0x80000000); c.has_multi = bool(info & 0x40000000)
        datoff = u32() if (c.has_sub or c.has_multi) else 8
        nsub = u32() if c.has_sub else 0
        c.multidata = []; c.maindata = b""; c.subchunks = []
        lens = []
        if c.has_multi:
            n = u32(); lens = [u32() for _ in range(n)]
            c.multidata = [b"\0" * l for l in lens]
            for i, l in enumerate(lens):
                slots[beg + datoff] = (c, i); datoff += l
        else:
            slots[beg + datoff] = (c, -1)
        if c.has_sub:
            currp[0] += 16 + (4 + len(lens) * 4 if c.has_multi else 0)
            for _ in range(nsub):
                c.subchunks.append(rec())
        currp[0] = beg + csize
        return c

    root = rec()
    q = 8 + reconsoff
    while q + 16 <= len(packrep):
        roff, dpos, size, first = struct.unpack_from("<4I", packrep, q); q += 16
        c, i = slots[dpos]
        if i >= 0 and len(c.multidata[i]) != size:
            raise ValueError("multidata size mismatch at %d" % dpos)
        data = struct.pack("<I", first) + repeat[roff + 4:roff + size]
        if len(data) != size:
            raise ValueError("Repeat.ANM too short for record at %d" % roff)
        if i < 0:
            c.maindata = data
        else:
            c.multidata[i] = data
    return root


def expand_anm(packrepeat_bytes, repeat_bytes):
    """PackRepeat.ANM + Repeat.ANM -> full Pack.ANM bytes."""
    return bytes(S.write_chunk(expand_chunk(packrepeat_bytes, repeat_bytes), bytearray()))


def member(z, name):
    n = [x for x in z.namelist() if x.lower() == name.lower()]
    return n[0] if n else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("level_zip"); ap.add_argument("out")
    ap.add_argument("--game", default=TEST_GAME)
    a = ap.parse_args()
    if os.path.abspath(a.out).upper().startswith("C:"):
        raise SystemExit("never write to C:")
    z = zipfile.ZipFile(a.level_zip)
    m = member(z, "PackRepeat.ANM")
    if not m:
        raise SystemExit("no PackRepeat.ANM in %s" % a.level_zip)
    out = expand_anm(z.read(m), open(os.path.join(a.game, "Repeat.ANM"), "rb").read())
    open(a.out, "wb").write(out)
    print("wrote %s (%d bytes)" % (a.out, len(out)))


if __name__ == "__main__":
    main()
