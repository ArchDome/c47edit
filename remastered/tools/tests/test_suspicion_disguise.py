"""Automated headless test: suspicion in a disguise, the Contracts model (suspicion.rs rate(), port plan step 3,
tasks/notes/re-contracts-disguise.md section 8): only a guard in 47's own outfit examines him. The window opens within
2.7 m with sight; the meter rises 1.0 / metres per second (0.66 before playtest 031) (x (1 + 3 x run)), starting 0.45 s after the window opens
when 47 isn't running. Every other NPC gives no disguise rise at all.

C1_4 as test_suspicion: 47 is dressed (hero vfunc 0x504, as the checkpoint replay does) and put 1 / 2 / 3 m from
RedDragonMember_sf_vip_Corr01Elevator, in front of him (the line from test_escort's spot through him). Normal, lockstep, standing.
  d1     his outfit, 1 m: full 1.1-1.8 s after his first sight (0.45 s look + 1.0 s fill; ExamRate 1.0 since playtest 030, owner: faster; his first sight itself
         comes 0.1-4 s after the teleport, as his idle animation turns him); rate 1.0 / d, reason 5 (disguise)
  d15    his outfit, 1.5 m: full 1.6-2.5 s after his first sight; rate 1.0 / d (at 2 m his idle turning breaks
         his sight too often to time it: the 5 s window runs out first)
         (d1 and d15 also need the guard to ATTACK within 2 s of the full meter: the log's "RRRECOG attack" from
         tools/rr_recognize.py's Guard.sdl patch - playtest 031: the meter rose but a same-outfit guard never turned hostile)
  d3     his outfit, 3 m: no rise within 8 s (outside the window)
  other  another NPC's outfit, 1 m: no rise within 6 s
`--stock`: no plugin (expected FAIL).
"""
import math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
from test_suspicion import GUARD, SPOT, place, sym

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
if os.environ.get("C47_SUS_ASI"): ASI = os.environ["C47_SUS_ASI"]       # a private build under test
STOCK = "--stock" in sys.argv     # (its --stock exits FAIL before any check: red by construction - lesson 24)
# tests/mutate.py: lib.rs:494 Suspicion=0 -> d1 / d15 never fill (red). The "nobody else examines him" half (d3, other)
# has no switch: the exam keys ([Detection] ExamCm ...) are only read with [Detection] Enabled=1
MUTATE = [("ini", "c47menu", "Menu", "Suspicion", "0")]
ALL =["d1", "d15", "d3", "other"]
CASES = [a for a in sys.argv[1:] if a in ALL] or ALL
DIST = {"d1": 100.0, "d15": 150.0, "d3": 300.0, "other": 100.0}
GPOS = (-2020.0, 200.0, 2733.0)                     # the guard (test_suspicion SPOT comment)
DRESS_PATH = 0x0fee4f04                             # "AllLevels/HitmanDress.zip\HitmanDress" (checkpoint.rs)

