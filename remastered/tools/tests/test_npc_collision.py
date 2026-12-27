"""Headless test: guards do not end up inside solid scenery (tasks/notes/npc-collision.md; features.ini `npc_collision`).

Owner (playtest 038): "anything 47 can't walk through, guards also can't walk through". Measures, in C1_4's restaurant
(Restaurant1: a row of three 50 x 50 cm wooden poles on z = 5625 at x = -1325 (WoodPole_04), -875 (17), -475 (15)):
  47    : NOT measured here (a hero moved into the restaurant by place_hero gets no input; see tasks/notes/npc-collision.md).
  guard : Zun (the C1_4 character whose script is patched here to walk the row; he is a normal Guard-class NPC) is
          spawned in the garden (refPosDinnerZun), walks to x -1500 and then along the row to x -300:
          1. pathfinder on  (WalkToAbsolute: the engine's baked grid + path straightening)
          2. pathfinder off (EnablePathFinder(0) + RunToAbsolute: a straight line, as the hunting AI's chase legs)
          3. pathfinder off, walking
For every run it samples the position 10x a second and reports the closest the character's CENTRE gets to a pole's
SURFACE (cm; a point inside the pole = 0 or negative, the clearance counts on a 25 cm body radius).

Result rule (fixed build, `--fixed`: c47menu.ini [Npc] Collide=1): every walking guard run keeps its centre >= 20 cm off the pole
surface (the run, B: centre never inside) and the guard still reaches the far end of the row (he slides round, he is not stuck for good) - the same
clearance 47 keeps. Stock (default): the guard centre ends up INSIDE a pole with the pathfinder off.
Then `held()` (review 12-24, findings 2-4), the same walk: the moment the plugin holds him at the first pole (within the 4 s after a
hold a jump counts as the engine's catch-up):
  a. leg B, 330 frames in which the game clock stands (as behind the pause menu; a level started like this one has none): he does not move
  b. then set to the other side of the pole by the call scripts and loads use (vfunc 0x5a0; it ends his leg): he stays there
  c. leg C, held at the same pole from the other side; the game clock jumps by > 1 s (as in a load), then he is set across by the
     engine's function behind that call (= not seen by the plugin's hook): he stays there
  d. 60 m up in one frame: a teleport, not a move to check at 750 places and to undo at the ceiling
     (the plugin before 12-24 has no sample counter, so d was never seen red; a, b and c fail with it)
And the walk itself at 165 frames a second takes as long as at 30 (B + C within 15 %).
Usage: test_npc_collision.py [--stock | --fixed] [--track] [--tele: 47 teleported to the row first] [--held: only held()] [--asi=other c47menu.asi]
Default = --fixed and held(). (Until 12-24 the default was the original game without the plugin, which can't fail: run_all checked nothing.)
"""
import os, sys, zipfile, shutil, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, struct
import numpy as np
PLUG = os.path.join(TOOLS, "test-results", "npc_plugins_%d" % os.getpid())      # per process: two runs at once
ASI_SRC = ([a[6:] for a in sys.argv if a.startswith("--asi=")] or [os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi")])[0]
NPC_INI = "[Npc]\nCollide=1\nNpcDrawnWhereHeld=1\nFarCm=1000000\n"      # (held guards drawn where they are; the default, 0, is 042's work: test_guard_drawn)

def plugin(extra=""):
    """c47menu.asi + an ini with only [Npc] Collide=1 (headless loads no scripts\\*.asi); returns the asi path."""
    os.makedirs(PLUG, exist_ok=True)
    asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(ASI_SRC, asi)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write(NPC_INI + extra)
    return asi

def export(g, asi, name):
    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
    return g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(name.encode() + b"\x00")))

def npc_dbg(g, asi):
    a = export(g, asi, "c47menu_npc")
    return struct.unpack("<16i", g.p.read(a, 64)) if a else None

