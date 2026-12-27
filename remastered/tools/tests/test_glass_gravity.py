"""Automated headless test: glass shot out of the skylight above Lee Hong's dinner table (C1_4 Restaurant1) falls all
the way down at a high frame rate (c47menu DebrisGravity, plugins/c47menu/src/debris.rs).

The broken pieces are quasi-rigid bodies (HitmanDlc 0xfe69a60, once per piece per frame): they stop being simulated
when a filtered "energy" (x0.9 per FRAME + this frame's motion) drops below a threshold that grows x1.004 per FRAME,
or after 1000 simulation steps (one per frame). Both are counted in frames, so at 165 fps a piece that has only just
started to fall is frozen in mid-air within ~0.1 s (30 fps: ~0.6 s - the game was tuned for that).

Test copy of the built C1_4: the restaurant guard by the Restaurant1 / Bar1 door (AsianBodyguardOld_Rest1DooorNearBar1,
C1_4_RestaurantGuard.sdl) walks under the skylight, aims up at it and fires 6 shots ("RRGLASS shot"). The pieces are
then found in memory (QRigidBody routine objects, vtable 0x0fece324, within 4 m of the skylight and above 250 cm) and
their geoms' world positions read every 0.5 s for 10 s (geom vfunc 0x198 on the game thread), with each body's awake
byte (+0xe0). Lockstep at 1/165 s per frame (the owner's monitor rate). The pieces start ~700 cm up (the floor is at
100, the table top ~180); fixed: none still above 300 cm after 10 s; `--stock` (no plugin, expected FAIL): pieces
asleep in mid-air. `--fps N` picks another frame rate.
"""
import os, sys, zipfile, re
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, shutil, struct
MUTATE = [("ini", "c47menu", "Menu", "DebrisGravity", "0"), ("no_plugin", "c47menu")]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = "timing"  # timing-sensitive under the full suite's load (2026-11-30): runs after the parallel batch

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
MEMBER = "Scripts/C1_HongKong/C1_4_RestaurantGuard.sdl"
PIECES = []        # (the pieces are clip objects made at run time: GetObjectRef can't find them - read from memory)
SKY = (-1100.0, 700.0, 5400.0)          # DynShatter00_00 in C1-4_Restaurant1 (level data)
STAND = (-850.0, 100.0, 4830.0)         # by the bar door, ~5 m from the skylight (NPC aim reaches ~50 deg up)
AIM = (-1050.0, 700.0, 5300.0)          # the skylight's near half

STATE = """	state RRSky()
	{
		Position pRR;
		Vector vRR;
		int iRRShot;
		float fRRT0;
		String sRR;
		int rRRSky;
%(decl)s
		Sleep(2.0);
		pRR = TrackLinkObj.GetPosition();
		System.print("RRGLASS guard " # pRR.fx # " " # pRR.fz);
		if (pRR.fx < -1250.0 && pRR.fx > -1500.0 && pRR.fz > 4350.0 && pRR.fz < 4750.0) {
			Sleep(1.0);
			TrackLinkObj.RunToAbsolute(%(sx).1f, %(sy).1f, %(sz).1f);
			Sleep(8.0);
			TrackLinkObj.PullWeapon();
			Sleep(1.0);
			TrackLinkObj.AimWeaponAtPos(%(kx).1f, %(ky).1f, %(kz).1f);
			Sleep(1.5);
			iRRShot = 1;
			System.print("RRGLASS fire");
			TrackLinkObj.AutoFireWeapon(2.0);
			Sleep(2.5);
			rRRSky = TrackLinkObj.GetObjectRef("DynShatter00_00");
			System.print("RRGLASS sky ref " # rRRSky);
			GeomObj.SendCommandRecursive_i(rRRSky, "ProjectileHit", 0);
			System.print("RRGLASS shot");
%(refs)s
			fRRT0 = System.GetTime();
			while (System.GetTime() - fRRT0 < 20.0) {
				sRR = "RRGLASS " # (System.GetTime() - fRRT0);
%(ys)s
				System.print(sRR);
				Sleep(0.5);
			}
			System.print("RRGLASS done");
			while (iRRShot > 0) {
				Sleep(10.0);
			}
		}
		SwitchState(Patrol);
	}

"""

