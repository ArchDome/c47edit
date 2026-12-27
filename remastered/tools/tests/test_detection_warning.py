"""Automated test: a warning before a guard attacks on sight (c47menu spotting.rs, [Spotting]; tasks/notes/detection-warning.md).

Owner 2026-12-17: "I should get some warning as I'm being detected with the suspicion meter, not just have it be instant."
Before: C4_1's soldiers (rr_jungle_hostile.py) attacked 47 in his jungle suit the frame they saw him - the meter had no
grounds for that outfit, so the stock ObjectVisible went through at once (same for a gun out beyond WeaponCm).

Static: tools/detection_rig.curve_secs (the test's copy of spotting.rs sp_secs) gives the [Spotting] points, and the
built scripts\\c47menu.ini (build/release) carries [Spotting] with the same curve.
Live (headless, muted, god 1; the TEST install's C4_1 - jungle_suit_hostile + hunt_ai built in; one game per case):
  47 in his jungle suit, nothing in his hands, is put D cm in front of a Colombian soldier (along his view
  direction, facing him) and stands still; not seen within 4 s (foliage and terrain hide many spots), the same in front
  of the next soldier (up to 10); one who loses sight of him half way (no rise for 1 s) counts as not seen. The watcher can be his partner: the curve is
  read at the plugin's own distance to the watcher (c47menu_sus[8], mean over the fill). With two soldiers in sight each
  fills his own meter; [8] is the TOP watcher's (the one the meter shows, c47menu_sus[5]) since 2026-12-21 - before, it
  was the last one checked: d200 in front of ColumbianSoldier_01 read his partner's 332 cm while he filled it at 2 m. The test's ini sets StillPercent=PeripheryPercent=100, so the expected time to fill is
  the curve itself. Judged:
    - the meter rises before the attack and the soldier's attack (log "RRJUNGLE attack" / "OV bad guy detected")
      comes only once the meter is full (not before full - 0.05 s);
    - full - first rise, less the time the engine didn't look at him (gaps over 0.35 s: c47menu_sus[15]), is within
      +-25 % of the curve at the measured distance (+-0.1 s for one sample).
  Cases: 200 / 1000 / 2000 cm (args: d200 d1000 d2000).
`--stock`: [Spotting] Enabled=0 (the old gates): he attacks with no meter at all - expected FAIL.
"""
import math, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import detection_rig as R

STOCK = "--stock" in sys.argv
CASES = [int(a[1:]) for a in sys.argv[1:] if re.fullmatch(r"d\d+", a)] or [200, 1000, 2000]
MUTATE = [("ini", "c47menu", "Spotting", "Enabled", "0")]   # the old gates: attack with no meter (= --stock)
GUARDS = ("ColumbianSoldier", "ColumbianOfficer")       # C4_1's soldiers, in the level's order
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def static():
    pts = {200: 0.3, 500: 0.9, 1000: 1.8, 2000: 3.5, 3000: 6.0}
    check("curve points", all(abs(R.curve_secs(d) - s) < 1e-6 for d, s in pts.items()) and R.curve_secs(100) == 0.0
          and abs(R.curve_secs(1500) - 2.65) < 1e-6, "%s" % [round(R.curve_secs(d), 2) for d in (100, 200, 350, 1500, 4000)])
    ini = os.path.join(C47, "build", "release", "scripts", "c47menu.ini")
    if os.path.exists(ini):
        t = open(ini, encoding="latin-1").read()
        sec = t.split("[Spotting]", 1)[1].split("\n[", 1)[0] if "[Spotting]" in t else ""
        want = ["Ms2m=300", "Ms5m=900", "Ms10m=1800", "Ms20m=3500", "Ms30m=6000", "InstantCm=150", "Enabled=1"]
        check("built c47menu.ini has [Spotting] with the curve", all(("\n" + w + "\n") in sec for w in want))