def plugin_dir(case):
    d = os.path.join(TOOLS, "test-results", "suspicion_disguise_%s" % case); os.makedirs(d, exist_ok=True)
    shutil.copy2(ASI, os.path.join(d, "c47menu.asi"))
    with open(os.path.join(d, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nSuspicion=1\nDifficulty=1\nDifficultyFromProfile=0\n")
    return os.path.join(d, "c47menu.asi")

def name_of(g, t):
    try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
    except OSError: return None

def outfit(g, t):
    r = g.remote.call(g.p.u32(g.p.u32(t) + 0x508), (), this=t)
    return g.p.cstr(r, 80) if r else None

def dress(g, name):
    h = g.hero(); fn = g.p.u32(g.p.u32(h) + 0x504)
    path = g.p.modules()["hitmandlc.dlc"] + (DRESS_PATH - 0x0fcc0000)
    nm = g.remote.alloc(name.encode() + b"\0")
    code = (b"\x68" + struct.pack("<I", path) + b"\x68" + struct.pack("<I", nm) + b"\xb9" + struct.pack("<I", h)
            + b"\xb8" + struct.pack("<I", fn) + b"\xff\xd0" + b"\xc2\x04\x00")
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)

def spot(gp, d):
    """d cm in front of the guard (now at gp): away from test_escort's spot, at 47's height there."""
    vx, vz = gp[0] - SPOT[0], gp[2] - SPOT[2]; l = math.hypot(vx, vz)     # (he faces away from the spot)
    return (gp[0] + vx / l * d, SPOT[1], gp[2] + vz / l * d)

def stems(name):
    """The outfit 47 takes from an NPC: its name cut at '#' or '_' (suspicion.rs peer())."""
    out = []
    for c in "#_":
        x = name.split(c)[0]
        if x and x not in out: out.append(x)
    return out

def run(case):
    path, rel = headless.private_level("C1_HongKong")
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
    asi = None if STOCK else plugin_dir(case)
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, plugins=[] if STOCK else [asi])
        try:
            if STOCK: print("  %s: no plugin   <- FAIL" % case); return False
            sus = sym(g, asi, "c47menu_sus")
            rd = lambda: struct.unpack("<16I", g.p.read(sus, 64))
            g.advance(3.0)
            chars = {name_of(g, t): t for t in g.characters()}
            guard = chars.get(GUARD)
            if not guard: print("  %s: no %s   <- FAIL" % (case, GUARD)); return False
            his = outfit(g, guard); cands = stems(his)
            if case == "other":
                mine = set(cands)
                others = [outfit(g, t) for n, t in chars.items() if n and t != guard and t != g.hero()]
                cands = [x for o in others if o and o not in ("Hero", "Hitman") for x in stems(o)
                         if x not in mine and not any(his.startswith(x + c) for c in "#_")][:6]
                cands = ["AsianWaiter_Green"] + cands                # (test_saves_poison_dinner's waiter suit)
            worn = want = None
            for want in cands:
                dress(g, want); g.advance(0.5); worn = outfit(g, g.hero())
                if worn == want: break
            if not cands or worn != want: print("  %s: no outfit took (%s)   <- FAIL" % (case, cands)); return False
            gp = g.char_pos(guard)
            place(g, spot(gp, DIST[case])); g.step(1)
            print("  guard at %s, 47 put at %s" % (tuple(round(v) for v in gp), tuple(round(v) for v in g.hero_pos())))
            t0 = g.time(); first = full = seen = None; top = 0.0; s = rd(); base = s[0]
            limit = {"d1": 14.0, "d15": 16.0, "d3": 8.0, "other": 6.0}[case]
            g.capture_log(); g.take_log(); rec = bad = None
            while g.time() - t0 < limit and not (full is not None and (rec is not None or g.time() - t0 > full + 6.0)):
                g.advance(0.1); t = g.time() - t0; s = rd()
                for l in g.take_log():
                    if "RRRECOG attack" in l and rec is None: rec = t
                    if "OV bad guy detected" in l and bad is None: bad = t
                top = max(top, s[4] / 1000.0)
                if seen is None and s[0] > base: seen = t                   # the guard's first sight (the hook)
                if first is None and (s[1] > 0 or s[3] > 0): first = t
                if full is None and s[3] > 0: full = t
            reason = struct.unpack("<8i", g.p.read(sym(g, asi, "c47menu_meter"), 32))[3]
            hp = g.hero_pos(); gp = g.char_pos(guard)
            d = math.sqrt(sum((a - b) ** 2 for a, b in zip(hp, gp))) / 100.0
            if full is not None: full -= seen                                  # timed from his first sight
            if rec is not None and seen is not None: rec -= seen
            print("  %s: guard wears %s, 47 wears %s, %.2f m; first sight %s s; first rise %s s, full %s s after it, rate %.3f/s (1.0/d = %.3f), "
                  "top %.2f, reason %d; recognised (guard attacks) %s s, any attack %s" % (case, his, worn, d, None if seen is None else "%.2f" % seen, None if first is None else "%.2f" % first,
                  None if full is None else "%.2f" % full, s[7] / 1000.0, 1.0 / max(d, 0.3), top, reason,
                  None if rec is None else "%.2f" % rec, None if bad is None else "%.2f" % (bad - (seen or 0))))
            if worn != want: print("   <- FAIL: the dress didn't take"); return False
            if case == "d1": good = full is not None and 1.1 <= full <= 1.8 and reason == 5
            elif case == "d15": good = full is not None and 1.6 <= full <= 2.5 and reason == 5
            else: good = full is None and top == 0.0 and rec is None and bad is None
            if case in ("d1", "d15") and good: good = rec is not None and rec - full <= 2.0     # 47 is recognised: the guard attacks, not just a full meter
            if good and case in ("d1", "d15"): good = abs(s[7] / 1000.0 - 1.0 / d) < 0.05 * 1.0 / d
            print("   " + ("ok" if good else "<- FAIL")); return good
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)

if __name__ == "__main__":
    ok = all([run(c) for c in CASES])
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)