def probe(g, asi, x, y, z, hx, hy, hz):
    f = export(g, asi, "c47menu_npc_probe")
    return g.remote.call(f, (g.remote.alloc(struct.pack("<6f", x, y, z, hx, hy, hz)),))

ZUN = "Scripts/C1_HongKong/C1_4_Zun.sdl"
POLES = [("WoodPole_04", -1325.0, 5625.0), ("WoodPole_17", -875.0, 5625.0), ("WoodPole_15", -475.0, 5625.0)]
HALF = 25.0
ROW_Z = 5625.0
WEST, EAST = -1500.0, -300.0
FLOOR_Y = 100.0                 # the restaurant floor (probe: the floor surface is at y 100; Zun's spawn spot is at y 10)
ZUN_HQ = np.array([-44.0, 100.0, 12231.0])

def leg(kind, x, label):
    """GSC for one leg: go to (x, y, ROW_Z) with `kind` (WalkToAbsolute / RunToAbsolute), up to 40 s or within 1 m."""
    return """		System.print("RRPH %(label)s");
		TrackLinkObj.%(kind)s(%(x).1f, fRRZy, %(z).1f);
		fRRZStart = System.GetTime();
		fRRZdx = 1000.0;
		fRRZdz = 0.0;
		while (System.GetTime() - fRRZStart < 40.0 && fRRZdx * fRRZdx + fRRZdz * fRRZdz > 10000.0) {
			Sleep(0.2);
			pRRZ = TrackLinkObj.GetPosition();
			fRRZdx = pRRZ.fx - %(x).1f;
			fRRZdz = pRRZ.fz - %(z).1f;
		}
""" % dict(kind=kind, x=x, z=ROW_Z, label=label)

def state_text():
    body = ("\tstate RRCol()\n\t{\n\t\tPosition pRRZ;\n\t\tfloat fRRZdx;\n\t\tfloat fRRZdz;\n\t\tfloat fRRZStart;\n\t\tfloat fRRZy;\n"
            "\t\tSleep(4.0);\n\t\tTrackLinkObj.SetAbsolutePosition( refPosDinnerZun );\n\t\tSleep(1.0);\n"
            "\t\tfRRZy = %.1f;\n" % FLOOR_Y
            + leg("WalkToAbsolute", WEST, "1 to west end") + leg("WalkToAbsolute", EAST, "A pf on walk east")
            + "\t\tTrackLinkObj.EnablePathFinder(0);\n"
            + leg("RunToAbsolute", WEST, "B pf off run west")
            + "\t\tSleep(3.0);\n"         # the engine ends the leg by its own clock (3 s) even while the guard is held at a pole or the
            # table at x -1100. Until 2026-12-24 his last 2 m were one jump of 194 cm past WoodPole_04 (measured with the old plugin,
            # scratch/npc_pole_old.py); now he has to run them, which takes about a second longer (walls-water-1224.md).
            + leg("WalkToAbsolute", EAST, "C pf off walk east")
            + "\t\tTrackLinkObj.EnablePathFinder(1);\n\t\tSystem.print(\"RRPH done\");\n\t\tSleep(100.0);\n\t}\n\n")
    return body

def build_zun(p):
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), p)
    z = zipfile.ZipFile(p); t = z.read(ZUN).decode("latin-1"); z.close()
    nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
    assert t.count("\t\tSetStartState( StartingPoint );") == 1
    t = t.replace("\t\tSetStartState( StartingPoint );", "\t\tSetStartState( StartingPoint );\n\t\tbRRCol = true;")
    t = t.replace("\tbool\tbAtHQ;", "\tbool\tbRRCol;\n\tbool\tbAtHQ;", 1)
    # StartingPoint ends in SwitchState( Nothing ): go to the test walk instead
    i = t.index("\tstate StartingPoint()"); j = t.index("SwitchState( Nothing );", i)
    t = t[:j] + "SwitchState( RRCol );" + t[j + len("SwitchState( Nothing );"):]
    i = t.index("\tstate Nothing()"); t = t[:i] + state_text() + t[i:]
    testcopy.make(p, p, drop=("",), scripts={ZUN: t.replace("\n", nl).encode("latin-1")})