def run(d):
    sp = {"Enabled": 0 if STOCK else 1, "StillPercent": 100, "PeripheryPercent": 100}
    rig = R.Rig(R.C4_1, "warn_%d" % d, sp)
    g = rig.g
    try:
        g.advance(3.0); g.press("esc"); g.advance(3.0); g._hero = 0
        suit = R.outfit(g, g.hero())
        cands = [t for t in g.characters() if t != g.hero() and (R.name_of(g, t) or "").startswith(GUARDS)
                 and "Heli" not in R.state(g, t)]
        if suit != "Jungle" or not cands:
            check("d%d: 47 in the jungle suit + soldiers found" % d, False, "%r" % suit); return
        g.capture_log(); g.take_log()
        first = full = attack = None; dist = []; tops = set(); expect = R.curve_secs(d)
        for A in cands[:10]:                    # the first who sees him there (foliage / terrain hide 47 from many spots)
            gp = g.char_pos(A); fx, fz = R.view_dir(g, A)
            pos = (gp[0] + fx * d, gp[1] + 150.0, gp[2] + fz * d)
            if any(R.hdist(g.char_pos(o), pos) < d - 50 for o in cands if o != A):
                continue                                   # his partner would be nearer to 47 than he is (paired guards face each other)
            base = rig.sus(); lost = False; gap0 = 0; gap = 0.0
            first = full = attack = None; dist = []; tops = set(); last_held = (base[1], 0.0)
            R.place(g, pos, math.degrees(math.atan2(-fz, -fx))); t0 = g.time()
            while g.time() - t0 < max(8.0, 3 * expect + 4) and attack is None:
                g.step(1); t = g.time() - t0
                s = rig.sus()
                if first is None and (s[1] > base[1] or s[4] > 0): first = t; gap0 = s[15]
                if full is None and first is not None: gap = (s[15] - gap0) / 1000.0   # time the engine didn't look (suspicion.rs [15])
                if first is None and t > 4.0: break                # not seen from here: the other guard
                if s[1] != last_held[0]: last_held = (s[1], t)
                if first is not None and full is None and t - last_held[1] > 1.0:
                    lost = True; break                             # he lost sight of 47 half way (foliage): the next one
                if full is None and s[3] > base[3]: full = t
                for l in g.take_log():
                    if attack is None and ("RRJUNGLE attack" in l or "OV bad guy detected" in l): attack = t
                if first is not None and full is None and s[8]:
                    dist.append(s[8])                   # the plugin's own distance to the top watcher (his partner may be the one)
                    if s[5]: tops.add(s[5])
            if lost:
                print("  %s lost sight of him half way, next" % R.name_of(g, A))
                R.place(g, (gp[0], gp[1] + 3000, gp[2])); g.advance(1.0); first = None; continue
            if first is not None:
                names = ["%s%s" % (R.name_of(g, o), "" if o == A else " (his partner)") for o in cands if o in tops]
                print("  in front of %s at %s; meter filled by %s" % (R.name_of(g, A), [round(v) for v in gp], names or "?")); break
        sp_ = rig.spot()
        md = sum(dist) / len(dist) if dist else float(d)
        expect = R.curve_secs(md)
        fill = None if (first is None or full is None) else full - first - gap      # minus sight gaps over 0.35 s (not counted by the meter)
        f = lambda v: "-" if v is None else "%.2f" % v
        print("d%-5d mean distance %.0f cm: first rise %s s, full %s s, attack %s s; fill %s s (sight gaps %.2f s taken off) vs curve %.2f s; rate %.3f/s, reason %d"
              % (d, md, f(first), f(full), f(attack), f(fill), gap, expect, sp_[9] / 1000.0, sp_[10]))
        check("d%d: the meter fills before he attacks" % d, first is not None and full is not None and attack is not None
              and attack >= full - 0.05)
        check("d%d: fill time within 25 %% of the curve" % d, fill is not None and abs(fill - expect) <= max(0.25 * expect, 0.1),
              "%s vs %.2f" % (f(fill), expect))
    finally:
        rig.close()

if __name__ == "__main__":
    if not STOCK: static()
    if "--static" not in sys.argv:
        for d in CASES: run(d)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
