"""Remastered and Restored: C1_4 - Tzun walks to Lee Hong's dinner table without cutting through a pillar
(switch `dinner_paths`).

Restaurant1 (Lee Hong's dining room) has six square wooden poles, 50 x 50 cm (WoodPole_04 / 15-19, level data: mesh
x/z -25..25). The level's pathfinder works on a grid baked in the editor (Pathfinder.PathInfo, 25 cm cells; the
PathObstacleRest1-6 boxes only mattered when it was baked) and then straightens the path (NumStraightIters 10); the
straight lines treat a character as a point, so a path may graze a pole's corner with half the body inside it.
Measured (tools/scratch/pillar_probe.py --dinner: dinner started by the herbalist's GoToDinner after 3 s, every
character sampled 5x a second): Tzun's walk from his spawn point in the garden (PosSpawnZun, -2172, 6776) through the
Restaurant1 door to his chair passes 39 cm from WoodPole_04's centre (-1325, 5625) - 14 cm inside the pole for a
~25 cm body radius. That is the "guard walking inside a pillar by Lee Hong's table" (playtest 003).
Now he walks two points first (VIA: inside the door, then past the pole on its south side), then on to
his chair as before. He goes on once within 1 m of the point, or after 40 s (a blocked path can't keep him
from dinner). Lee Hong's own walk keeps >= 80 cm from every pole (same probe) and is left alone.
"""
MEMBER = "Scripts/C1_HongKong/C1_4_Zun.sdl"

# game units (cm), Y up. Measured track (tests/test_dinner_paths.py --track): he comes in through the garden balcony
# door (-1750, 5500); from there the pathfinder swings north and straight through WoodPole_04 (the baked grid does
# not block it) to reach his chair from the north (-1137, 5548) -> seat (-1110, 5428). So: in from the door (1),
# then east along z ~5500-5560, >= 1 m south of the pole's centre (2), then the chair as before.
VIA = [(-1480.0, 100.0, 5480.0),          # 1: inside the door, west of the poles
       (-1300.0, 100.0, 5480.0),          # 2: 1.45 m south of WoodPole_04's centre, 3 m north of WoodPole_18's
       (-1180.0, 100.0, 5560.0)]          # 3: past the pole, north of the chair

OLD = "\t\tWaitForNifEvent( OBS_PATHFINISHED, TrackLinkObj.WalkToRefLocation(refPosZun) );\n"

STATE_HEAD = "\tstate WalkToDinner()\n\t{\n"
# GSC: declarations at the top of the block; this script defines its states before its functions (one-pass compiler,
# a helper function would come after its use), so the wait loop is written out in the state
DECL = "\t\tPosition pRRZ;\n\t\tfloat fRRZdx;\n\t\tfloat fRRZdz;\n\t\tfloat fRRZStart;\n"

def new_text():
    legs = "".join("""		TrackLinkObj.WalkToAbsolute(%(x).1f, %(y).1f, %(z).1f);
		fRRZStart = System.GetTime();
		fRRZdx = 1000.0;
		fRRZdz = 0.0;
		while (System.GetTime() - fRRZStart < 40.0 && fRRZdx * fRRZdx + fRRZdz * fRRZdz > 10000.0) {
			Sleep(0.2);
			pRRZ = TrackLinkObj.GetPosition();
			fRRZdx = pRRZ.fx - %(x).1f;
			fRRZdz = pRRZ.fz - %(z).1f;
		}
""" % dict(x=x, y=y, z=z) for (x, y, z) in VIA)
    return ("\t\t// R&R: round the pole by the restaurant door first (the straight path grazed WoodPole_04); on to the\n"
            "\t\t// chair once within 1 m of the point, or after 40 s\n" + legs + OLD)

def patch_text(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    assert t.count(OLD) == 1 and t.count(STATE_HEAD) == 1, "Zun's WalkToDinner not as expected"
    t = t.replace(OLD, new_text()).replace(STATE_HEAD, STATE_HEAD + DECL)
    return t.replace("\n", nl)

def patch(read):
    """read(zip member) -> bytes. Returns {member: bytes}."""
    return {MEMBER: patch_text(read(MEMBER).decode("latin-1")).encode("latin-1")}
