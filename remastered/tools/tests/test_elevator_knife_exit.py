"""Automated headless test (owner 2026-12-10: "the game doesn't let me throw a knife out of an elevator"): with feature
elevator_knife_exit (c47menu elevator.rs el_knife_out, ini [Elevator] KnifeExit=1) and throw_any on, a knife thrown
out of a resting car's open door flies out and lands outside.

C1_4, a private copy with 47 starting in the basement Shaft04 car (testcopy.place_hero; its door faces -x, door line
x -5000; test_elevator_body_ride's setup). "invisible 1", giveall, one knife in hand (quick key 1), G held 1.5 s:
1. at the car's back wall (+x): the throw stays stock (c47menu_elev[9] + 1), the knife lies in the car;
2. out of the door (-x): the knife's body is woken (elev[8] + 1, one SetVelocity sent, throw_any dbg[40]); it rests
   more than 150 cm from the car's middle, past the door line, at the landing's floor height (within 60 cm of 47's
   feet), and no longer in the car room;
3. the car is sent to its lowest stop (ZGEOM_ElevatorHouse move-to, as test_elevator_body_ride's press): the knife
   outside stays where it lay (within 10 cm); the one inside rides down with the car (> 900 cm).
  --stock   [Elevator] KnifeExit=0 = expected FAIL: the door throw's knife lies at 47's feet in the car
Muted, off-screen, lockstep (fixed frame time), mouse untouched. Exit 0 = PASS."""
import os, shutil, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
from test_elevator_body_ride import build, name, houses, MOVE_TO

RUN_ALONE = False
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "elevator_knife_plugins")
DOOR_X = -5000.0
MUTATE = [("ini", "c47menu", "Elevator", "KnifeExit", "0")]   # elevator.rs EL_KNIFE (= --stock)
for k, v in {"one": (0x31, 0x02), "g": (0x47, 0x22)}.items():
    headless.Game.KEYS.setdefault(k, v)

VT_ITEM = 0x0fec78fc

def knives(g):
    """{Item wrapper: holder} of every knife (model name with 'knife')."""
    dlc = g.p.modules()["hitmandlc.dlc"]; vt = dlc + VT_ITEM - 0x0fcc0000
    tab = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    out = {}
    for o in (int(x) for x in tab[(tab != 0) & (tab != 0xffffffff)]):
        try:
            if g.p.u32(o) != vt: continue
            m = g.p.u32(o + 0x70)
            if m and "knife" in g.p.cstr(g.p.u32(m + 0x34), 40).lower(): out[o] = g.p.u32(o + 0x48)
        except OSError: continue
    return out

def world(g, o):
    m = g.remote.alloc(bytes(64)); p = g.remote.alloc(bytes(16))
    g.remote.call(g.p.u32(g.p.u32(o) + 0x190), (m, p), this=o)
    return np.array(struct.unpack("<3f", g.p.read(p, 12)), float)

