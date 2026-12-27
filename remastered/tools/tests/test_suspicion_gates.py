"""Automated headless test: suspicion range gates (suspicion.rs rate(), tasks/notes/suspicion-port-plan.md step 2,
Blood Money's model): a gun out within [Detection] WeaponCm (Normal 500 cm) = spotted at once; beyond it the gun is no
reason at all (before: x2.5 at any range).

C1_4 as test_suspicion: 47 (giveall, a pistol drawn with quick key 2) is put on test_escort's spot in the VIP
corridor's NoGo box, 1.5 m from RedDragonMember_sf_vip_Corr01Elevator (trespass zone). Normal, lockstep.
  near   default gates (1.5 m < 5 m): the meter is full within 0.4 s of its first rise, reason 2 (weapon).
  gated  [Detection] Enabled=1 WeaponCm=100, [Spotting] Enabled=0 (the old gates; spotting.rs fills a gun-out meter
         along its curve instead) (1.5 m > 1 m): the gun counts as nothing - the rise rate is the unarmed
         standing-in-a-trespass-zone rate 0.300/s (base 0.5 x still 0.6), reason 1 (zone), not full within 1 s.
  body   no gun; another NPC killed (ragdoll + Being.SleepForEver) and his body put 1 m from 47's spot, away from
         the guard: 47 seen beside a body (BodyCm 300) = full within 0.4 s of the first rise, reason 3 (body).
`--stock`: no plugin (expected FAIL).
"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
from test_suspicion import GUARD, SPOT, place, sym
import test_saves_ragdoll as rgt
import test_saves_drag as sd

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
if os.environ.get("C47_SUS_ASI"): ASI = os.environ["C47_SUS_ASI"]       # a private build under test
STOCK = "--stock" in sys.argv     # (its --stock exits FAIL before any check: red by construction, not a proof - lesson 24)
# tests/mutate.py: lib.rs:494 Suspicion=0 (no meter at all); [Detection] WeaponCm=100000 = a gun counts at any range (the
# old behaviour) - only read with [Detection] Enabled=1 (detection.rs dtn_init), i.e. in the "gated" case, which goes red
MUTATE = [("ini", "c47menu", "Menu", "Suspicion", "0"), ("ini", "c47menu", "Detection", "WeaponCm", "100000")]
CASES =[a for a in sys.argv[1:] if a in ("near", "gated", "body")] or ["near", "gated", "body"]
headless.Game.KEYS.setdefault("two", (0x32, 0x03))

def plugin_dir(case):
    d = os.path.join(TOOLS, "test-results", "suspicion_gates_%s" % case); os.makedirs(d, exist_ok=True)
    shutil.copy2(ASI, d)
    with open(os.path.join(d, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nSuspicion=1\nDifficulty=1\nDifficultyFromProfile=0\nQuickItems=1\nQuickTake=1\n"
                "Quick2Key=50\nQuick2=GunBeretta92*,GunHardBaller,-GunSawnOff*,Gun*\n"
                + ("[Detection]\nEnabled=1\nWeaponCm=100\n[Spotting]\nEnabled=0\n" if case == "gated" else ""))
    return os.path.join(d, "c47menu.asi")

def name_of(g, t):
    try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
    except OSError: return None

def put_body(g):
    """Kill the living NPC nearest 47's spot (not the guard) and lay him 1 m past the spot, away from the guard."""
    gp = next((g.char_pos(t) for t in g.characters() if name_of(g, t) == GUARD), None)
    if gp is None: return False
    cands = [t for t in g.characters() if t != g.hero() and name_of(g, t) not in (None, GUARD) and not g.p.read(t + 0x76e, 1)[0]]
    if not cands: return False
    t = min(cands, key=lambda u: sum((a - b) ** 2 for a, b in zip(g.char_pos(u), SPOT)))
    vx, vz = SPOT[0] - gp[0], SPOT[2] - gp[2]; l = (vx * vx + vz * vz) ** 0.5
    spot = (SPOT[0] + vx / l * 100.0, SPOT[1], SPOT[2] + vz / l * 100.0)
    bm = g.remote.alloc(g.p.read(g.hero() + 0x8c4, 36) + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *spot) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(t) + 0x5a0), (bm, bp), this=t); g.advance(0.3)
    rgt.ragdoll_kill(g, t, (0.0, 0.0, 0.0)); sd.set_state(g, t, "Being.SleepForEver"); g.advance(1.0)
    bp = g.char_pos(t); dead = g.p.read(t + 0x76e, 1)[0]
    print("  body: %s dead %d at %s (%.0f cm from the spot)" % (name_of(g, t), dead, tuple(round(v) for v in bp),
          sum((a - b) ** 2 for a, b in zip(bp, SPOT)) ** 0.5))
    return dead == 1

def run(case):
    path, rel = headless.private_level("C1_HongKong")
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
    asi = None if STOCK else plugin_dir(case)
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "giveall"], lock=True, plugins=[] if STOCK else [asi])
        try:
            if STOCK: print("  %s: no plugin   <- FAIL" % case); return False
            sus = sym(g, asi, "c47menu_sus")
            rd = lambda n: struct.unpack("<%dI" % n, g.p.read(sus, 4 * n))
            g.advance(3.0)
            if case == "body":
                sd.ASI = asi; held = 1
                if not put_body(g): print("   <- FAIL: no body"); return False
            else:
              for _ in range(6):                                   # draw the pistol (quick key 2)
                g.press("two"); g.advance(1.0)
                if g.plugin_call(asi, "c47menu_throw_held"): break
              held = g.plugin_call(asi, "c47menu_throw_held")
            place(g, SPOT); t0 = g.time(); first = full = None; s = rd(16)
            while g.time() - t0 < 4.0 and full is None:
                g.advance(0.1); t = g.time() - t0; s = rd(16)
                if first is None and (s[1] > 0 or s[3] > 0): first = t
                if full is None and s[3] > 0: full = t
            reason = struct.unpack("<8i", g.p.read(sym(g, asi, "c47menu_meter"), 32))[3]
            print("  %s: pistol in hand %#x; first rise %s s, full %s s, rate %.3f/s, reason %d, gate flag %d" % (
                case, held, None if first is None else "%.2f" % first, None if full is None else "%.2f" % full,
                s[7] / 1000.0, reason, s[13]))
            if not held: print("   <- FAIL: no pistol drawn"); return False
            if case == "body": good = first is not None and full is not None and full - first <= 0.4 and reason == 3
            elif case == "near": good = first is not None and full is not None and full - first <= 0.4 and reason == 2
            else: good = first is not None and (full is None or full - first > 1.0) and abs(s[7] / 1000.0 - 0.3) < 0.01 and reason == 1
            print("   " + ("ok" if good else "<- FAIL")); return good
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)

if __name__ == "__main__":
    ok = all([run(c) for c in CASES])
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)
