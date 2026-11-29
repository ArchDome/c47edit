"""Test-only: C1_4 copy for testing Tzun with a REAL disguise.

- 47 starts at the top of the HQ stairs (Lee Hong's floor, y=700), two flights above Tzun's floor (y=100).
- The Red Dragon guard posted there (RedDragonMemberTriadHQStairsUp) drops dead 3 s after load
  (test-only edit of C1_4_TriadLeaderGuard.sdl), so 47 can take his clothes (E) and walk down into Tzun's patrol.
- Other guards whose post is near the HQ are sent away; Tzun patrols as normal.
Launch with --cmd "invisible 1" so nobody reacts before the clothes are on, then type "invisible 0" (and "god 1").
(The landing halfway down is overlooked from Tzun's floor: a body there gets found.)
Writes the TEST install's C1_4.zip (restore from build/release after).
"""
import sys, os, re, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "re"))
import c47spk as S, testcopy, zipfile

SRC = os.path.join(HERE, "..", "build", "release", "C1_HongKong", "C1_4.zip")
DST = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(HERE, "..", "build", "Hitman Codename 47 TEST", "C1_HongKong", "C1_4.zip")
GUARD = "Scripts/C1_HongKong/C1_4_TriadLeaderGuard.sdl"
DONOR = "RedDragonMemberTriadHQStairsUp"   # top of the HQ stairs, Lee Hong's floor
STATE = """	// TEST ONLY: the clothes donor drops dead
	state RRTestDie()
	{
		sleep(3.0);
		iHitPoints = 0;
		tLastHit.iDamage = 0;
		OnPreKilled();
		switchAbsDerivedState(Killed);
	}

"""

def end_of_block(t, start):
    """Index just after the closing brace of the block whose '{' is the first one at/after start."""
    i = t.index("{", start); depth = 0
    for j in range(i, len(t)):
        if t[j] == "{": depth += 1
        elif t[j] == "}":
            depth -= 1
            if depth == 0: return j
    raise ValueError("unbalanced")

def main():
    zi = zipfile.ZipFile(SRC); t = zi.read(GUARD).decode("latin-1"); nl = "\r\n" if "\r\n" in t else "\n"
    c = t.index("constructor()"); e = end_of_block(t, c)
    t = t[:e] + '\tif (szNameThis.contains("%s")) {%s\t\t\tsetStartState(RRTestDie);%s\t\t}%s\t' % (DONOR, nl, nl, nl) + t[e:]
    hs = list(re.finditer(r"\n\t[Hh]andle[Ee]vent\s*\(\s*[Ii]n[Ee]vent\s+ev\s*\)", t))
    i = hs[-1].start() + 1; t = t[:i] + STATE.replace("\n", nl) + t[i:]
    testcopy.make(SRC, DST, drop=["C1_4_TriadLeaderGuard.sdl"], scripts={GUARD: t.encode("latin-1")})

    lv = S.Level(DST); W = testcopy.world_positions(lv)
    far = [x for x in lv.objects if x.name == "CutSequence01Objects"][0]
    hq = W[[x for x in lv.objects if x.name == "PosHQ_Zun1"][0].id][3, :3]; moved = 0
    for o in lv.objects:
        if o.path[:1] != ["Characters"] or o.classname != "ZTRACKLNKOBJ": continue
        if o.path[-1] in ("ZunTheBodyguard", "TriadLeader", DONOR) or any(k in o.path[-1] for k in ("Ptrl", "Bsmt")): continue
        for en in o.dbl.entries:
            if en[0] == S.T_SCRIPT and len(en[2].entries) > 2:
                sd = en[2]; names = [d.split("=")[0].split()[-1] for d in sd.entries[1][2].split(";") if d.strip()]
                if "GuardPoint" in names and names.index("GuardPoint") + 2 < len(sd.entries):
                    ge = sd.entries[names.index("GuardPoint") + 2]; g = lv.byid.get(ge[2])
                    if g and np.linalg.norm(W[g.id][3, [0, 2]] - hq[[0, 2]]) < 3000:
                        ge[2] = far.id; lv.dirty.add(o); moved += 1
    tmp = DST + ".c.zip"; lv.save(tmp); os.replace(tmp, DST)
    landing = W[[x for x in lv.objects if x.name == "StairRepo_03"][0].id][3, :3]
    pos = landing + np.array([0, 20.0, 0]); testcopy.place_hero(DST, pos)
    print("guards sent away: %d, 47 on the landing at %s, donor %s" % (moved, np.round(pos), DONOR))

if __name__ == "__main__":
    main()