def build_hero(p, y):
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), p)
    testcopy.make(p, p, drop=("",))
    testcopy.place_hero(p, (WEST, y + 20.0, ROW_Z))

def clearance(pos):
    """(cm from the point to the nearest pole's SURFACE, pole name); 0 when inside."""
    best = (1e9, None)
    for n, px, pz in POLES:
        dx, dz = abs(pos[0] - px) - HALF, abs(pos[2] - pz) - HALF
        d = math.hypot(max(dx, 0.0), max(dz, 0.0)) if (dx > 0 or dz > 0) else min(dx, dz)   # negative = how deep inside
        if d < best[0]: best = (d, n)
    return best

def place_hero_live(g, pos, deg=90.0):
    """Teleport the running hero (mirrored matrix rows (c,0,s) (0,1,0) (s,0,-c): the game's own are det -1)."""
    h = g.hero(); yaw = math.radians(deg - 180.0); c, s = math.cos(yaw), math.sin(yaw)
    m = struct.pack("<9f", c, 0, s, 0, 1, 0, s, 0, -c)
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=h)

def find_zun(g):
    """ZunTheBodyguard by name. (Nearest to his HQ spot was wrong with the plugin loaded, 2026-12-19: game time is
    already ~5 s at the first 0.3 s advance, so the patched script has moved him to the garden and the pick took
    RedDragonMemberTriadHQLobby3, who never moves - every phase then measured a standing guard.)"""
    name = lambda t: g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
    by = [c for c in g.characters() if name(c) == "ZunTheBodyguard"]
    return by[0] if by else min(g.characters(), key=lambda c: np.linalg.norm(np.array(g.char_pos(c)) - ZUN_HQ))

def run_zun(track, fixed=False, tele=False, fps=None):
    path, rel = headless.cached_level("C1_HongKong", build_zun, key=("npc_col_zun", state_text()),
                                      depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), os.path.abspath(__file__)])
    out = {}; floor_y = None
    try:
        asi = plugin() if fixed else None
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=[asi] if asi else [])
        try:
            if fps: g.p.write(g._vdt, struct.pack("<d", 1.0 / fps))
            g.capture_log(); g.advance(0.3)
            zun = find_zun(g)
            phase = None; t = 0.0; done = False
            while t < 160.0 and not done:
                if os.environ.get("NPCFINE") and phase and phase.startswith("B"):
                    for _ in range(3):
                        g.step(1); q = g.char_pos(zun); print("  F %.2f %s dbg %s" % (t, np.round(q), npc_dbg(g, asi)[:5]))
                else: g.advance(0.1)
                t += 0.1
                for l in g.take_log():
                    if "RRPH" in l:
                        phase = l.split("RRPH", 1)[1].strip()
                        if phase == "done": done = True
                        if asi and track: print("  [phase %s] npc dbg %s" % (phase, npc_dbg(g, asi)[:8]))
                        if tele and phase.startswith("A"):       # 47 teleported next to the row (owner/showcase case)
                            place_hero_live(g, (-900.0, FLOOR_Y + 20.0, ROW_Z - 330.0)); g.advance(0.5)
                        out.setdefault(phase, {"min": (1e9, None, None), "x": [], "start": t})
                if phase is None or phase == "done": continue
                p = np.array(g.char_pos(zun)); cl = clearance(p)
                o = out[phase]
                if p[2] > 5000 and p[2] < 6300 and abs(p[2] - ROW_Z) < 150:      # on the restaurant row
                    if cl[0] < o["min"][0]: o["min"] = (cl[0], cl[1], t)
                    if floor_y is None: floor_y = float(p[1])
                if asi and os.environ.get("NPCTRACE") and phase.startswith("B") and abs(p[2] - ROW_Z) < 150: print("  T %.1f %s dbg %s" % (t, np.round(p), npc_dbg(g, asi)[:5]))
                o["x"].append(float(p[0])); o["end"] = t; o["last"] = tuple(np.round(p))
                if track and int(t * 10) % 10 == 0: print("  %6.1f s %-22s %s clearance %.1f (%s)" % (t, phase, np.round(p), cl[0], cl[1]))
            if asi: out["_dbg"] = npc_dbg(g, asi)
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    return out, floor_y

