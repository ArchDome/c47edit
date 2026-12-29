"""MO12: which Russian clips the clean game has, how long they are, which set holds them, who has that set.
Reads only the clean install; prints names, seconds and scripts. No sound is written unless --wav DIR NAME...
  python tools/scratch/russian_clips.py bank LEVEL.zip      every sound of the level: seconds, sets
  python tools/scratch/russian_clips.py all                 waves / sounds named *russ* *boris* *ivan* in every level
  python tools/scratch/russian_clips.py men LEVEL.zip       which objects name which sound set
  python tools/scratch/russian_clips.py speech PREFIX...    entries of English.bin: seconds, peak dB
"""
import collections, glob, os, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import c47spk as S, rr_sd_sounds as R, rr_extra_sounds as X
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")

def riff(d):
    """(format, rate, channels, seconds, data)"""
    if d[:4] != b"RIFF": return None
    p, fmt, data, fact = 12, None, b"", None
    while p + 8 <= len(d):
        t, n = d[p:p + 4], struct.unpack_from("<I", d, p + 4)[0]
        if t == b"fmt ": fmt = struct.unpack_from("<HHIIHH", d, p + 8)
        if t == b"fact": fact = struct.unpack_from("<I", d, p + 8)[0]
        if t == b"data": data = d[p + 8:p + 8 + n]
        p += 8 + n + (n & 1)
    if not fmt: return None
    sec = fact / fmt[2] if fact and fmt[0] != 1 else len(data) / fmt[3]
    return fmt[0], fmt[2], fmt[1], sec, data

def bank(z):
    lv, types, sndr, wav, snds, _, _ = X._open(z, FRESH)
    waves = R.parse(types["WAVC"], 0)
    nm = {struct.unpack("<I", sndr.multidata[k])[0]: sndr.multidata[k + 1].split(b"\0")[0].decode("latin-1")
          for k in range(0, len(sndr.multidata), 2)}
    info = {}
    for i, (wid, n, _) in enumerate(waves):
        r = riff(wav.subchunks[i].maindata) if wav else None
        info[wid] = (nm.get(wid, n), r[3] if r else None)
    out = [(sid, n, *info.get(struct.unpack("<I", m[0])[0], ("?", None))) for sid, n, m in snds]
    return lv, types, out

def level(z):
    return z if os.path.isfile(z) else next(p for p in glob.glob(os.path.join(FRESH, "*", "*.zip")) if os.path.basename(p).lower() == z.lower())

def main(a):
    if a[0] == "bank":
        lv, types, out = bank(level(a[1]))
        print("types", list(types))
        holds = collections.defaultdict(list)
        if "SETC" in types:
            names = {sid: n for sid, n, _, _ in out}
            sets = X.sets_of(types["SETC"]); names.update({i: n for _, i, n, _ in sets})
            for k, i, n, par in sets:
                for q in par:
                    if len(q) >= 4 and len(q) % 4 == 0:
                        for v in struct.unpack("<%dI" % (len(q) // 4), q):
                            if v in names and v != i: holds[v].append(n)
                sub = types["SETC"].subchunks
                if k < len(sub):
                    for v in X._set_members(sub[k]): holds[v].append(n)
            print("SETS", [(i, n) for _, i, n, _ in sets])
            for _, i, n, _ in sets:
                if holds[i]: print("  set", n, "inside", sorted(set(holds[i])))
        for sid, n, w, s in sorted(out, key=lambda x: x[1].lower()):
            print("%6d %-34s %5s s  %-60s %s" % (sid, n, "%.2f" % s if s else "?", w, ",".join(sorted(set(holds[sid])))))
    elif a[0] == "all":
        for z in sorted(glob.glob(os.path.join(FRESH, "*", "C*.zip"))):
            if re.search("Laptop|Pre", os.path.basename(z)): continue
            try: _, _, out = bank(z)
            except Exception as e: print(os.path.basename(z), "not read:", type(e).__name__, e); continue
            hit = [(n, w, s) for _, n, w, s in out if re.search(r"russ|boris|ivan|password", n + w, re.I)]
            print(os.path.basename(z), len(out), "sounds,", len(hit), "hits")
            for n, w, s in hit: print("   %-34s %5s  %s" % (n, "%.2f" % s if s else "?", w))
    elif a[0] == "men":
        lv, types, _ = bank(level(a[1]))
        names = {n for _, _, n, _ in X.sets_of(types["SETC"])}
        c = collections.defaultdict(list)
        for o in lv.objects:
            for p in o.props():
                v = p[-1]
                v = v.split(b"\0")[0].decode("latin-1") if isinstance(v, bytes) else v
                if isinstance(v, str) and v in names: c[v].append((o.name, o.classname))
        for k, v in sorted(c.items()): print(k, len(v), v[:60])
    elif a[0] == "speech":
        import rr_voice as V, math
        d = os.path.join(FRESH, "Sounds", "Speech"); pos = 0
        f = open(os.path.join(d, "English.bin"), "rb")
        for l in open(os.path.join(d, "English.idx"), encoding="latin-1"):
            w = l.split()
            if not w: continue
            size = next(int(x) for x in w[3:] if x.isdigit())
            if any(w[-1].startswith(p) for p in a[1:]):
                f.seek(pos); b = f.read(size); r = riff(b)
                if not r: print(w[-1], "no RIFF at", pos); pos += size; continue
                pcm = V.adpcm_decode(r[4]) if r[0] == 17 else list(struct.unpack("<%dh" % (len(r[4]) // 2), r[4]))
                pk = max(map(abs, pcm)) or 1
                lim = pk * 0.05; on = [i for i, v in enumerate(pcm) if abs(v) > lim]
                print("%-46s %5.2f s  voice %5.2f s  peak %5.1f dB  fmt %d %d Hz" % (w[-1], r[3], (on[-1] - on[0]) / r[1], 20 * math.log10(pk / 32768), r[0], r[1]))
            pos += size
        print("bin size agrees:", pos == os.path.getsize(os.path.join(d, "English.bin")))

main(sys.argv[1:])
