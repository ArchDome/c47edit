"""Automated headless test: C1_4 Agent Smith runs off before disappearing (switch smith_escape, tools/rr_smith_escape.py).

Test copy of the built C1_4 (the escape patch applied here if the build has it off; `--stock` = original script): the
CIA agent's WaitForHitman state is replaced by "wait 2 s, freed, Leaving" (test only - skips the dialog and the free-him
cut sequence). His position is sampled every 0.25 s: the farthest he gets from his cell before the teleport to the
exit point (~-7100, 0, -1800, detected as a > 5 m jump) is the visible run. Fixed: up the far basement stairwell
(highest point above -100, the cell floor is -600), out of the front door onto the street, through the roadblock's
widest gap (while crossing x -4500..-4850 he stays >= 70 cm from every sawhorse's centre), to the end of the street
(x < -6700) and round the corner (z < -700 there), then RRSMITH gone; stock: he vanishes almost on the
spot (< 1.5 m). (2026-11-29: only to the top of the cell block stairs, 4.6 m; 2026-11-29 evening: to the basement
stairwell's door, 19.6 m; 2026-11-30: down the street.)
Playtest 004 (2026-11-30 evening) also: no stop on the way (>= 0.5 s under 40 cm/s once out of the cell block, except
the pause on the front steps and the final stop round the corner; the previous routing stopped 1.25 s at the basement
stairwell and 1.5 s at the T junction), at least one guard shoots at him (RRSMITH shoot <guard>), he still gets away
(invincible: "RRSMITH gone <his hit points>") and exactly one "Damn you!" (RRSAY .../Action/12G), within 6 s of him reaching the
front steps (RRSMITH out; playtest 007: it came only when he vanished).
Second game (calm, 2026-12-24): the patrolling body guards go through RRShootSmith at once (test copy, no Smith needed).
Back on patrol they must be calm (iStatus 0), and a man who had his gun away has it away again (MayHolsterWeapon 0: the level
keeps the gun in his hand, as in the original). UNFIX (--unfix): without the two lines at its end.
"""
import os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, rr_smith_escape
import numpy as np, shutil

CELL = np.array([1791.0, -602.0, 1993.0])
# the roadblock west of the restaurant (RoadSign+Lamp03..08, level data: pivot x, z of each ~1 m sawhorse)
CORNER = np.array(rr_smith_escape.CORNER[:3])
SAWHORSES = [(-4586, -493), (-4575, -314), (-4574, -182), (-4620, -91), (-4699, -2), (-4792, 205)]
OLD_WAIT = "\t\tTrackLinkObj.SetMovementControl( 0 );\n\t\t// WaitforEvent( CheckInsideEnter );\n\t\tSwitchState( DoNothing );"
FRESH = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")
PATCH = True   # False = the clean install's CIA agent script (no escape) judged by the FIXED verdict (--stock judges the stock
               # behaviour as a pass and refuses a build with smith_escape on, so it is no sabotage)
UNFIX = "--unfix" in sys.argv
MUTATE = [("const", "PATCH", False), ("const", "UNFIX", True)]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)
NEW_WAIT = "\t\tSleep(2.0);\n\t\tbFree = true;\n\t\tSwitchState( Leaving );"

def build(p, stock):
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), p)
    z = zipfile.ZipFile(p); t = z.read(rr_smith_escape.MEMBER).decode("latin-1"); z.close()
    nl = "\r\n" if "\r\n" in t else "\n"
    if stock:
        if "R&R: run through the basement" in t: raise SystemExit("--stock needs a build with smith_escape off")
    elif not PATCH:                                       # const sabotage: the clean script, no escape patch
        z = zipfile.ZipFile(os.path.join(FRESH, "C1_HongKong", "C1_4.zip"))
        t = z.read(rr_smith_escape.MEMBER).decode("latin-1"); z.close(); nl = "\r\n" if "\r\n" in t else "\n"
    elif rr_smith_escape.NEW.replace("\n", nl) not in t:  # build without (this version of) the patch: patch the clean source
        z = zipfile.ZipFile(os.path.join(TOOLS, "..", "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip"))
        t = rr_smith_escape.patch_text(z.read(rr_smith_escape.MEMBER).decode("latin-1")); z.close()
    assert t.count(OLD_WAIT.replace("\n", nl)) == 1
    t = t.replace(OLD_WAIT.replace("\n", nl), NEW_WAIT.replace("\n", nl))
    testcopy.make(p, p, drop=("",), scripts={rr_smith_escape.MEMBER: t.encode("latin-1")})

