"""Scratch: decode skeletal animation keyframes from a Glacier ANM chunk file (C47 Pack.ANM, Contracts *_MAIN.ANM).

Usage: python anm_decode.py <level.zip> <member> <AnimName> [--set N] [--frames a,b,c] [--list]

Layout and codec read from HitmanDlc (ZStdLib Zanimfile.cpp), Ghidra decompile:
  FUN_0fe88200 = sample one bone at time t (rotation + position), FUN_0fe88730 = unpack one rotation key,
  FUN_0fe7c720 = "Quat Len %f Sucks" unit check, FUN_0fe87e40 = "Status Animfile NrAnims" /
  "Anim %s NrLinks %d NrFrames %d" (record offsets 0x60/0x64/0x68).
  Constants from the DLL's .rdata (tools/scratch/pe_const.py): 16383, 1/16128, 32767, 1/32512.

C47 layout (root chunk 'ANM'):
  tag 10 = one animation set per skeleton (maindata = .anm path); kids tag 9 = 132-byte animation record:
     0x00 name (NUL-terminated; rest of the 0x50-byte field is uninitialised garbage)
     0x50 float[3] (unknown; not the root motion)   0x5c dword (unknown small int, 2..10)
     0x60 first frame, 0x64 last frame (source-file frame range; NrFrames = last-first+1)
     0x68 NrLinks (bones in clip)   0x6c fps (25)
     0x70 float[3] = total root motion (Ground bone position at the last frame)
     0x7c flags (0xc001000d idle, 0xc0010003 walk, 0xc0018003 run, 0xc0010000 turn ...)
     0x80 byte offset in tag 5 of this clip's bone table
  tag 5  = bone table: dword n, then n dword offsets (in tag 5) of 32-byte bone headers (8 dwords):
     +00 bone name offset in tag 4   +04 rotation keys offset (tag 7 stream, 6 bytes/key)
     +08 rot frame->key bit array (tag 6)   +0c rot key->frame bit array (tag 6)
     +10 position keys offset (tag 8 stream, 8 bytes/key)
     +14 pos frame->key bit array (tag 6)   +18 pos key->frame bit array (tag 6)   +1c last local frame
  tags 6 / 7 / 8 = multidata (7 entries each, roughly per set) but header offsets index the CONCATENATION of
     all entries (clips of set 1 reference arrays in entry 0): 6 = bit arrays, 7 = rotation keys, 8 = position keys.  Bit array: byte w = bit width, then entries packed MSB-first; entry i at bit i*w.
  Sampling local frame f: k = 0 if f == 0 else frmkey[f-1]; key frame t0 = 0 if k == 0 else keyfrm[k-1];
     if t0 != last frame: t1 = keyfrm[k], blend key k -> k+1 by (f-t0)/(t1-t0) (slerp rot, lerp pos).
  Rotation key (3 x u16): x = ((u0 & 0x7fff) - 16383) / 16128, y = (u1 - 32767) / 32512,
     w = (u2 - 32767) / 32512, z = +-sqrt(1 - x2 - y2 - w2) (sign = u0 bit 15). Engine quat order (x,y,z,w).
  Position key (2 x u32 a, b): three floats with 20-bit mantissas:
     x = a & 0xfffff000, y = b & 0xfffff000, z = ((a & 0xfff) | b << 12) << 8 (as float bit patterns).
  Bone positions are local offsets from the parent (bone lengths); Ground carries the root motion.

Contracts layout (inferred from data, same codec): tag 10 set's single kid = dword offsets (in tag 5) of 40-byte
  records: u16 index, u16 ?, u16 first frame, u16 last frame, u16 ?, u8 fps, u8 ?, u16 ?, u16 ?, dword flags,
  dword bone table offset, float[3] root motion, dword name offset in tag 4.
  Bone header is variable length: dword name offset in tag 4 (names have a 1-byte bone-id prefix), dword ?
  (low u16 = small index), dword (low u16 = last local frame, high u16 = track flags: bit 3 = no position track,
  bit 4 = no rotation track), then rot (key, A, B) unless bit 4, then pos (key, A, B) unless bit 3.
"""
import argparse, math, os, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = HERE      # lives in tools/ (moved from scratch/ 2026-11-30)
sys.path.insert(0, TOOLS)
import c47spk as S


def bits(buf, off, i):
    """Entry i of the bit array at buf[off] (engine: 24-bit big-endian window read)."""
    w = buf[off]
    if w == 0:
        return 0
    b = i * w
    p = off + 1 + (b >> 3)
    win = int.from_bytes(buf[p:p + 3].ljust(3, b"\0"), "big")  # last array of a stream can end mid-window
    return (win >> (24 - (b & 7) - w)) & ((1 << w) - 1)


RADICAND_MIN = [1.0]  # smallest 1 - x2 - y2 - w2 seen (a wrong codec goes clearly negative)


