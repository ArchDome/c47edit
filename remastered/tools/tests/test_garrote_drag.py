"""Automated headless test: a strangled body goes straight into 47's hands (feature garrote_drag, rr_garrote_drag).

Private C1_4 copy:
  - 47 starts on the HQ stairs landing next to the Red Dragon guard posted there (RedDragonMemberTriadHQStairsUp);
    "invisible 1" so nobody reacts to him.
  - Test-only edit of that guard's script: 3 s after load he "is strangled" (iRRStrangled = 1, then Killed ->
    Dead like the end of Strangulated()). The real strangle needs the fibre wire selected and a sneak-up, which
    headless input can't aim yet; everything after the strangle animation is the same code path.
  - being.sdl with the garrote_drag patch, plus a test-only check 1 s after the drag request:
    "RRDRAGGING <0|1>" = TrackLinkObj.IsDraggingBody(iRefHitman).
Pass = RRDRAG printed and 47 is dragging. Saves test-results/garrote_drag.png.
(Without the strangle animation the test victim dies standing up, so the picture shows 47 in the drag pose next to
an upright body; in a real strangle the body is on the floor when the drag starts.)
"""
import os, re, subprocess, sys, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, testcopy, rr_garrote_drag

REL = "C1_HongKong/C1_4.zip"
DONOR = "RedDragonMemberTriadHQStairsUp"
GUARD = "Scripts/C1_HongKong/C1_4_TriadLeaderGuard.sdl"
STATE = """	// TEST ONLY: strangled 3 s after load (same path as the end of Strangulated())
	state RRTestStrangled()
	{
		sleep(3.0);
		iDead = 1;
		iHitPoints = -1;
		tLastHit.iDamage = -1;
		TrackLinkObj.Die();
		iRRStrangled = 1;
		OnPreKilled();
		switchAbsDerivedState(Killed);
	}

"""
CHECK = """
			sleep(1.0);
			if (TrackLinkObj.IsDraggingBody(iRefHitman)) { System.print("RRDRAGGING 1"); } else { System.print("RRDRAGGING 0"); }"""

def end_of_block(t, start):
    i = t.index("{", start); depth = 0
    for j in range(i, len(t)):
        if t[j] == "{": depth += 1
        elif t[j] == "}":
            depth -= 1
            if depth == 0: return j
    raise ValueError("unbalanced")

def build(path):
    import shutil, numpy as np, c47spk as S
    shutil.copy2(os.path.join(headless.GAME, REL), path)
    lv = S.Level(path); W = testcopy.world_positions(lv)
    landing = W[[x for x in lv.objects if x.name == "StairRepo_03"][0].id][3, :3]      # top of the HQ stairs
    testcopy.place_hero(path, landing + np.array([0, 20.0, 0]))
    z = zipfile.ZipFile(path)
    t = z.read(GUARD).decode("latin-1"); nl = "\r\n" if "\r\n" in t else "\n"
    c = t.index("constructor()"); e = end_of_block(t, c)
    t = t[:e] + '\tif (szNameThis.contains("%s")) {%s\t\t\tsetStartState(RRTestStrangled);%s\t\t}%s\t' % (DONOR, nl, nl, nl) + t[e:]
    hs = list(re.finditer(r"\n\t[Hh]andle[Ee]vent\s*\(\s*[Ii]n[Ee]vent\s+ev\s*\)", t))
    i = hs[-1].start() + 1; t = t[:i] + STATE.replace("\n", nl) + t[i:]
    being = [n for n in z.namelist() if n.replace("\\", "/").lower().endswith("std/being.sdl")][0]
    b = z.read(being).decode("latin-1"); z.close()
    if "iRRStrangled" not in b: b = rr_garrote_drag.patch_being(b)
    nlb = "\r\n" if "\r\n" in b else "\n"
    m = re.search(r'GeomObj\.SendCommand_i\(iRefHitman, "DragdeadBody", tmp\);', b)
    b = b[:m.end()] + CHECK.replace("\n", nlb) + b[m.end():]
    # every script includes being.sdl: drop the whole precompiled table so all compile from source
    testcopy.make(path, path, drop=("",), scripts={GUARD: t.encode("latin-1"), being: b.encode("latin-1")})

def main():
    path, rel = headless.cached_level("C1_HongKong", build, key=("garrote_drag", STATE, CHECK),
        depends=[os.path.join(headless.GAME, REL), os.path.join(TOOLS, "rr_garrote_drag.py"),
                 os.path.join(TOOLS, "re", "testcopy.py"), os.path.join(TOOLS, "c47spk.py")])
    lines = []; ok = False
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1"], timeout=120, lock=True)
        try:
            g.capture_log()
            for _ in range(30):                                   # up to 15 s of game time
                g.advance(0.5)
                lines += [l for l in g.take_log() if "RRDRAG" in l or "rror" in l]
                if any("RRDRAGGING" in l for l in lines): break
            # 47 can still walk while dragging (position read straight from memory, headless.hero_pos)
            import numpy as np
            h0 = np.array(g.hero_pos()); g.hold("back", 2.0); g.advance(0.3); h1 = np.array(g.hero_pos())
            # screenshot AFTER the walk: a lockstep shot runs frames with dt = 0, and those mid-drag-animation (with
            # capture_log's debug-options flag on) crash the engine's pool allocator (system.dll 0ffc767e) on the
            # next real frames - a harness artifact, 4/4 vs 0/4 (scratch/garrote_crash.py, 2026-11-30)
            g.shot(os.path.join(TOOLS, "test-results", "garrote_drag.png"))
            moved = float(np.linalg.norm((h1 - h0)[[0, 2]]))
            print("47 moved %.0f cm backwards while dragging" % moved)
        finally:
            g.close()
        for l in lines: print(l)
        ok = any("RRDRAG " in l for l in lines) and any("RRDRAGGING 1" in l for l in lines) and moved > 20
        print("PASS" if ok else "FAIL")
    finally:
        if os.path.exists(path): os.remove(path)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