RVA_PLACE = 0x135df0            # HitmanDlc: a character's vfunc 0x5a0 before the plugin's hook

def held(track):
    """The checks a-d of the docstring; True when all hold."""
    path, rel = headless.cached_level("C1_HongKong", build_zun, key=("npc_col_zun", state_text()),
                                      depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), os.path.abspath(__file__)])
    bad = []
    def check(name, ok, info=""):
        print("%s held %s  %s" % ("ok  " if ok else "FAIL", name, info), flush=True)
        if not ok: bad.append(name)
    try:
        asi = plugin(); g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=[asi])
        try:
            g.capture_log(); g.advance(1.0); g.press("esc"); g.advance(0.5); zun = find_zun(g)
            mb, pb = g.remote.alloc(bytes(64)), g.remote.alloc(bytes(16)); engine = g.p.modules()["hitmandlc.dlc"] + RVA_PLACE
            def put(pos, fn=None):                                       # his own matrix, a new spot; fn None = through the slot
                vt = g.p.u32(zun); g.remote.call(g.p.u32(vt + 0x190), (mb, pb), this=zun); g.p.write(pb, struct.pack("<4f", *pos, 0.0))
                g.remote.call(fn or g.p.u32(vt + 0x5a0), (mb, pb), this=zun)
            pf = export(g, asi, "c47menu_npc_probe"); buf = g.remote.alloc(bytes(32))
            def hit(p, h): g.p.write(buf, struct.pack("<6f", *p, *h)); return g.remote.call(pf, (buf,)) == 1
            def hold(leg, side):
                """step until the plugin holds him at the near face of pole 1 on that leg (side 1: he comes from +x)"""
                end = g.time() + 100
                while g.time() < end and not any("RRPH " + leg in l for l in g.take_log()): g.advance(0.1)
                x = POLES[2][1]; end = g.time() + 25; n = npc_dbg(g, asi)[1]
                while g.time() < end:
                    g.step(1); p = g.char_pos(zun); m = npc_dbg(g, asi)[1]
                    if track and abs(p[0] - x) < 250: print("    %.2f %s blocked %d" % (g.time(), np.round(p), m - n))
                    if m > n and 0 < side * (p[0] - x) < 80 and abs(p[2] - ROW_Z) < 48: return p
                    n = m
                return None
            def over(pole, p):
                """the first free spot straight behind the pole, seen from him"""
                vx, vz = POLES[pole][1] - p[0], POLES[pole][2] - p[2]; l = math.hypot(vx, vz)
                for d in range(100, 260, 10):
                    q = (p[0] + vx * (1 + d / l), p[1], p[2] + vz * (1 + d / l))
                    if math.dist(p, q) > 155 and not hit((q[0], q[1] + 60, q[2]), (25, 50, 25)): return q
                return (p[0] + vx * (1 + 150 / l), p[1], p[2] + vz * (1 + 150 / l))
            p = hold("B", 1); check("he is held on leg B", p is not None, str(p and np.round(p)))
            if p:
                g.speed(0.0); g.step(2); a = g.char_pos(zun); n = npc_dbg(g, asi)
                g.step(330); m = math.dist(g.char_pos(zun), a); n2 = npc_dbg(g, asi)
                check("a: he does not move while the game clock stands", m < 1.0, "%.1f cm in 330 frames (the plugin worked in %d of them, %d checks)" % (m, n2[6] - n[6], n2[0] - n[0]))
                g.speed(1.0); g.step(1); p = g.char_pos(zun)
                q = over(2, p); put(q); g.step(2); d = math.dist(g.char_pos(zun), q)
                check("b: set behind the pole by a script or a load, he stays", d < 60, "%.0f cm from it after 2 frames" % d)
            put((POLES[2][1] - 150.0, FLOOR_Y, ROW_Z))                   # straight in front of it for the way back
            p = hold("C", -1); check("he is held on leg C", p is not None, str(p and np.round(p)))
            if p:
                n = npc_dbg(g, asi)[9]; g.speed(40.0); g.step(1); g.speed(1.0); g.step(1); p = g.char_pos(zun)     # one frame of 1.3 s
                q = over(2, p); put(q, engine); g.step(2); d = math.dist(g.char_pos(zun), q)
                check("c: the clock 1.3 s on (a load), then set across: he stays", d < 60, "%.0f cm from it after 2 frames, resets %d" % (d, npc_dbg(g, asi)[9] - n))
            p = g.char_pos(zun); n = npc_dbg(g, asi); a = g.p.u32(zun + 0x44) + 12; y = struct.unpack("<f", g.p.read(a, 4))[0]
            g.p.write(a, struct.pack("<f", y + 6000.0)); g.step(1); q = npc_dbg(g, asi); y = g.char_pos(zun)[1] - p[1]
            check("d: 60 m up in one frame is a teleport, not a move to check", q[10] <= 129 and q[5] > 0, "%.0f cm up after the frame, teleports +%d, most samples of one move %d" % (y, q[4] - n[4], q[10]))
            check("game alive", g.alive()); print("   npc dbg", npc_dbg(g, asi)[:11])
        finally: g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    return not bad

