"""Automated test: jungle spotting range (c47menu spotting.rs [Spotting] JungleLevels / JungleFarCm; Q32,
tasks/notes/sw-jungle.md).

Owner, playtest 041: "Jungle detection ranges too long" (12:19, C4_1). Cause: with Suspicion=1 and [Spotting] on, a
soldier's meter fills along the 2..30 m curve wherever the ENGINE says he sees 47 - and the engine's sight is
Guard.sdl SetVisRange (30 m relaxed, 35-50 m alert), with no fog or foliage in it. In the jungle suit (hostile in
C4_1) or with a gun out, a soldier 25-30 m away filled in 5-6 s (stock, Suspicion off: he attacks the frame he sees
47, the same 30 m). C4_1's fog ends at 18.75 m at most (ZENVIRONMENT FarRange, bonus-jungle.md), so the player can't
see him there. The fix: in JungleLevels (C4_1) the meter only fills within JungleFarCm (2000), with the curve squeezed
into it (its 30 m point at 20 m); farther out the record is held with no rise.

Live (headless, muted, god 1; the TEST install's C4_1; one game per case; the detection_rig as test_detection_warning):
  47 in his jungle suit, nothing in hand, is put D cm in front of a Colombian soldier (his view direction, facing him)
  and stands still (the test's ini: StillPercent=PeripheryPercent=100). A soldier who never looks at him there in 6 s
  (no held record, no rise: foliage / terrain) is skipped for the next (up to 30). Judged per case:
    d1200: spotted; fill time (less sight gaps over 0.35 s) within 25 % of the jungle curve at the measured distance
           (= the 30 m curve at distance x 1.5, jungle_secs below; at 1200 cm the old curve filled about a third sooner);
    d1900: spotted (the edge of the jungle sight still counts);
    d2500: the engine sees him (held records, c47menu_spot[17] rising - so this is the range cap and not the trees)
           for 10 s, no soldier nearer than 20 m all that time (else the next one), and the meter never rises, no attack. Before: full in ~4.8 s and he attacks.
  Prints the spotting distance per case: "spotted at <cm>" or "not spotted (seen N frames)".
`--stock`: JungleFarCm=0 (the build before the fix: the 30 m curve everywhere) - expected FAIL (d2500 fills).
`--engine`: [Spotting] Enabled=0 (the old gates: stock instant reaction) - prints the stock numbers; expected FAIL.
"""
import math, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import detection_rig as R

STOCK = "--stock" in sys.argv
ENGINE = "--engine" in sys.argv
CASES = [int(a[1:]) for a in sys.argv[1:] if re.fullmatch(r"d\d+", a)] or [1200, 1900, 2500]
MUTATE = [("const", "STOCK", True)]          # tests/mutate.py: JungleFarCm=0 = the build before the fix
FAR = 2000                                   # JungleFarCm (build_mod.py [Spotting])
GUARDS = ("ColumbianSoldier", "ColumbianOfficer", "Patrol_")
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def jungle_secs(d):
    """spotting.rs sp_secs_here() in a jungle level: the curve squeezed into JungleFarCm; None = beyond it."""
    if d > FAR: return None
    if d <= R.INSTANT_CM: return 0.0
    return R.curve_secs(d * 3000.0 / FAR)

def static():
    check("jungle curve", jungle_secs(2500) is None and abs(jungle_secs(2000) - 6.0) < 1e-6 and abs(jungle_secs(1000) - 2.65) < 1e-6,
          "%s" % [jungle_secs(d) and round(jungle_secs(d), 2) for d in (500, 1000, 1200, 1900, 2000, 2500)])
    src = open(os.path.join(TOOLS, "build_mod.py"), encoding="utf-8").read()
    check("build_mod writes JungleLevels=C4_1 / JungleFarCm=%d" % FAR, '"JungleLevels=C4_1\\n"' in src and ('"JungleFarCm=%d\\n"' % FAR) in src)

