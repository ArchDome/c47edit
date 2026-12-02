"""Skinned character extension block ("HEAD" chunk in the PEXC / CXEP area) of a C47 level pack: read, rewrite losslessly, inspect.

Format (read from HitmanDlc's ZLnkObj init 0x0fdb70e0 and per-frame deform 0x0fdb4520, see tasks/notes/re-model-fidelity.md):
  LCHE  4 x u32  {bones, skin points, skin points (again), render vertices}: the first `render` points are what gets drawn
  HMTX  multidata, one 96-byte blob per bone (12 doubles: the rest matrix)
  HPTS  bones x i16: the END (exclusive point index) of each bone's range; points are stored bone-local, sorted by bone
  HPVD  joint blends (applied after the bone transforms): groups of (u32 index, f32 weight) pairs; the first pair of a group is the
        target point and its own weight, the following pairs are source points; bit 31 of a source index = last of the group, bit 30 =
        last group of the list.   target = w0 * target + sum(w_i * source_i)
  HPRE  bones x 76 bytes: per-bone hierarchy / limits / name (no point indices)
  HPMO  pose blends: records {n, count, bone, n x 26 words}; entry words 0..3 = destination start A, count A, source start B, count B
        ... the Head record has 14 entries: key shape k keeps its 139 head points at 251 + 139 k (entry 0 = the live points)
  VRMP  u32 count + pairs (destination, source) as FLOAT offsets (point index x 3): render slot <- source point, applied last

    python c47skin.py LEVEL.zip                 # list every skinned character in the level and verify the round trip
    python c47skin.py LEVEL.zip --dump NAME     # ranges and tables of one character (name suffix)
    python c47skin.py --all [FOLDER]            # round-trip check of every level pack under the clean install (default)
No game data leaves the machine; nothing is written.
"""
import os, struct, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c47spk as S

HERE = os.path.dirname(os.path.abspath(__file__))
FRESH = os.path.normpath(os.path.join(HERE, "..", "Hitman Codename 47 GOG FRESH"))
TAG_HEAD = S.tag("HEAD")

def tagname(t): return struct.pack(">I", t).decode("latin-1")

