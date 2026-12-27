"""Automated test: mod/features.ini [levels] detection_tuning (default no) - every number that decides how fast a guard
notices 47 in one section, scripts\\c47menu.ini [Detection] (tools/detection_tuning.py writes it; c47menu
detection.rs reads it once at game start; Enabled=0 = nothing changes).

Static (always; alone with `--static`):
  ini      the built c47menu.ini (build/release, or --release DIR) has one [Detection] section, Enabled = the switch in
           this checkout's features.ini, and every key of detection_tuning.ROWS at its "stock" value.
  plugin   detection.rs reads every one of those keys, and its built-in default for each (the GetPrivateProfileIntA
           default of the six engine keys; for the meter keys the Tune DT field the key sets, x1000 for per-mille /
           ms keys, x100 for percent keys) is the same stock value - so Enabled=1 with the written section changes
           nothing until a number is edited ("Defaults = stock").
  asi      the built scripts\\c47menu.asi carries the strings "Detection" and every key (the shipped plugin has the module).
Live (headless C1_1 of the test install, muted, god; a private copy of mod/assets/plugins/c47menu.asi with its own
c47menu.ini: [Detection] Enabled=1, VisRangePercent=150, VisSpeedPercent=80, FovH=120, FovV=70, NearCm=300,
LostSightMs=1500, Rise=700): after the level loads, the plugin's c47menu_detect export says Enabled (bit 0), all 7
engine sites patched (bits 8-14) and the six engine numbers + Rise as set; each of the 7 HitmanDlc instructions
(detection.rs SITES: SetVisRange range / speed x100, the view cone's two half angles, the 200 cm near radius, the two
1.0 s lost-sight delays) now reads its number from the plugin (150.0, 80.0, 60 deg and 35 deg in radians, 300.0, 1.5,
1.5) and the engine's shared constants themselves are unchanged (100.0, 70 deg, 45 deg, 200.0, 1.0).
PASS: every check. `--stock` (and MUTATE const STOCK): the clean install in place of the release (no c47menu.ini) and
the live ini with Enabled=0 (nothing patched): FAIL. MUTATE ini [Detection] Enabled=0: the live part FAILs.
Not covered: that a guard really sees 47 later / from further away with other numbers (the engine paths are only
shown to read the plugin's values; tasks/notes/detection-tuning.md has where each is used); the suspicion-meter rows
beyond Rise (they need [Menu] Suspicion=1 and a guard watching).
About 1 minute (one C1_1 load). Not RUN_ALONE: no menus, no mouse, private plugin folder.
Paths: build/release of this checkout, or of the checkout named by env C47_DATA_ROOT (read only).
"""
import math, os, re, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import configparser
import detection_tuning as DTN

DATA = os.environ.get("C47_DATA_ROOT") or C47
REL = os.path.join(DATA, "build", "release")
if "--release" in sys.argv: REL = sys.argv[sys.argv.index("--release") + 1]
STOCK = "--stock" in sys.argv          # the clean install's files + Enabled=0 in the live ini: a module switch for mutate.py
STATIC_ONLY = "--static" in sys.argv
MUTATE = [("const", "STOCK", True), ("ini", "c47menu", "Detection", "Enabled", "0")]
if STOCK: REL = os.path.join(DATA, "Hitman Codename 47 GOG FRESH")
RS = os.path.join(C47, "plugins", "c47menu", "src", "detection.rs")
ASI_SRC = os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "detection_tuning_%d" % os.getpid())
LEVEL = "C1_HongKong/C1_1.zip"
BASE = 0x0fcc0000
# detection.rs SITES: (instruction, constant it reads, kind, test value it must read instead)
SITES = [(0x0fe02885, 0x0feb0ea0, "d"), (0x0fe02892, 0x0feb0ea0, "d"), (0x0fdf29f6, 0x0feca990, "d"),
         (0x0fdf2a64, 0x0feb18e8, "d"), (0x0fdfd418, 0x0feb0c48, "f"), (0x0fdfd659, 0x0feb0e98, "f"),
         (0x0fdfd03d, 0x0feb0e98, "f")]
TEST = dict(VisRangePercent=150, VisSpeedPercent=80, FovH=120, FovV=70, NearCm=300, LostSightMs=1500, Rise=700)
WANT_SITE = [150.0, 80.0, math.radians(60.0), math.radians(35.0), 300.0, 1.5, 1.5]
WANT_CONST = {0x0feb0ea0: ("d", 100.0), 0x0feca990: ("d", math.radians(70.0)), 0x0feb18e8: ("d", math.radians(45.0)),
              0x0feb0c48: ("f", 200.0), 0x0feb0e98: ("f", 1.0)}

ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

cp = configparser.ConfigParser(inline_comment_prefixes=(";",)); cp.read(os.path.join(C47, "mod", "features.ini"))
def on(k, default=True):
    for s in cp.sections():
        if cp.has_option(s, k): return cp.get(s, k).strip().lower() in ("yes", "true", "1", "on")
    return default

