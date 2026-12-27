"""Automated test: mod/features.ini [levels] jungle_suit_range - with jungle_suit_hostile, C4_1's Colombian soldiers
attack 47 in his jungle suit only within this many metres (0, the default = as far as the soldier can see).
tools/rr_jungle_hostile.py puts the attack block into C4_1_ColumbianGuard.sdl's ValidateAttack; a range > 0 wraps
its two lines in `if (TrackLinkObj.GetDistanceToObject(iRefHitman) < R)`. build_mod reads the value as a number
(a bad value = 0). test_jungle_suit_hostile covers the default (no range) in the game.

Static (always; alone with `--static`):
  build    build_mod.patch_level on the clean C4_1 (test-results/jungle_suit_range/), with ONLY jungle_suit_hostile on
           (every other switch off; build_mod.BIG_SCRIPTS set as script_size_limit does), jungle_suit_range "25", "0"
           and "far" (not a number): one RRJUNGLE block each; "25" has the `< 25.0` distance gate around the attack
           and patch_level's note says "(25 m)"; "0" and "far" have no gate.
  release  the built C4_1 (build/release, or --release DIR): the block once, the gate exactly as this checkout's
           features.ini value says (none for 0), and no precompiled (PSCR) script left that is or #includes
           ColumbianGuard (the clean C4_1 has 9 such soldier classes), so the game compiles the patched source
           (skipped, printed, when jungle_suit_hostile is off).
Live (headless, muted, god 1): a private copy of the test install's C4_1 whose ColumbianGuard script has the block
with a RANGE_M = 5 m gate in place of the build's (the only change; the build already dropped the script's PSCR entry).
47 in his jungle suit, nothing in his hands, is put FAR_CM (9 m) from a Colombian soldier on each side in turn (3 s
each): no "RRJUNGLE attack" and no " OV bad guy detected" (stock Guard.sdl) line; then NEAR_CM (3 m) on each side:
the soldier attacks ("RRJUNGLE attack" and " OV bad guy detected" within 12 s).
If the near ring never attacks while the static part passes, GetDistanceToObject may not return metres (the patch
compares it with metres): look at that before blaming the ranges.
PASS: every check. `--stock` (and MUTATE const STOCK): the clean C4_1 in place of the builds and the release (no
block), and the live copy with the block WITHOUT the gate (the range ignored): the far ring attacks: FAIL.
Not covered: the U'wa (test_jungle_suit_hostile), ranges other than 5 m in the game.
About 1-2 minutes (one C4_1 load). Not RUN_ALONE: no menus, no mouse, private level copy.
Paths: FRESH and build/release of this checkout, or of the checkout named by env C47_DATA_ROOT (read only).
"""
import glob, math, os, re, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import c47spk as S, pscr
import rr_jungle_hostile as J
import build_mod as B

DATA = os.environ.get("C47_DATA_ROOT") or C47
FRESH = os.path.join(DATA, "Hitman Codename 47 GOG FRESH")
REL = os.path.join(DATA, "build", "release")
if "--release" in sys.argv: REL = sys.argv[sys.argv.index("--release") + 1]
STOCK = "--stock" in sys.argv          # clean C4_1 for the static part, no gate in the live copy: a module switch for mutate.py
STATIC_ONLY = "--static" in sys.argv
MUTATE = [("const", "STOCK", True)]
if STOCK: REL = FRESH
OUT = os.path.join(TOOLS, "test-results", "jungle_suit_range")
RANGE_M = 5.0
FAR_CM = 900.0
NEAR_CM = 300.0
SECS_EACH = 3.0
ATTACK_S = 12.0

ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def member(names):
    return next((n for n in names if os.path.basename(n.replace("\\", "/")).lower() == J.TARGET), None)

def script(z):
    """(script text, the PSCR entries that are or #include - at any depth - the ColumbianGuard script) of level zip z."""
    zr = zipfile.ZipFile(z); m = member(zr.namelist())
    t = zr.read(m).decode("latin-1").replace("\r\n", "\n") if m else ""
    inc = {}
    for n in zr.namelist():
        if n.lower().endswith(".sdl"):
            inc[os.path.basename(n.replace("\\", "/")).lower()] = [os.path.basename(x.replace("\\", "/")).lower()
                for x in re.findall(r'#include\s+"([^"]+)"', zr.read(n).decode("latin-1"))]
    zr.close()
    def touches(b, seen=()):
        return b == J.TARGET or any(touches(i, seen + (b,)) for i in inc.get(b, []) if i not in seen)
    ver, ents = pscr.split(S.Level(z).root.find("RCSP").maindata)
    return t, [e[0] for e in ents if touches(os.path.basename(e[0].replace("\\", "/")).lower())]

def gate(t):
    """(RRJUNGLE blocks, the distance gate's number or None) of a script text."""
    n = t.count("RRJUNGLE attack")
    i = t.find("R&R jungle suit hostile"); j = t.find("RRJUNGLE attack", i)
    body = t[i:j] if i >= 0 and j > i else ""
    k = body.find("GetDistanceToObject(iRefHitman) < ")
    return n, (float(body[k:].split("< ", 1)[1].split(")", 1)[0]) if k >= 0 else None)

def build(value):
    B.F = {k: False for k in FEATS}; B.F.update(jungle_suit_hostile=True, jungle_suit_range=value)
    B.BIG_SCRIPTS = True
    src = glob.glob(os.path.join(FRESH, "C4_*", "C4_1.zip"))[0]
    if STOCK: return src, []
    out = os.path.join(OUT, "C4_1_range_%s.zip" % value)
    return out, B.patch_level(src, out, "C4_1", False)