class Skin:
    """A parsed HEAD block. `parse(chunk)` / `chunk()` round-trip byte-identically (write_chunk of both are compared by the callers)."""
    def __init__(self):
        self.order = []                         # sub-chunk tags in file order (kept)
        self.flags = {}                         # tag -> (has_sub, has_multi)
        self.lche = []; self.hmtx = []; self.hpts = []; self.hpvd = []; self.hpre = b""; self.hpre_multi = []; self.hpmo = []; self.vrmp = []
        self.top = (True, False)                # (has_sub, has_multi) of the HEAD chunk itself
        self.extra = {}                         # tag -> raw maindata of sub-chunks this tool does not model

    # ---- parse
    @staticmethod
    def parse(c):
        k = Skin(); k.top = (c.has_sub, c.has_multi)
        for sc in c.subchunks:
            n = tagname(sc.tag); k.order.append(n); k.flags[n] = (sc.has_sub, sc.has_multi)
            d = sc.maindata
            if n == "LCHE": k.lche = list(struct.unpack("<%dI" % (len(d) // 4), d))
            elif n == "HMTX": k.hmtx = [bytes(b) for b in sc.multidata]
            elif n == "HPTS": k.hpts = list(struct.unpack("<%dh" % (len(d) // 2), d))
            elif n == "HPRE": k.hpre = bytes(d); k.hpre_multi = [bytes(b) for b in sc.multidata]
            elif n == "HPVD": k.hpvd = Skin._parse_hpvd(d)
            elif n == "HPMO": k.hpmo = Skin._parse_hpmo(d)
            elif n == "VRMP":
                cnt = struct.unpack_from("<I", d)[0]
                if len(d) != 4 + 8 * cnt: raise ValueError("VRMP size")
                k.vrmp = [list(struct.unpack_from("<2I", d, 4 + 8 * i)) for i in range(cnt)]
            else: k.extra[n] = bytes(d)
        return k

    @staticmethod
    def _parse_hpvd(d):
        w = struct.unpack("<%dI" % (len(d) // 4), d); groups = []; i = 0; last = False
        while i < len(w) and not last:
            tgt, tw = w[i], w[i + 1]; i += 2; srcs = []
            while True:
                v, vw = w[i], w[i + 1]; i += 2
                srcs.append([v & 0x3FFFFFFF, vw])
                if v & 0x80000000:
                    last = bool(v & 0x40000000); break
            groups.append([tgt, tw, srcs])
        if i != len(w): raise ValueError("HPVD: %d trailing words" % (len(w) - i))
        return groups

    @staticmethod
    def _parse_hpmo(d):
        w = list(struct.unpack("<%dI" % (len(d) // 4), d)); recs = []; i = 0
        while i < len(w):
            n = w[i]
            if i + 3 + 26 * n > len(w): raise ValueError("HPMO record overruns")
            recs.append({"n": n, "count": w[i + 1], "bone": w[i + 2], "entries": [w[i + 3 + 26 * e: i + 3 + 26 * (e + 1)] for e in range(n)]})
            i += 3 + 26 * n
        return recs

    # ---- write
    def _pack_hpvd(self):
        out = []; ng = len(self.hpvd)
        for gi, (tgt, tw, srcs) in enumerate(self.hpvd):
            out += [tgt, tw]
            for si, (v, vw) in enumerate(srcs):
                f = 0
                if si == len(srcs) - 1: f |= 0x80000000
                if si == len(srcs) - 1 and gi == ng - 1: f |= 0x40000000
                out += [v | f, vw]
        return struct.pack("<%dI" % len(out), *out)

    def _pack_hpmo(self):
        out = []
        for r in self.hpmo:
            out += [r["n"], r["count"], r["bone"]]
            for e in r["entries"]: out += e
        return struct.pack("<%dI" % len(out), *out)

    def chunk(self):
        top = S.Chunk(); top.tag = TAG_HEAD; top.has_sub, top.has_multi = self.top; top.maindata = b""; top.multidata = []; top.subchunks = []
        for n in self.order:
            sc = S.Chunk(); sc.tag = S.tag(n); sc.has_sub, sc.has_multi = self.flags[n]; sc.subchunks = []; sc.multidata = []; sc.maindata = b""
            if n == "LCHE": sc.maindata = struct.pack("<%dI" % len(self.lche), *self.lche)
            elif n == "HMTX": sc.multidata = list(self.hmtx)
            elif n == "HPTS": sc.maindata = struct.pack("<%dh" % len(self.hpts), *self.hpts)
            elif n == "HPRE": sc.maindata = self.hpre; sc.multidata = list(self.hpre_multi)
            elif n == "HPVD": sc.maindata = self._pack_hpvd()
            elif n == "HPMO": sc.maindata = self._pack_hpmo()
            elif n == "VRMP": sc.maindata = struct.pack("<I", len(self.vrmp)) + b"".join(struct.pack("<2I", *p) for p in self.vrmp)
            else: sc.maindata = self.extra[n]
            top.subchunks.append(sc)
        return top

    def to_bytes(self): return bytes(S.write_chunk(self.chunk(), bytearray()))

    # ---- views
    @property
    def bones(self): return self.lche[0]
    @property
    def points(self): return self.lche[1]
    @property
    def render(self): return self.lche[3]
    def ranges(self):
        """[(bone, start, end)] for the bones that own points."""
        out = []; s = 0
        for b, e in enumerate(self.hpts):
            if e > s: out.append((b, s, e))
            s = max(s, e)
        return out

def bone_names(sk):
    """Bone names from HPRE (the last identifier of each 76-byte record: Ground, Bip01, Pelvis ... LHand, LFinger0 ... RToe)."""
    import re
    out = []
    for b in range(sk.bones):
        m = re.findall(rb"[A-Za-z][A-Za-z0-9_]{2,}", sk.hpre[b * 76:(b + 1) * 76]); out.append(m[-1].decode() if m else "")
    return out

def skins(lv):
    """{ext offset: (Chunk, raw bytes, [objects])} for every HEAD block of a level (objects sharing one block are grouped)."""
    cx = lv.root.find("CXEP")
    out = {}
    if cx is None: return out
    buf = cx.maindata
    for o in lv.objects:
        h = lv.header(o.hoff)
        if len(h) < 2 or not h[1]: continue
        off = h[1] - 1
        if off + 8 > len(buf) or struct.unpack_from("<I", buf, off)[0] != TAG_HEAD: continue
        if off not in out:
            ch = S.read_chunk(buf, off)
            if not {S.tag("LCHE"), S.tag("HPTS"), S.tag("HPVD"), S.tag("VRMP")} <= {sc.tag for sc in ch.subchunks}: continue   # other HEAD blocks (doors, vehicles)
            size = struct.unpack_from("<I", buf, off + 4)[0] & 0x3FFFFFFF
            out[off] = (ch, bytes(buf[off:off + size]), [])
        out[off][2].append(o)
    return out

def roundtrip(lv):
    """Verify parse -> rewrite is byte-identical for every HEAD block. Returns (ok, count, [errors])."""
    errs = []; sk = skins(lv)
    for off, (ch, raw, objs) in sk.items():
        try:
            k = Skin.parse(ch); b = k.to_bytes()
            if b != raw: errs.append("%s @%d: rewrite differs (%d vs %d bytes)" % (objs[0].name, off, len(b), len(raw)))
        except Exception as e:
            errs.append("%s @%d: %s" % (objs[0].name, off, e))
    return not errs, len(sk), errs

def objpath(o): return "/".join([p for p in o.path if p and p != "<clip>"] + [o.name or ""])

def dump(lv, suffix):
    for off, (ch, raw, objs) in skins(lv).items():
        if not any(objpath(o).endswith(suffix) for o in objs): continue
        k = Skin.parse(ch)
        print("HEAD @%d, objects %s" % (off, ", ".join(objpath(o) for o in objs)))
        print("  LCHE", k.lche, " HPTS ends", k.hpts)
        print("  ranges", k.ranges())
        print("  HPVD groups %d (targets %d..%d), HPMO %s, VRMP %d pairs, HMTX %d" % (
            len(k.hpvd), min(g[0] for g in k.hpvd), max(g[0] for g in k.hpvd),
            [(r["n"], r["count"], r["bone"]) for r in k.hpmo], len(k.vrmp), len(k.hmtx)))
        for r in k.hpmo:
            print("   HPMO bone", r["bone"], [tuple(e[:4]) for e in r["entries"]])

def levels(root):
    out = []
    for dp, dn, fn in os.walk(root):
        for f in sorted(fn):
            if f.lower().endswith(".zip") and "_Laptop" not in f and "_Pre" not in f: out.append(os.path.join(dp, f))
    return out

def main():
    a = sys.argv[1:]
    if a and a[0] == "--all":
        root = a[1] if len(a) > 1 else FRESH
        bad = tot = nl = 0
        for z in levels(root):
            try:
                zf = zipfile.ZipFile(z)
                if not any(n.lower() == "pack.spk" for n in zf.namelist()): continue
                lv = S.Level(z)
            except Exception as e:
                print("skip %s: %s" % (os.path.relpath(z, root), e)); continue
            ok, n, errs = roundtrip(lv); tot += n; nl += 1; bad += len(errs)
            print("%-40s %3d skinned blocks %s" % (os.path.relpath(z, root), n, "OK" if ok else "FAIL"))
            for e in errs: print("   " + e)
        print("%d levels, %d blocks, %d failures" % (nl, tot, bad)); print("PASS" if bad == 0 and tot > 0 else "FAIL")
        sys.exit(0 if bad == 0 and tot > 0 else 1)
    lv = S.Level(a[0])
    if "--dump" in a: dump(lv, a[a.index("--dump") + 1]); return
    ok, n, errs = roundtrip(lv)
    for off, (ch, raw, objs) in skins(lv).items():
        k = Skin.parse(ch)
        if len(k.lche) < 4: print("%-60s (no LCHE: %s)" % (objpath(objs[0])[-60:], k.order)); continue
        print("%-60s points %d render %d bones %d HPVD %d VRMP %d x%d" % (objpath(objs[0])[-60:], k.points, k.render, k.bones, len(k.hpvd), len(k.vrmp), len(objs)))
    print("round trip %s (%d blocks)" % ("OK" if ok else "FAILED", n))
    for e in errs: print("  " + e)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
