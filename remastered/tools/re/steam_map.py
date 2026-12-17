"""Steam build support: map the mod's engine addresses (written for the GOG build) to the Steam build.

The Steam copy (HitmanDlc.dlc etc. dated 2000-12-18) is a slightly later compile than GOG's (2000-12-01): same section
sizes, same data layout (.rdata/.data addresses unchanged), but code moved. HitmanDlc: one function near 0x0fd28700
(the options screen) grew by 0x10 bytes, so .text before it is +0 and after it +0x10. EngineData / System.dll have
~15-20 small runs (-91 .. +80). RenderOpenGL, Sound, Locale, Globals: code unchanged (dates / version bytes only).
gsc.dll: +3 after 0x0fbf4500 (build_mod.py finds its patch site by pattern, not by this table).

Static only: reads the two clean installs, never runs or changes either.
  python tools/re/steam_map.py            write plugins/common/build_map.rs (the per-build run tables)
  python tools/re/steam_map.py --check    every engine address in plugins/ + test_signatures + rr_*.py: is it in a
                                          run and do the GOG / Steam bytes around it match? exit 1 if not.
Without a Steam install (STEAM FRESH folder or C47_STEAM env var) both modes print a note and exit 0."""
import os, re, sys, bisect, struct, collections
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
C47 = os.environ.get("C47_ROOT", r"J:\GameDev\C47")
GOG = os.environ.get("C47_GOG", os.path.join(C47, "Hitman Codename 47 GOG FRESH"))
STEAM = os.environ.get("C47_STEAM", os.path.join(C47, "Hitman Codename 47 STEAM FRESH"))
OUT = os.path.join(REPO, "plugins", "common", "build_map.rs")
MODS = ["HitmanDlc.dlc", "System.dll", "EngineData.dll", "Globals.dll", "Sound.dll", "RenderOpenGL.dll", "gsc.dll",
        "Locale.dll"]