def static():
    global FEATS
    B.FRESH = FRESH; os.makedirs(OUT, exist_ok=True)
    FEATS = B.load_features(B.FEATURES)
    for value, want in (("25", 25.0), ("0", None), ("far", None)):
        z, notes = build(value)
        n, g = gate(script(z)[0])
        note_ok = ("jungle suit hostile (25 m)" in notes) if want else any(x == "jungle suit hostile" for x in notes)
        check("build jungle_suit_range=%s: one block, gate %s" % (value, want), n == 1 and g == want and note_ok,
              "(blocks %d, gate %s, notes %s)" % (n, g, [x for x in notes if "jungle" in x]))
    if FEATS.get("jungle_suit_hostile", True) is not True and not STOCK:
        print("skip release: jungle_suit_hostile off"); return
    try: rv = float(FEATS.get("jungle_suit_range") or 0)
    except ValueError: rv = 0.0
    bp = glob.glob(os.path.join(REL, "C4_*", "C4_1.zip"))
    t, pre = script(bp[0]) if bp else ("", [])
    n, g = gate(t)
    check("release C4_1: one block, gate %s (features.ini jungle_suit_range=%s)" % (rv if rv > 0 else None, FEATS.get("jungle_suit_range")),
          n == 1 and g == (rv if rv > 0 else None), "(blocks %d, gate %s)" % (n, g))
    check("release C4_1: no precompiled script that is or includes ColumbianGuard (the game compiles the patched source)",
          bp and t and not pre, str(pre[:4]))

# ---------------------------------------------------------------- live (as test_jungle_suit_hostile)
def name_of(g, t):
    try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
    except OSError: return None

def outfit(g, o):
    r = g.remote.call(g.p.u32(g.p.u32(o) + 0x508), (), this=o)
    return g.p.cstr(r, 80) if r else None

def place(g, pos):
    h = g.hero(); m = g.p.read(h + 0x8c4, 36)
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=h)

def ring(g, npc, dist):
    """47 `dist` cm from npc on 4 sides, SECS_EACH s each; -> (first RRJUNGLE, first attack) in game s, or None."""
    g.capture_log(); g.take_log(); t0 = g.time(); jung = att = None
    for k in range(4):
        gp = g.char_pos(npc); a = math.radians(90 * k)
        place(g, (gp[0] + dist * math.cos(a), gp[1] + 120.0, gp[2] + dist * math.sin(a)))
        end = g.time() + SECS_EACH
        while g.time() < end:
            g.advance(0.1)
            for l in g.take_log():
                if "RRJUNGLE attack" in l and jung is None: jung = g.time() - t0
                if "OV bad guy detected" in l and att is None: att = g.time() - t0
        if att is not None: break
    return jung, att

def source():
    """The test install's C4_1 ColumbianGuard script with the block's gate set to RANGE_M (STOCK: no gate)."""
    import headless
    z = zipfile.ZipFile(glob.glob(os.path.join(headless.GAME, "C4_*", "C4_1.zip"))[0]); m = member(z.namelist())
    t = z.read(m).decode("latin-1"); z.close()
    nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
    n, g0 = gate(t)
    assert n == 1, "the test install's C4_1 has no jungle block (jungle_suit_hostile off in its build?)"
    old = J.block(g0 or 0.0)
    assert t.count(old) == 1, "the block is not rr_jungle_hostile.block(%s) as built" % g0
    return m, t.replace(old, J.block(0.0 if STOCK else RANGE_M)).replace("\n", nl)

def live():
    import headless, testcopy
    m, text = source()
    src = glob.glob(os.path.join(headless.GAME, "C4_*", "C4_1.zip"))[0]
    path, rel = headless.cached_level("C4_ColombianRainForest", lambda p: testcopy.make(src, p, scripts={m: text.encode("latin-1")}),
                                      key=("jungle_suit_range", STOCK, text), depends=[src, os.path.join(TOOLS, "rr_jungle_hostile.py")])
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, timeout=300)
        try:
            g.advance(5.0); g._hero = 0
            suit = outfit(g, g.hero())
            check("47 starts C4_1 in the jungle suit", suit == "Jungle", "(%r)" % suit)
            chars = {name_of(g, t): t for t in g.characters() if t != g.hero()}
            names = sorted(n for n in chars if n)
            sold = [n for n in names if n.startswith("TowerSoldier")] + [n for n in names if n.startswith("Patrol_")]
            check("found a Colombian soldier", sold, str(sold[:3]))
            if not sold: return
            j, a = ring(g, chars[sold[0]], FAR_CM)
            print("far ring (%.0f m, gate %s m): RRJUNGLE %s, attack %s" % (FAR_CM / 100, "none" if STOCK else RANGE_M, j, a))
            check("no attack beyond the range", j is None and a is None)
            j, a = ring(g, chars[sold[0]], NEAR_CM)
            print("near ring (%.0f m): RRJUNGLE %s s, attack %s s" % (NEAR_CM / 100, j, a))
            check("the soldier attacks within the range", j is not None and a is not None and a <= ATTACK_S)
            check("game alive", g.alive())
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)

if __name__ == "__main__":
    static()
    if not STATIC_ONLY: live()
    print("%s%s" % ("PASS" if ok else "FAIL", " (static only)" if STATIC_ONLY else ""))
    sys.exit(0 if ok else 1)