def walk_secs(out): return sum(out[k]["end"] - out[k]["start"] for k in out if k.startswith(("B", "C")) and "end" in out[k])

def main():
    track = "--track" in sys.argv
    fixed = "--stock" not in sys.argv
    if "--held" in sys.argv: r = held(track); print("PASS" if r else "FAIL"); sys.exit(0 if r else 1)
    ok = True; import atexit; atexit.register(lambda: shutil.rmtree(PLUG, ignore_errors=True))
    out, fy = run_zun(track, fixed, "--tele" in sys.argv)
    if "_dbg" in out: print("c47menu_npc [checks, blocked, pushed back, slid, teleports, cycles/frame, frames, tracked]:", out.pop("_dbg"))
    print("floor y %s" % fy)
    for ph, o in out.items():
        if ph == "done": continue
        c, n, tt = o["min"]
        reached = max(o["x"]) if ph.startswith(("A", "C")) else min(o["x"])
        print("guard %-22s closest to a pole surface %7.1f cm (%s at %.1f s); x range %.0f .. %.0f; ended at %s"
              % (ph, c, n, tt or 0, min(o["x"]), max(o["x"]), o.get("last")))
    if fixed:
        for ph, o in out.items():
            if ph == "done": continue
            fast = ph.startswith("B")          # the run: the engine's step lands before the plugin's frame hook puts him back, so a sample
            ok &= o["min"][0] >= (0.0 if fast else 20.0)      # may catch the overshoot (a step of up to ~20 cm); the centre must never be inside
            reached = (min(o["x"]) < -1400.0) if fast else (max(o["x"]) > -400.0) if ph.startswith("C") else True
            ok &= reached
            if not reached: print("  %s did not reach the far end" % ph)
        ok &= "done" in out
        ok &= held(track)
        a, b = walk_secs(out), walk_secs(run_zun(track, True, False, 165)[0])
        print("walk B + C: %.1f s at the test's frame rate, %.1f s at 165 fps" % (a, b)); ok &= abs(a - b) < 0.15 * a
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