def rot_key(buf, off):
    u0, u1, u2 = struct.unpack_from("<3H", buf, off)
    x = ((u0 & 0x7fff) - 16383) / 16128.0
    y = (u1 - 32767) / 32512.0
    w = (u2 - 32767) / 32512.0
    r = 1.0 - (x * x + y * y + w * w)
    RADICAND_MIN[0] = min(RADICAND_MIN[0], r)
    z = math.sqrt(r) if r > 1e-5 else 0.0
    if u0 & 0x8000:
        z = -z
    return (x, y, z, w)


def _norm(q):
    n = math.sqrt(sum(c * c for c in q))
    RADICAND_MIN.append(n)  # raw length of Contracts keys, checked in main()
    return tuple(c / n for c in q)


def rot_key16(buf, off):
    """Contracts track type 1: full quaternion, 4 x s16 / 32512 (x, y, z, w)."""
    return _norm(tuple(v / 32512.0 for v in struct.unpack_from("<4h", buf, off)))


def rot_key8(buf, off):
    """Contracts track type 2: full quaternion, 4 x s8 (x, y, z, w), renormalised."""
    return _norm(tuple(v / 127.0 for v in struct.unpack_from("<4b", buf, off)))


def f32(u):
    return struct.unpack("<f", struct.pack("<I", u & 0xffffffff))[0]


def pos_key(buf, off):
    a, b = struct.unpack_from("<2I", buf, off)
    return (f32(a & 0xfffff000), f32(b & 0xfffff000), f32(((a & 0xfff) | (b << 12)) << 8))


def slerp(q0, q1, t):
    d = sum(a * b for a, b in zip(q0, q1))
    if d < 0:
        q1, d = tuple(-c for c in q1), -d
    if d > 0.9999:
        q = tuple(a + (b - a) * t for a, b in zip(q0, q1))
    else:
        th = math.acos(d); s = math.sin(th)
        q = tuple(a * math.sin((1 - t) * th) / s + b * math.sin(t * th) / s for a, b in zip(q0, q1))
    n = math.sqrt(sum(c * c for c in q))
    return tuple(c / n for c in q)


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