def calm():
    def make(p):
        src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"); z = zipfile.ZipFile(src); out = {}
        for n in z.namelist():
            b = n.replace("\\", "/").lower().rsplit("/", 1)[-1]
            if b not in ("c1_4_patrolbodyguard.sdl", "c1_4_alarmguard.sdl"): continue
            t = z.read(n).decode("latin-1"); nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
            if b == "c1_4_patrolbodyguard.sdl":
                a = "\tstate Patrol() {\n"; assert t.count(a) == 1
                t = t.replace(a, a + """\t\tif (iRRTestN < 2) {
\t\t\tif (iRRTestN == 0) { sleep(6.0); }
\t\t\tint iRRTestA = TrackLinkObj.IsObjectArmed(iRefThis);
\t\t\tSystem.print("RRTEST patrol " # iRefThis # " n " # iRRTestN # " status " # iStatus # " armed " # iRRTestA # " drawn " # WeaponDrawn # " may " # MayHolsterWeapon);
\t\t\tiRRTestN = iRRTestN + 1;
\t\t\tif (iRRTestN == 1) {
\t\t\t\tsleep(3.0);
\t\t\t\tswitchState(RRShootSmith);
\t\t\t}
\t\t}
""")
                a = "\tconstructor()"; assert t.count(a) == 1; t = t.replace(a, "\tint iRRTestN = 0;\n" + a)
            elif UNFIX:
                t, k = re.subn(r"(\t\t// as Alert\.StandDown does:[^\n]*\n[^\n]*\n)\t\tiStatus = 0;\n\t\tHolsterWeapon\(\);\n", r"\1", t); assert k == 1
            out[n] = t.replace("\n", nl).encode("latin-1")
        z.close(); assert len(out) == 2; testcopy.make(src, p, scripts=out)
    path, rel = headless.cached_level("C1_HongKong", make, key=("smith_calm", UNFIX),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), os.path.abspath(__file__)])
    log = []
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"])
        try:
            g.capture_log()
            for _ in range(50): g.advance(0.5); log += g.take_log()
        finally: g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    r = {}; shot = set()
    for l in log:
        m = re.search(r"RRTEST patrol (\d+) n (\d) status (\d+) armed (\d+) drawn (\d+) may (\d+)", l)
        if m: r.setdefault(m.group(1), {})[int(m.group(2))] = tuple(int(m.group(i)) for i in (3, 4, 5, 6))
        m = re.search(r"RRSMITH shoot (\d+)", l)
        if m: shot.add(m.group(1))
    # (status, IsObjectArmed, WeaponDrawn, MayHolsterWeapon). Most of these men are set up by the level with MayHolsterWeapon 0:
    # the original draws their gun in the constructor and HolsterWeapon() does nothing for them, so the gun in hand is right
    # there, and IsObjectArmed (it says 0 for 13 men with the gun drawn) judges nothing. The claim: calm, and his gun as before.
    men = {k: v for k, v in r.items() if 0 in v and 1 in v and k in shot}
    put = [k for k, v in men.items() if v[1][3]]
    busy = [k for k, v in men.items() if v[1][0] != 0]; gun = [k for k, v in men.items() if v[1][2] != v[0][2]]
    good = len(men) >= 10 and bool(put) and not busy and not gun and all(v[0][2] == (0 if v[0][3] else 1) for v in men.values())
    print("%s back on patrol after the shots at Smith: %d men, %d of them holster their gun; not calm: %s; gun not as before: %s; %s scripts"
          % ("ok  " if good else "FAIL", len(men), len(put), busy, gun, g.scripts))
    for k, v in r.items(): print("   %s before %s after %s%s" % (k, v.get(0), v.get(1), "" if k in shot else " (did not shoot)"))
    return good

