"""Automated test: 47's jungle suit is hostile on sight (feature jungle_suit_hostile, tools/rr_jungle_hostile.py).

Static (no game):
  - the patch finds its anchor in the clean C4_1_ColumbianGuard.sdl, inserts the block once, keeps CRLF, is idempotent,
    and only C4_1 is patched;
  - stock C4_2 / C4_3 already have their own jungle rule (C4_2 soldiers: suit contains "jungle"; C4_3ValidateAttack.sdl);
  - the built C4_1.zip (build/release) carries the patch when the switch is on.
Live (headless, muted, god 1; C4_1 of the test install, or with --stock the clean GOG C4_1 as a private copy):
  soldier  47 in his jungle suit, nothing in his hands, is put 6 m from a Colombian soldier on each side in turn
           (TowerSoldier*, else a Patrol_*; 3 s each, so the soldier's facing doesn't matter): the soldier attacks - the log's "RRJUNGLE attack" and the
           stock " OV bad guy detected" (Guard.sdl ObjectVisible, ValidateAttack returned 47).
  uwa      the same next to a U'wa guard (TribeMember1, C4_1_IndianGuard): no attack within 12 s (they must stay friends).
`--stock` = expected FAIL (stock C4_1 soldiers ignore an unarmed 47 in the jungle suit).
"""
import glob, math, os, shutil, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
import rr_jungle_hostile as J

STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 6 notes: tasks/notes/test-audit-antigravity.md)
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
REL = os.path.join(C47, "build", "release")
DIST = 600.0                    # cm from the NPC
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def fresh_zip(tag):
    return glob.glob(os.path.join(FRESH, "C4_*", tag + ".zip"))[0]

def static():
    zf = zipfile.ZipFile(fresh_zip("C4_1"))
    out = J.patch("C4_1", zf.read, zf.namelist(), 0.0)
    check("C4_1: one script patched", len(out) == 1, str(list(out)))
    for m, b in out.items():
        t = b.decode("latin-1"); orig = zf.read(m).decode("latin-1")
        check("C4_1: block once, CRLF kept, idempotent", t.count("RRJUNGLE attack") == 1 and ("\r\n" in orig) == ("\r\n" in t)
              and J.patch("C4_1", lambda n: b, [m]) == {})
        r = J.patch_text(orig, 25.0)
        check("C4_1: range 25 m adds the distance check", "GetDistanceToObject(iRefHitman) < 25.0" in r)
    for tag in ("C4_2", "C4_3"):
        zf = zipfile.ZipFile(fresh_zip(tag))
        check("%s: not patched" % tag, J.patch(tag, zf.read, zf.namelist()) == {})
        txt = "".join(zf.read(n).decode("latin-1") for n in zf.namelist() if n.lower().endswith(".sdl"))
        check("%s: stock jungle rule present" % tag, 'contains("jungle")' in txt or 'GetSuit(iRefHitman)=="Jungle"' in txt)
    built = glob.glob(os.path.join(REL, "C4_*", "C4_1.zip"))
    if built:
        zb = zipfile.ZipFile(built[0])
        g = [n for n in zb.namelist() if os.path.basename(n.replace("\\", "/")).lower() == J.TARGET]
        has = bool(g) and "RRJUNGLE" in zb.read(g[0]).decode("latin-1")
        check("build/release C4_1.zip has the patch", has)

def name_of(g, t):
    try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
    except OSError: return None

def outfit(g, o):
    r = g.remote.call(g.p.u32(g.p.u32(o) + 0x508), (), this=o)
    return g.p.cstr(r, 80) if r else None

def place(g, pos):
    h = g.hero(); m = g.p.read(h + 0x8c4, 36)
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=h)

def ring(g, npc, secs_each=3.0):
    """Put 47 DIST from npc on 4 sides in turn; returns (first RRJUNGLE time, first attack time, lines) in game s."""
    g.capture_log(); g.take_log(); t0 = g.time(); jung = att = None
    for k in range(4):
        gp = g.char_pos(npc); a = math.radians(90 * k)
        place(g, (gp[0] + DIST * math.cos(a), gp[1] + 120.0, gp[2] + DIST * math.sin(a)))
        end = g.time() + secs_each
        while g.time() < end:
            g.advance(0.1)
            for l in g.take_log():
                if "RRJUNGLE attack" in l and jung is None: jung = g.time() - t0
                if "OV bad guy detected" in l and att is None: att = g.time() - t0
        if att is not None: break
    return jung, att

def live():
    path = None
    if STOCK:
        path, rel = headless.private_level("C4_ColombianRainForest")
        shutil.copy2(fresh_zip("C4_1"), path); level = rel.replace("\\", "/")
    else:
        level = "C4_ColombianRainForest/C4_1.zip"
    try:
        g = headless.Game(level, cmds=["god 1"], lock=True)
        try:
            g.advance(5.0); g._hero = 0
            suit = outfit(g, g.hero())
            print("47 wears %r" % suit)
            check("47 starts C4_1 in the jungle suit", suit == "Jungle")
            chars = {name_of(g, t): t for t in g.characters() if t != g.hero()}
            names = sorted(n for n in chars if n)
            print("characters (%d): %s" % (len(names), ", ".join(names[:60])))
            # real soldiers (ColumbianSoldier_01 / Jungle etc. are the outfit carriers, not guards); U'wa guards = TribeMember*
            sold = [n for n in names if n.startswith("TowerSoldier")] + [n for n in names if n.startswith("Patrol_")]
            uwa = [n for n in names if n.startswith("TribeMember")]
            check("found a soldier and a U'wa", sold and uwa, "%s / %s" % (sold[:3], uwa[:3]))
            if not (sold and uwa): return
            # the U'wa first (no fight going on yet)
            j, a = ring(g, chars[uwa[0]], 3.0)
            print("uwa %s: RRJUNGLE %s, attack %s" % (uwa[0], j, a))
            check("U'wa guard does not attack", j is None and a is None)
            j, a = ring(g, chars[sold[0]], 3.0)
            print("soldier %s: RRJUNGLE %s s, attack %s s" % (sold[0], j, a))
            check("soldier attacks 47 in the jungle suit on sight", j is not None and a is not None and a <= 12.0)
            check("game alive", g.alive())
        finally:
            g.close()
    finally:
        if path and os.path.exists(path): os.remove(path)

if __name__ == "__main__":
    if not STOCK: static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