def main():
    stock = "--stock" in sys.argv
    path, rel = headless.private_level("C1_HongKong")
    build(path)
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Throw]\nEnabled=1\nTapMs=150\nChargeMs=1000\nMinCm=100\nMaxCm=900\nAnim=1\n"
                "[Elevator]\nKnifeExit=%d\n" % (0 if stock else 1)
                + "[Menu]\nQuickItems=1\nQuickTake=1\nQuick1Key=49\nQuick1=CloseCombatKnife*\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    checks = {}
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["invisible 1", "giveall"], plugins=[asi], timeout=180)
        try:
            def exp(sym, n):
                k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
                a = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(sym.encode() + b"\x00")))
                return struct.unpack("<%dI" % n, g.p.read(a, 4 * n)) if a else (0,) * n
            g.advance(2); g.press("esc"); g.advance(1)
            h = g.hero(); room = g.p.u32(g.p.u32(h + 0x44) + 0x44)
            hs = [o for o in houses(g) if g.p.u32(o + 8) == room]
            if not hs: raise SystemExit("FAIL: 47 is not in an elevator car (room %s)" % name(g, room))
            house = hs[0]; geom = g.p.u32(house + 8)
            mid = world(g, geom); feet = np.array(g.hero_pos())
            print("47 at %s in %s, car middle %s, car state %d" % (np.round(feet).tolist(), name(g, room),
                  np.round(mid).tolist(), g.p.u32(house + 0x4c)))

            def throw(yaw, tag):
                for _ in range(6):
                    if g.plugin_call(asi, "c47menu_throw_held"): break
                    g.press("one"); g.advance(1.5)
                for _ in range(8):
                    d = (yaw - g.hero_yaw() + 180) % 360 - 180
                    if abs(d) < 4: break
                    g.turn(int(-d / 0.0325)); g.advance(0.4)
                before = knives(g)
                held = [o for o, hd in before.items() if hd == h]
                a, ea = exp("c47menu_throw", 64), exp("c47menu_elev", 11)
                g.hold("g", 1.5); g.advance(4.0)
                b, eb = exp("c47menu_throw", 64), exp("c47menu_elev", 11)
                now = knives(g)
                out = [o for o in now if now[o] != h and (o not in before or o in held)]
                spot = [struct.unpack("<f", struct.pack("<I", b[i]))[0] for i in (5, 6, 7)]
                # the thrown item (throw_any dbg[11]); the holder field (+0x48) alone picked the wrong knife when 47
                # carries more than one (checks-023: a knife in his inventory, at ROOT's origin, or none at all)
                k = b[11] if b[11] in now and now[b[11]] != h else (out[0] if out else 0)
                print("  thrown item %s, held before %s, out %s" % (hex(b[11]), [hex(o) for o in held], [hex(o) for o in out]))
                p = world(g, k) if k else None
                print("%s (yaw %.0f): throws +%d, SetVelocity +%d, spot %s; elev sent out +%d, left stock +%d; knife %s at %s in %s"
                      % (tag, g.hero_yaw(), b[1] - a[1], b[40] - a[40], np.round(spot).tolist(), eb[8] - ea[8], eb[9] - ea[9],
                         hex(k), None if p is None else np.round(p).tolist(), name(g, g.p.u32(k + 0x44)) if k else "-"))
                return k, p, (b[1] - a[1], b[40] - a[40], eb[8] - ea[8], eb[9] - ea[9])

            kw, pw, nw = throw(180.0, "back wall")
            checks["wall throw: thrown, left stock (lies in the car)"] = (kw != 0 and nw[0] == 1 and nw[3] == 1 and nw[2] == 0
                and pw is not None and float(np.linalg.norm((pw - mid)[[0, 2]])) < 150)
            kd, pd, nd = throw(0.0, "door")
            ok_d = kd != 0 and pd is not None and np.isfinite(pd).all()
            checks["door throw: body woken, one SetVelocity"] = nd[0] == 1 and nd[1] == 1 and nd[2] == 1
            checks["door throw: rests > 150 cm from the car's middle, past the door line"] = (ok_d
                and float(np.linalg.norm((pd - mid)[[0, 2]])) > 150 and pd[0] < DOOR_X)
            checks["door throw: on the landing's floor (within 60 cm of 47's feet)"] = ok_d and abs(pd[1] - feet[1]) < 60
            checks["door throw: no longer in the car room"] = kd != 0 and g.p.u32(kd + 0x44) != room

            # the car goes to its lowest stop
            tab = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
            levs = []
            for o in (int(x) for x in tab[(tab != 0) & (tab != 0xffffffff)]):
                try:
                    if name(g, o).startswith("LevDef_") and "Shaft04" in name(g, g.p.u32(o + 0x44)): levs.append(o)
                except Exception: pass
            tgt = min(levs, key=lambda o: struct.unpack("<f", g.p.read(o + 0xc, 4))[0])
            car0 = struct.unpack("<f", g.p.read(geom + 0xc, 4))[0]
            g.remote.call(g.p.modules()["hitmandlc.dlc"] + MOVE_TO - 0x0fcc0000, (tgt,), this=house)
            for _ in range(60):
                g.advance(0.5)
                cy = struct.unpack("<f", g.p.read(geom + 0xc, 4))[0]
                if g.p.u32(house + 0x4c) == 0 and abs(cy - car0) > 100: break
            g.advance(2.0)
            moved = struct.unpack("<f", g.p.read(geom + 0xc, 4))[0] - car0
            pd2 = world(g, kd) if kd else None; pw2 = world(g, kw) if kw else None
            print("car moved %+.0f cm to %s; door knife %s -> %s; wall knife %s -> %s" % (moved, name(g, tgt),
                  None if pd is None else np.round(pd).tolist(), None if pd2 is None else np.round(pd2).tolist(),
                  None if pw is None else np.round(pw).tolist(), None if pw2 is None else np.round(pw2).tolist()))
            checks["the car went down > 900 cm"] = moved < -900
            checks["the door knife stayed outside (within 10 cm)"] = (ok_d and pd2 is not None
                and float(np.linalg.norm(pd2 - pd)) < 10)
            checks["the wall knife rode down with the car"] = (pw is not None and pw2 is not None
                and pw2[1] - pw[1] < -900)
            checks["alive"] = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    bad = [k for k, v in checks.items() if not v]
    for k, v in checks.items(): print("  %s  %s" % ("PASS" if v else "FAIL", k))
    print("RESULT:", "PASS" if not bad else "FAIL")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