def run(d):
    # Level=C4_1: the headless game loads the level zip without pushing its scene (the real game's C4_1 scene names it)
    sp = {"Enabled": 0 if ENGINE else 1, "StillPercent": 100, "PeripheryPercent": 100, "JungleFarCm": 0 if STOCK else FAR, "Level": "C4_1"}
    rig = R.Rig(R.C4_1, "jrange_%d%s" % (d, "_stock" if STOCK else "_engine" if ENGINE else ""), sp)
    g = rig.g
    res = None
    try:
        g.advance(3.0); g.press("esc"); g.advance(3.0); g._hero = 0
        suit = R.outfit(g, g.hero())
        cands = [t for t in g.characters() if t != g.hero() and (R.name_of(g, t) or "").startswith(GUARDS)
                 and "Heli" not in R.state(g, t) and not g.p.read(t + 0x76e, 1)[0]]
        if suit != "Jungle" or not cands:
            check("d%d: 47 in the jungle suit + soldiers found" % d, False, "%r" % suit); return None
        sp0 = rig.spot()
        print("  jungle sight on: %d, level %r" % (sp0[16], sp0[18].to_bytes(4, "little").rstrip(b"\0").decode("latin-1")))
        if not STOCK and not ENGINE: check("d%d: the plugin knows this is a jungle level (c47menu_spot[16])" % d, sp0[16] == 1)
        g.capture_log(); g.take_log()
        watch = 10.0 if d > FAR else max(8.0, 3 * (jungle_secs(d) or 1) + 3)
        cands.sort(key=lambda t: "WalkTo" in R.state(g, t))         # those who stand first: a patrol walks on and loses him
        for A in cands[:30]:
            gp = g.char_pos(A); fx, fz = R.view_dir(g, A)
            pos = (gp[0] + fx * d, gp[1] + 150.0, gp[2] + fz * d)
            if any(R.hdist(g.char_pos(o), pos) < d - 50 for o in cands if o != A): continue   # someone else nearer
            b_sus, b_sp = rig.sus(), rig.spot()
            R.place(g, pos, math.degrees(math.atan2(-fz, -fx))); t0 = g.time()
            first = full = attack = None; gap0 = gap = 0; dist = []; seen = 0; last_held = (b_sus[1], 0.0); lost = False; near = None
            while g.time() - t0 < watch and attack is None:
                g.step(1); t = g.time() - t0
                s, p = rig.sus(), rig.spot()
                if d > FAR:                                     # a patrol walked up to 47 (12-24: to 17 m): no longer this case
                    near = min(math.dist(g.char_pos(o), g.hero_pos()) for o in cands + ([s[5]] if s[4] > 0 and s[5] else []))
                    if near <= FAR + 20: break
                seen = (s[1] - b_sus[1]) + (p[17] - b_sp[17]) + (s[3] - b_sus[3])
                if first is None and s[4] > 0: first = t; gap0 = s[15]
                if full is None and first is not None: gap = (s[15] - gap0) / 1000.0
                if full is None and s[3] > b_sus[3]: full = t
                if s[1] != last_held[0]: last_held = (s[1], t)
                if d <= FAR and first is not None and full is None and t - last_held[1] > 1.0: lost = True; break
                for l in g.take_log():
                    if attack is None and ("RRJUNGLE attack" in l or "OV bad guy detected" in l): attack = t
                if first is not None and full is None and s[8]: dist.append(s[8])
                if seen == 0 and t > 6.0: break                 # he never looks at this spot: the next soldier
            # d1200 / d1900: every record sent was one past JungleFarCm (each counts in [1] and [17]) = another soldier farther
            # off saw 47, or he slid down a slope past 20 m; the one in front never looked (12-24: 5 records, no rise)
            far = p[17] - b_sp[17]
            only_far = not STOCK and not ENGINE and d <= FAR and first is None and full is None and attack is None and seen and seen == 2 * far
            if near is not None and near <= FAR + 20:
                print("  %s: a soldier came within %.0f cm after %.1f s, next" % (R.name_of(g, A), near, g.time() - t0))
                R.place(g, (gp[0], gp[1] + 3000, gp[2])); g.advance(1.0); continue
            if lost or seen == 0 or only_far:
                print("  %s: %s, next" % (R.name_of(g, A), "lost sight half way" if lost else "never looked" if seen == 0 else
                      "only seen from past %d cm (%d records; he himself is %.0f cm away)" % (FAR, far, math.dist(g.char_pos(A), g.hero_pos()))))
                R.place(g, (gp[0], gp[1] + 3000, gp[2])); g.advance(1.0); continue
            md = sum(dist) / len(dist) if dist else float(d)
            fill = None if (first is None or full is None) else full - first - gap
            res = dict(d=d, who=R.name_of(g, A), seen=seen, first=first, full=full, attack=attack, fill=fill, md=md)
            break
        f = lambda v: "-" if v is None else "%.2f" % v
        if res is None:
            check("d%d: a soldier who looks at 47 there" % d, False); return None
        spotted = res["full"] is not None or res["attack"] is not None
        print("d%-5d %s: %s; seen %d frames; first rise %s s, full %s s, attack %s s, fill %s s at %.0f cm"
              % (d, res["who"], "SPOTTED at %.0f cm" % res["md"] if spotted else "not spotted", res["seen"],
                 f(res["first"]), f(res["full"]), f(res["attack"]), f(res["fill"]), res["md"]))
        if d > FAR:
            check("d%d: seen but never spotted beyond JungleFarCm (no rise, no attack in %.0f s)" % (d, watch),
                  res["first"] is None and not spotted)
        else:
            check("d%d: spotted within JungleFarCm" % d, spotted)
            if d <= 1500 and spotted:
                exp = jungle_secs(res["md"])
                check("d%d: fill within 25 %% of the jungle curve" % d, res["fill"] is not None and abs(res["fill"] - exp) <= max(0.25 * exp, 0.1),
                      "%s vs %.2f" % (f(res["fill"]), exp))
        return res
    finally:
        rig.close()

if __name__ == "__main__":
    if not STOCK and not ENGINE: static()
    if "--static" not in sys.argv:
        for d in CASES: run(d)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