def state_text():
    decl = "".join("\t\tint rRRP%d;\n" % i for i in range(len(PIECES)))
    refs = "".join('\t\t\trRRP%d = TrackLinkObj.GetObjectRef("%s");\n' % (i, n) for i, n in enumerate(PIECES))
    ys = "".join('\t\t\t\tvRR = TrackLinkObj.GetObjectPos(rRRP%d);\n\t\t\t\tsRR = sRR # " " # vRR.fy;\n' % i
                 for i in range(len(PIECES)))
    return STATE % dict(sx=STAND[0], sy=STAND[1], sz=STAND[2], kx=AIM[0], ky=AIM[1], kz=AIM[2], decl=decl, refs=refs, ys=ys)

def script_text():
    """(member, patched source) - the built level's restaurant guard script with the RRSky state."""
    z = zipfile.ZipFile(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")); t = z.read(MEMBER).decode("latin-1"); z.close()
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    assert t.count("\t\tsetStartState(Patrol);\n") == 1, "RestaurantGuard constructor changed"
    t = t.replace("\t\tsetStartState(Patrol);\n", "\t\tsetStartState(RRSky);\n")
    assert t.count("\tstate Patrol()\n") == 1
    t = t.replace("\tstate Patrol()\n", state_text() + "\tstate Patrol()\n")
    return MEMBER, t.replace("\n", nl)

def build(p):
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), p)
    member, t = script_text()
    testcopy.make(p, p, drop=("",), scripts={member: t.encode("latin-1")})
    # 47 in the restaurant (by the herb shop door): with nobody to see it the skylight is never hit (rooms out of
    # view are not tested against bullets, it seems)
    import numpy as np
    testcopy.place_hero(p, np.array([-1250.0, 120.0, 5900.0]))

def find_bodies(g, dlc):
    """Every QRigidBody routine object in the game's memory (vtable 0x0fece324, rebased) -> list of addresses."""
    import numpy as np, mem
    vt = QRB_VTABLE - 0x0fcc0000 + dlc
    out = []
    for base, size, typ in mem.regions(g.p):
        if typ != 0x20000 or size > 0x4000000: continue          # private (heap) memory only
        try: b = g.p.read(base, size)
        except OSError: continue
        a = np.frombuffer(b[:size - size % 4], dtype="<u4")
        for i in np.nonzero(a == vt)[0]:
            o = base + 4 * int(i)
            try:
                geom = g.p.u32(o + 8)
                if geom and g.p.u32(o + 4) and dlc <= g.p.u32(geom) < dlc + 0x300000: out.append(o)
            except OSError: pass
    return out

def positions(g, bodies):
    """World position of each body's geom: geom vtable 0x198 GetPosition(float out[3]) (thiscall, 1 arg - the call
    0xfe69a60 itself makes), run on the game thread. Returns [(x, y, z, awake)] (awake = byte body+0xe0)."""
    import struct
    out = g.remote.alloc(bytes(12 * len(bodies)))
    code = b"\x60"                                                  # pushad
    for i, b in enumerate(bodies):
        geom = g.p.u32(b + 8)
        code += b"\x68" + struct.pack("<I", out + 12 * i)           # push out_i
        code += b"\xb9" + struct.pack("<I", geom)                   # mov ecx, geom
        code += b"\x8b\x01\xff\x90" + struct.pack("<I", 0x198)      # mov eax,[ecx]; call [eax+0x198]
    code += b"\x61\xc2\x04\x00"                                     # popad; ret 4
    g.game_thread_call(g.remote.alloc(code), 0)
    raw = g.p.read(out, 12 * len(bodies))
    return [struct.unpack_from("<3f", raw, 12 * i) + (g.p.read(b + 0xe0, 1)[0],) for i, b in enumerate(bodies)]

QRB_VTABLE = 0x0fece324                  # HitmanDlc: the QRigidBody routine (ZGEOM_QRigidBody 0xfe65c20 allocs 0xf6 bytes)