def main():
    if UNFIX:                          # (Smith's own run does not touch the fix: not again)
        ok = calm(); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
    stock = "--stock" in sys.argv
    path, rel = headless.cached_level("C1_HongKong", lambda p: build(p, stock), key=("smith_escape", stock, PATCH, rr_smith_escape.NEW, rr_smith_escape.FUNC, OLD_WAIT),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), os.path.join(TOOLS, "rr_smith_escape.py")])
    ok = False
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"])
        try:
            g.capture_log(); g.advance(1.0)
            agent = min(g.characters(), key=lambda c: np.linalg.norm(np.array(g.char_pos(c)) - CELL))
            far = 0.0; top = -1e9; gone = None; log = []; start = np.array(g.char_pos(agent)); last = start
            west = 1e9; gap_z = []; outside = False; corner = False; track = []
            for k in range(240 * 4):
                g.advance(0.25)
                p = np.array(g.char_pos(agent))
                if np.linalg.norm((p - last)[[0, 2]]) > 500: gone = k * 0.25; break       # teleported to the exit point
                track.append((k * 0.25, p, float(np.linalg.norm((p - last)[[0, 2]]))))
                last = p
                far = max(far, float(np.linalg.norm((p - start)[[0, 2]]))); top = max(top, float(p[1]))
                if p[2] < 600 and p[0] < 0: outside = True                     # on the street in front of the restaurant
                if -4850 < p[0] < -4500:                                        # crossing the roadblock: clearance
                    gap_z.append(min(np.hypot(p[0] - sx, p[2] - sz) for sx, sz in SAWHORSES))
                west = min(west, float(p[0]))
                if p[0] < -6700 and p[2] < -700: corner = True                 # round the corner at the end of the street
            g.advance(5.0)                                                       # the last shooter's line
            lines = g.take_log()
            log = [l for l in lines if "RRSMITH gone" in l]
            shooters = sorted(set(l.strip().split()[-1] for l in lines if "RRSMITH shoot" in l))
            shots = len([l for l in lines if "RRSMITH shoot" in l])
            hp_left = [l.strip().split()[-1] for l in log]                 # "RRSMITH gone <his hit points>"
            curse = [l.strip()[-45:] for l in lines if "RRSAY AllLevels/GuardsChinese/Action/12G" in l]
            # playtest 007: the curse comes as soon as he is out of the front door (RRSMITH out), not when he vanishes
            def _ts(key):
                for l in lines:
                    if key in l:
                        m = re.search(r"\[\s*([\d.]+)\]", l)
                        return float(m.group(1)) if m else None
            t_out, t_curse, t_gone = _ts("RRSMITH out"), _ts("Action/12G"), _ts("RRSMITH gone")
            curse_soon = t_out is not None and t_curse is not None and 0.0 <= t_curse - t_out <= 6.0 and (t_gone is None or t_curse <= t_gone)
            print("   out of the front door at %s s, curse at %s s, gone at %s s (curse within 6 s of out: %s)" % (t_out, t_curse, t_gone, curse_soon))
            # stops: >= 0.5 s at < 40 cm/s once he is out of the cell block (y > -100), except the pause on the front
            # steps and the quick stop at the end
            stops = []; run = []
            for t, p, d in track:
                slow = p[1] > -100 and d < 10.0 and np.hypot(p[0] + 750, p[2] - 300) > 300                        and np.hypot(p[0] - CORNER[0], p[2] - CORNER[2]) > 300
                if slow: run.append((t, p))
                else:
                    if len(run) >= 2: stops.append((run[0][0], len(run) * 0.25, [round(v) for v in run[0][1]]))
                    run = []
            if len(run) >= 2: stops.append((run[0][0], len(run) * 0.25, [round(v) for v in run[0][1]]))
            print("   stops on the way (t, s, where): %s; guards shooting at him: %d (%d times), his hit points at the "
                  "end %s (100000 at the start); curse after he is gone: %s" % (stops, len(shooters), shots, hp_left, curse))
            print("%s: ran up to %.0f cm from where he stood, highest y %.0f, out on the street %s, closest to a "
                  "roadblock sawhorse %s cm, farthest west x %.0f, round the corner %s, teleported away after %s s, RRSMITH gone: %s"
                  % ("stock" if stock else "fixed", far, top, outside, "%.0f" % min(gap_z) if gap_z else "-",
                     west, corner, gone, bool(log)))
            ok = (far < 150 and gone is not None) if stock else (
                far >= 1500 and top > -100 and outside and gap_z and min(gap_z) >= 70 and west < -6700 and corner
                and gone is not None and bool(log) and not stops and shooters and len(curse) == 1 and curse_soon)
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    if not stock and PATCH: ok = calm() and ok
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