class Anm:
    def __init__(self, data):
        self.root = S.read_chunk(data)
        T = {}
        for s in self.root.subchunks:
            T.setdefault(s.tag, []).append(s)
        self.T = T
        self.sets = T.get(10, [])
        self.blob = T[5][0].maindata
        self.names4 = T[4][0].maindata
        # C47: kids are tag-9 records; Contracts: one kid holding dword offsets of records in tag 5
        self.contracts = bool(self.sets) and self.sets[0].subchunks[0].tag != 9

    def name_at(self, off):
        s = self.names4[off:self.names4.index(b"\0", off)]
        if self.contracts and s and s[0] < 0x40:  # Contracts bone names carry a 1-byte bone id prefix
            s = s[1:]
        return s.decode("latin-1")

    def set_name(self, si):
        return self.sets[si].maindata.split(b"\0")[0].decode("latin-1")

    def records(self, si):
        if not self.contracts:
            for k in self.sets[si].subchunks:
                m = k.maindata
                yield m[:m.index(b"\0")].decode("latin-1"), m
        else:
            k = self.sets[si].subchunks[0].maindata
            for o in struct.unpack("<%dI" % (len(k) // 4), k):
                m = self.blob[o:o + 40]
                yield self.name_at(struct.unpack_from("<I", m, 36)[0]), m

    def find(self, name, si=None):
        for i in range(len(self.sets)) if si is None else [si]:
            for nm, m in self.records(i):
                if nm.lower() == name.lower():
                    return i, m
        raise SystemExit("animation %r not found" % name)

    def parse_record(self, m):
        f = {}
        if not self.contracts:
            f["vec_0x50"] = struct.unpack_from("<3f", m, 0x50)
            f["unk_0x5c"], f["first_frame"], f["last_frame"], f["nr_links"], f["fps"] = struct.unpack_from("<5I", m, 0x5c)
            f["root_motion"] = struct.unpack_from("<3f", m, 0x70)
            f["flags"], f["bone_table"] = struct.unpack_from("<2I", m, 0x7c)
        else:
            (f["index"], f["u02"], f["first_frame"], f["last_frame"], f["u08"], f["fps"], f["u0b"], f["u0c"], f["u0e"],
             f["flags"], f["bone_table"]) = struct.unpack_from("<5H2B2H2I", m, 0)
            f["root_motion"] = struct.unpack_from("<3f", m, 0x18)
            f["name_off"] = struct.unpack_from("<I", m, 0x24)[0]
        return f

    def bone_headers(self, rec):
        """Normalised per-bone track refs: (name_off, rot (key,A,B) or None, pos (key,A,B) or None, last)."""
        b5 = self.blob
        n = struct.unpack_from("<I", b5, rec["bone_table"])[0]
        offs = struct.unpack_from("<%dI" % n, b5, rec["bone_table"] + 4)
        out = []
        for o in offs:
            if not self.contracts:
                h = struct.unpack_from("<8I", b5, o)
                out.append((h[0], h[1:4], h[4:7], h[7], None))
            else:
                name, unk, fl = struct.unpack_from("<3I", b5, o)
                tf = fl >> 16; p = o + 12; rot = pos = None
                if not tf & 0x10:
                    rot = struct.unpack_from("<3I", b5, p); p += 12
                if not tf & 0x08:
                    pos = struct.unpack_from("<3I", b5, p); p += 12
                out.append((name, rot, pos, fl & 0xffff, (unk, tf, p - o)))
        return out


def decode(anm, si, m):
    rec = anm.parse_record(m)
    # offsets point into the CONCATENATION of the 7 multidata entries (set 1's clips reference bytes in entry 0)
    s6, s7, s8 = (b"".join(anm.T[t][0].multidata) for t in (6, 7, 8))
    bones = anm.bone_headers(rec)
    nfr = rec["last_frame"] - rec["first_frame"] + 1

    def track(ref, last, keyfn, blend, ident):
        if ref is None:
            return [ident] * nfr, 0
        keyoff, a, bk = ref
        vals = []
        for f in range(nfr):
            k = 0 if f == 0 else bits(s6, a, f - 1)
            t0 = 0 if k == 0 else bits(s6, bk, k - 1)
            v0 = keyfn(keyoff, k)
            if t0 == last or t0 == f:
                vals.append(v0); continue
            t1 = bits(s6, bk, k)
            vals.append(blend(v0, keyfn(keyoff, k + 1), (f - t0) / float(t1 - t0)))
        nk = (bits(s6, a, nfr - 2) if nfr > 1 else 0) + 1
        return vals, nk

    rots, poss, nkeys = [], [], []
    for name, rref, pref, last, extra in bones:
        if not anm.contracts:
            rk = lambda o, k: rot_key(s7, o + 6 * k)
            pk = lambda o, k: pos_key(s8, o + 8 * k)
        else:
            rk = {1: lambda o, k: rot_key16(s7, o + 8 * k), 2: lambda o, k: rot_key8(s7, o + 4 * k)}.get(extra[1] & 3)
            if rref is not None and rk is None:
                raise SystemExit("unknown Contracts rotation key type %d" % extra[1])
            pk = lambda o, k: struct.unpack_from("<3f", s8, o + 12 * k)
        r, nr = track(rref, last, rk, slerp, (0.0, 0.0, 0.0, 1.0))
        p, np_ = track(pref, last, pk, lerp, (0.0, 0.0, 0.0))
        rots.append(r); poss.append(p); nkeys.append((nr, np_))
    return rec, bones, rots, poss, nkeys


def qdist(a, b):
    d = abs(sum(x * y for x, y in zip(a, b)))
    return 2 * math.degrees(math.acos(min(1.0, d)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("zip"); ap.add_argument("member"); ap.add_argument("anim")
    ap.add_argument("--set", type=int); ap.add_argument("--frames", default="")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    anm = Anm(zipfile.ZipFile(a.zip).read(a.member))
    if a.list:
        for i in range(len(anm.sets)):
            print(i, anm.set_name(i), [nm for nm, _ in anm.records(i)])
        return
    si, m = anm.find(a.anim, a.set)
    rec, bones, rots, poss, nkeys = decode(anm, si, m)
    print("%s format, set %d %s, anim %s" % ("Contracts" if anm.contracts else "C47", si, anm.set_name(si), a.anim))
    for k, v in rec.items():
        print("  %-12s %s" % (k, ("0x%x" % v) if k in ("flags", "bone_table") else v))
    nfr = len(rots[0])
    print("\n bone              rotkeys poskeys  |q| min..max    max step deg  first-last deg  pos[0]")
    ok = True
    for (name, rref, pref, last, extra), r, p, nk in zip(bones, rots, poss, nkeys):
        ln = [math.sqrt(sum(c * c for c in q)) for q in r]
        step = max([qdist(r[i], r[i + 1]) for i in range(nfr - 1)] or [0])
        loop = qdist(r[0], r[-1])
        ok &= max(abs(x - 1) for x in ln) < 1e-3 and last == nfr - 1
        print(" %-17s %5d %7d   %.4f..%.4f  %8.2f   %8.2f     (%.2f, %.2f, %.2f)%s" % (
            anm.name_at(name), nk[0], nk[1], min(ln), max(ln), step, loop, *p[0],
            "  hdr %s" % (extra,) if extra else ""))
    names4 = len([x for x in anm.names4.split(b"\0") if x])
    print("\nunit quaternions + per-bone last frame == NrFrames-1:", ok, "  smallest radicand 1-x2-y2-w2: %.5f"
          % RADICAND_MIN[0])
    if len(RADICAND_MIN) > 1:
        print("raw Contracts key lengths before renormalising: %.4f .. %.4f" % (min(RADICAND_MIN[1:]), max(RADICAND_MIN[1:])))
    print("bones in clip:", len(bones), " names in tag 4:", names4, " frames:", nfr,
          " root motion (Ground pos at last frame): (%.2f, %.2f, %.2f)" % poss[0][-1])
    for f in [int(x) for x in a.frames.split(",") if x]:
        print("frame %d" % f)
        for (name, *_), r, p in zip(bones, rots, poss):
            print("   %-17s q=(%+.4f %+.4f %+.4f %+.4f) p=(%.3f %.3f %.3f)" % (anm.name_at(name), *r[f], *p[f]))


if __name__ == "__main__":
    main()