def main():
    import numpy as np
    stock = "--stock" in sys.argv
    fps = float(sys.argv[sys.argv.index("--fps") + 1]) if "--fps" in sys.argv else 165.0
    path, rel = headless.cached_level("C1_HongKong", build, key=("glass_gravity", state_text(), "hero in Restaurant1"),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")])
    ok = False
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, deterministic=1.0 / fps, cmds=["god 1", "invisible 1"],
                          plugins=[] if stock else [ASI])
        try:
            g.capture_log()
            dlc = g.p.modules()["hitmandlc.dlc"]
            g.advance(1.0)
            old = set(find_bodies(g, dlc))                  # bottles, cans... before the shot
            fire = None; other = []; track = {}; t = 0.0
            for k in range(int(45 / 0.1)):
                g.advance(0.1); t += 0.1
                for l in g.take_log():
                    if any("RRGLASS " + w in l for w in ("guard", "fire", "sky", "shot")) or ("rror" in l and "RestaurantGuard" in l): other.append(l)
                    if "RRGLASS fire" in l and fire is None: fire = t
                if fire is None: continue
                if t - fire < 3.0:                          # the glass breaks during the burst: pick up new pieces
                    for b in find_bodies(g, dlc):
                        if b not in old and b not in track: track[b] = []
                for b in track:                             # geom+8 = its position (= what vfunc 0x198 returns,
                    try:                                    # scratch/geom_pos_offset.py); no calls into pieces that
                        geom = g.p.u32(b + 8)               # may be freed meanwhile (that crashed the game)
                        track[b].append((t - fire,) + struct.unpack("<3f", g.p.read(geom + 8, 12)) + (g.p.read(b + 0xe0, 1)[0],))
                    except OSError: pass
                if t - fire > 13.0: break
            if fire is None:
                print("the guard never fired:"); print("\n".join(other[:8]))
            else:
                hang = []; fell = 0; n = 0
                for b, tr in track.items():
                    if not tr: continue
                    # a new piece's first sample(s) can be its LOCAL offset (y 0, |x|,|z| < 200) before the engine
                    # places it in the world (2026-12-12: all 18 pieces were dropped by this filter and the test failed
                    # with the glass lying on the floor): start from the first sample up in the skylight
                    start = next((s for s in tr if np.hypot(s[1] - SKY[0], s[3] - SKY[2]) <= 400 and s[2] > 250), None)
                    if start is None: continue                                   # not from this skylight
                    x0, y0, z0 = start[1:4]
                    n += 1
                    xe, ye, ze, aw = tr[-1][1:5]
                    sleep = next((s for s in tr if not s[4]), None)
                    inside = abs(xe - SKY[0]) < 200 and abs(ze - SKY[2]) < 200   # under the glass, inside the rafter frame
                    if y0 - ye > 50: fell += 1
                    bad = inside and ye > 250 and not aw
                    if bad: hang.append(ye)
                    print("  piece %08x: from (%5.0f %4.0f %5.0f) to (%5.0f %4.0f %5.0f) %s%s" % (
                        b, x0, y0, z0, xe, ye, ze,
                        "asleep from %.2f s at %.0f cm" % (sleep[0], sleep[2]) if sleep else "awake",
                        "  <- HANGING under the skylight" if bad else ""))
                print("%s at %.0f fps: %d skylight pieces, %d fell > 50 cm, %d asleep in the air under the skylight (%s)"
                      % ("stock" if stock else "fixed", fps, n, fell, len(hang), " ".join("%.0f" % y for y in hang)))
                ok = n >= 3 and not hang
                if n < 3:                                   # say why (the PC's 007 run found none, with no clue)
                    print("fired at %.1f s; %d new bodies tracked; script:" % (fire, len(track)))
                    print("\n".join(l.strip() for l in other[:12]))
                    for b, tr in list(track.items())[:24]:  # where the new bodies are (not this skylight?)
                        if tr: print("  new body %08x at %.1f s: (%5.0f %4.0f %5.0f) -> (%5.0f %4.0f %5.0f)" % (
                            (b, tr[0][0]) + tuple(tr[0][1:4]) + tuple(tr[-1][1:4])))
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