def section(text, name):
    """[(key, value)] of every [name] section in an ini text (comments skipped), and how many such sections."""
    rows, n, cur = [], 0, None
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            cur = s[1:-1]; n += cur == name
        elif cur == name and "=" in s and not s.startswith(";"):
            k, v = s.split("=", 1); rows.append((k.strip(), v.strip()))
    return rows, n

def plugin_defaults():
    """{ini key: the plugin's built-in default, in the ini's units} read from detection.rs."""
    t = open(RS, encoding="utf-8").read()
    out = {k: int(v) for k, v in re.findall(r'get\(b"(\w+)\\0", (\d+)\)', t)}
    body = t[t.index("pub(crate) static mut DT: Tune = Tune {"):]; body = body[:body.index("};")]
    dt = {k: float(v) for k, v in re.findall(r"(\w+): ([0-9.]+)", body)}
    scale = dict(pm=1000.0, pc=100.0, ms=1000.0, n=1.0)
    for field, fn, key in re.findall(r"t\.(\w+) = (pm|pc|ms|n)\(b\"(\w+)\\0\", t\.\w+\)", t):
        if field in dt: out[key] = int(round(dt[field] * scale[fn]))
    return out

def static():
    want_on = on("detection_tuning", False)
    ini = os.path.join(REL, "scripts", "c47menu.ini")
    text = open(ini, encoding="latin-1").read() if os.path.exists(ini) else ""
    rows, n = section(text, "Detection"); got = dict(rows)
    check("built c47menu.ini has one [Detection] section", n == 1, "(%d; %s)" % (n, ini if text else "no c47menu.ini"))
    check("Enabled = the switch (%s)" % ("yes" if want_on else "no"), got.get("Enabled") == ("1" if want_on else "0"), "(Enabled=%s)" % got.get("Enabled"))
    bad = [(k, got.get(k), s) for k, s, _f, _h, _c in DTN.ROWS if got.get(k) != str(s)]
    check("all %d keys at their stock value" % len(DTN.ROWS), not bad, str(bad[:6]))
    d = plugin_defaults()
    miss = [k for k, s, _f, _h, _c in DTN.ROWS if k not in d]
    diff = [(k, s, d[k]) for k, s, _f, _h, _c in DTN.ROWS if k in d and d[k] != s]
    check("detection.rs reads every key", not miss, str(miss))
    check("detection.rs's defaults = the ini's stock values", not diff, "(key, ini, plugin) %s" % diff)
    asi = os.path.join(REL, "scripts", "c47menu.asi")
    b = open(asi, "rb").read() if os.path.exists(asi) else b""
    lost = [k for k in ["Detection"] + [r[0] for r in DTN.ROWS] if (k + "\0").encode() not in b]
    check("built c47menu.asi carries [Detection] and every key", b and not lost, str(lost[:6]) if b else "(no %s)" % asi)

def export(g, asi, name):
    import headless
    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
    return g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(name.encode() + b"\0")))

def live():
    import headless
    os.makedirs(PLUG, exist_ok=True)
    asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(ASI_SRC, asi)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Detection]\nEnabled=%d\n" % (0 if STOCK else 1) + "".join("%s=%d\n" % kv for kv in TEST.items()))
    try:
        g = headless.Game(LEVEL, lock=True, timeout=240, cmds=["god 1", "invisible 1"], plugins=[asi])
        try:
            g.advance(2.0)
            rb = g.p.modules()["hitmandlc.dlc"] - BASE
            a = export(g, asi, "c47menu_detect")
            d = struct.unpack("<8I", g.p.read(a, 32)) if a else None
            print("c47menu_detect: %s" % (None if d is None else ["0x%x" % d[0]] + list(d[1:])))
            check("Enabled read (bit 0) and all 7 engine sites patched (bits 8-14)", d is not None and d[0] & 1 and (d[0] >> 8) & 0x7f == 0x7f)
            want = [TEST[k] for k in ("VisRangePercent", "VisSpeedPercent", "FovH", "FovV", "NearCm", "LostSightMs", "Rise")]
            check("numbers as set in the ini", d is not None and list(d[1:]) == want, "(want %s)" % want)
            for i, (site, const, kind) in enumerate(SITES):
                op = g.p.u32(site + rb + 2)
                v = struct.unpack("<d" if kind == "d" else "<f", g.p.read(op, 8 if kind == "d" else 4))[0]
                check("site %d (0x%08x) reads %.4f from the plugin" % (i, site, WANT_SITE[i]),
                      op != const + rb and abs(v - WANT_SITE[i]) < 1e-4, "(operand 0x%08x -> %.4f)" % (op, v))
            for const, (kind, w) in WANT_CONST.items():
                v = struct.unpack("<d" if kind == "d" else "<f", g.p.read(const + rb, 8 if kind == "d" else 4))[0]
                check("engine constant 0x%08x unchanged (%.4f)" % (const, w), abs(v - w) < 1e-4, "(%.4f)" % v)
            check("game alive", g.alive())
        finally:
            g.close()
    finally:
        shutil.rmtree(PLUG, ignore_errors=True)

if __name__ == "__main__":
    static()
    if not STATIC_ONLY: live()
    print("%s%s" % ("PASS" if ok else "FAIL", " (static only)" if STATIC_ONLY else ""))
    sys.exit(0 if ok else 1)