class PE:
    def __init__(s, path):
        s.d = d = open(path, "rb").read()
        pe = struct.unpack_from("<I", d, 0x3c)[0]
        s.ts = struct.unpack_from("<I", d, pe + 8)[0]
        s.base = struct.unpack_from("<I", d, pe + 0x34)[0]; s.size = struct.unpack_from("<I", d, pe + 0x50)[0]
        n = struct.unpack_from("<H", d, pe + 6)[0]; so = pe + 0x18 + struct.unpack_from("<H", d, pe + 0x14)[0]
        s.secs = [(d[so + 40 * i:so + 40 * i + 8].rstrip(b"\0").decode("latin1"),) + struct.unpack_from("<4I", d, so + 40 * i + 8)
                  for i in range(n)]                                     # name, vsize, va, rawsize, raw
        rva, sz = struct.unpack_from("<II", d, pe + 0x18 + 96 + 5 * 8); s.relocs = set()
        o = s.off(s.base + rva) if rva else None
        while o is not None and o < s.off(s.base + rva) + sz:
            page, bs = struct.unpack_from("<II", d, o)
            if bs == 0: break
            for i in range((bs - 8) // 2):
                e = struct.unpack_from("<H", d, o + 8 + 2 * i)[0]
                if e >> 12 == 3: s.relocs.add(s.base + page + (e & 0xfff))
            o += bs
    def off(s, va):
        r = va - s.base
        for nm, vs, v, rs, raw in s.secs:
            if v <= r < v + max(vs, rs): return r - v + raw if r - v < rs else None
    def sec(s, va):
        r = va - s.base
        for nm, vs, v, rs, raw in s.secs:
            if v <= r < v + max(vs, rs): return nm
    def text(s): return [x for x in s.secs if x[0] == ".text"][0]

def find(root, name):
    for f in os.listdir(root):
        if f.lower() == name.lower(): return os.path.join(root, f)

def load():
    return {n: (PE(find(GOG, n)), PE(find(STEAM, n))) for n in MODS}

def runs_of(g, s, B=32, STEP=16):
    """[(gog_start, gog_end, delta)] for .text: 32-byte blocks (every 16) found unchanged at some delta (-0x200..0x200)."""
    _, vs, v, rs, raw = g.text(); _, vs2, v2, rs2, raw2 = s.text()
    a = g.d[raw:raw + min(rs, vs)]; b = s.d[raw2:raw2 + min(rs2, vs2)]; prev = 0; runs = []
    for o in range(0, len(a) - B, STEP):
        blk = a[o:o + B]
        if len(set(blk)) < 6: continue                                   # padding / zeros: no evidence
        for d in [prev] + list(range(-0x200, 0x201)):
            if 0 <= o + d and b[o + d:o + d + B] == blk:
                va = g.base + v + o
                if runs and runs[-1][2] == d and va <= runs[-1][1] + 0x400: runs[-1][1] = va + B
                else: runs.append([va, va + B, d])
                prev = d; break
    # close small gaps between runs of the same delta; split gaps between different deltas evenly is NOT done:
    # an address in a gap (changed code) maps to +0, so a feature's original-bytes check fails there and it stays off
    out = []
    for r in [r for r in runs if r[1] - r[0] >= 0x60]:                  # 1-2 block "runs" are chance matches
        if out and out[-1][2] == r[2]: out[-1][1] = r[1]
        else: out.append(list(r))
    runs, out = out, []
    for r in runs:
        if out and out[-1][2] == r[2]: out[-1][1] = r[1]
        else: out.append(list(r))
    first, last = g.base + v, g.base + v + vs
    if out: out[0][0] = min(out[0][0], first) if out[0][2] == 0 else out[0][0]
    return [tuple(r) for r in out]

def delta_at(runs, va):
    for a, b, d in runs:
        if a <= va < b: return d
    return None

def write(mods, out=OUT):
    lines = ["//! GENERATED by tools/re/steam_map.py - do not edit. Engine addresses in the plugins are written for the GOG",
             "//! build (preferred bases). rb(va, pref, base) = that address in the loaded module: + the Steam build's code",
             "//! shift when the module's PE date says Steam (data never moved; code outside a run maps +0, so a patch's",
             "//! original-bytes check fails there and the feature stays off). Unknown builds: no shift.",
             "#![allow(dead_code)]", "",
             "/// (preferred base, Steam PE TimeDateStamp, [(GOG va from, GOG va to, shift)])",
             "pub(crate) static STEAM_RUNS: &[(u32, u32, &[(u32, u32, i32)])] = &["]
    for n, (g, s) in mods.items():
        runs = [r for r in runs_of(g, s) if r[2] != 0]
        if not runs: continue
        lines.append("    // %s (GOG %08x, Steam %08x)" % (n, g.ts, s.ts))
        lines.append("    (0x%08x, 0x%08x, &[" % (g.base, s.ts))
        for a, b, d in runs: lines.append("        (0x%08x, 0x%08x, %d)," % (a, b, d))
        lines.append("    ]),")
    lines += ["];", "",
              "/// TimeDateStamp of the module loaded at base (its PE header is mapped read-only at the base).",
              "pub(crate) unsafe fn pe_date(base: usize) -> u32 {",
              "    if base == 0 { return 0; }",
              "    let pe = base + ((base + 0x3c) as *const u32).read_unaligned() as usize;",
              "    ((pe + 8) as *const u32).read_unaligned()",
              "}", "",
              "/// GOG-build address va (module preferred base pref) -> address in the module loaded at base, for this build.",
              "pub(crate) fn rb(va: usize, pref: usize, base: usize) -> usize {",
              "    let ts = unsafe { pe_date(base) };",
              "    for &(ib, t, runs) in STEAM_RUNS {",
              "        if ib as usize != pref || t != ts { continue; }",
              "        for &(a, b, d) in runs {",
              "            if va >= a as usize && va < b as usize { return (va as isize + d as isize) as usize - pref + base; }",
              "        }",
              "    }",
              "    va - pref + base",
              "}", "",
              "/// 1 = Steam build of this module, 0 = anything else (GOG / unknown).",
              "pub(crate) fn is_steam(pref: usize, base: usize) -> bool {",
              "    let ts = unsafe { pe_date(base) };",
              "    STEAM_DATES.iter().any(|&(ib, t)| ib as usize == pref && t == ts)",
              "}", "",
              "pub(crate) static STEAM_DATES: &[(u32, u32)] = &["]
    for n, (g, s) in mods.items(): lines.append("    (0x%08x, 0x%08x),   // %s" % (g.base, s.ts, n))
    lines += ["];", ""]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", newline="\n").write("\n".join(lines))
    print("wrote", out)

# ---------------------------------------------------------------- --check: every address the mod uses
HEX = re.compile(r"\b0x0?(f[b-f][0-9a-fA-F_]{5,6})\b")
def sources():
    src = []
    for root, dirs, files in os.walk(os.path.join(REPO, "plugins")):
        if "target" in root: continue
        src += [os.path.join(root, f) for f in files if f.endswith(".rs") and f != "build_map.rs"]
    src.append(os.path.join(REPO, "tools", "tests", "test_signatures.py"))
    src += [os.path.join(REPO, "tools", f) for f in os.listdir(os.path.join(REPO, "tools"))
            if f.startswith(("rr_", "build_mod")) and f.endswith(".py")]
    return src

def check(mods):
    def which(va):
        best = None
        for n, (g, s) in mods.items():
            if g.base + 0x1000 <= va < g.base + g.size and g.sec(va) not in (None, ".reloc"):
                if best is None or g.base > mods[best][0].base: best = n
        return best
    runs = {n: runs_of(g, s) for n, (g, s) in mods.items()}
    def shift(va):
        n = which(va)
        if n is None or mods[n][0].sec(va) != ".text": return 0
        return delta_at(runs[n], va) or 0
    uses = collections.defaultdict(list)
    for f in sources():
        for ln, line in enumerate(open(f, encoding="utf-8", errors="replace"), 1):
            code = line.split("//")[0] if f.endswith(".rs") else line.split("#")[0]
            for m in HEX.finditer(code):
                v = int(m.group(1).replace("_", ""), 16); n = which(v)
                if n: uses[(n, v)].append("%s:%d" % (os.path.relpath(f, REPO).replace("\\", "/"), ln))
    bad = 0; cnt = collections.Counter()
    for (n, va) in sorted(uses):
        g, s = mods[n]; sec = g.sec(va)
        d = delta_at(runs[n], va) if sec == ".text" else 0
        if d is None: d = 0; status = "NOT IN A RUN"
        else: status = None
        ok = tot = 0; i = -32
        while i < 48:                                                     # window compare, relocated dwords mapped
            a = va + i; o1, o2 = g.off(a), s.off(a + d)
            if a in g.relocs:
                if o1 is not None and o2 is not None and o2 + 4 <= len(s.d):
                    gv = struct.unpack_from("<I", g.d, o1)[0]; sv = struct.unpack_from("<I", s.d, o2)[0]
                    tot += 4; ok += 4 * (sv == gv + shift(gv))
                i += 4; continue
            if o1 is not None and o2 is not None: tot += 1; ok += g.d[o1] == s.d[o2]
            i += 1
        sc = ok / tot if tot else 0
        # the 8 bytes AT the address (what original-bytes checks look at); rel32 call displacements across a moved
        # boundary are the only expected differences
        o1, o2 = g.off(va), s.off(va + d)
        eq8 = o1 is not None and o2 is not None and g.d[o1:o1 + 8] == s.d[o2:o2 + 8]
        # no file bytes to compare outside .text (the zero-filled tail of .data, e.g. RenderOpenGL 0x0fbb2df8 VBUF_PTR):
        # the data layout is the same in both builds (see the header), so the address carries over unchanged
        if status is None and tot == 0 and sec != ".text": status = "ok"
        if status is None: status = "ok" if sc >= 0.999 else ("ok~" if sc >= 0.9 else "MISMATCH")
        cnt[status] += 1; bad += status not in ("ok", "ok~")
        if status != "ok" or "-v" in sys.argv:
            print("%-15s %08x -> %08x %+4d %-6s %-12s %.3f %s  %s" % (n, va, va + d, d, sec, status, sc,
                  "eq8" if eq8 else "ne8", uses[(n, va)][0]))
    print("%d addresses: %s  (ok~ = only relocated pointers / call displacements differ nearby)" % (sum(cnt.values()), dict(cnt)))
    return bad

if __name__ == "__main__":
    if not os.path.isdir(STEAM) or not os.path.isdir(GOG):
        print("no GOG + Steam install side by side (%s): nothing to do" % STEAM); sys.exit(0)
    mods = load()
    if "--check" in sys.argv: sys.exit(1 if check(mods) else 0)
    write(mods)
