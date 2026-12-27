"""Automated headless test (playtest 022, owner: "some kind of invisible barrier stops bodies from being dragged into
elevators"): with feature elevator_body_ride (c47menu elevator.rs: box_switch + sill), 47 drags a body from the
landing over the car's sill into the car, and it then rides with him.

C1_4, a private copy with 47 starting on the landing in front of the Shaft04 car door (testcopy.place_hero at
(-5120, 1800); door line x -5000, car to +x; scratch/elev_sill_probe.py). No teleport of 47 (a walk right after one
lurches and ends the drag): he turns to face the lobby (-x), the guard GuardQ1Ptrl is put 60 cm in front of him and
killed the shot way, 47 grabs him (hero vfunc 0x934(body)) and walks BACKWARDS 5 s into the car (key held).
Stock: the drag ends the frame 47 enters the car room (hero vfunc 0x820 box test), and the body never passes the
landing's gate (x -5011).
Pass: 47 in the car room and still dragging; the body lifted over the sill once (c47menu_elev[11] + 1, the box test
switched off: elev[12] = 1), its group in the car room, every particle past the door line and within 160 cm of the
car's middle; then the ride down (test_elevator_body_ride.ride: the body arrives with 47, still dragged, stays on the
car floor after letting go).
  --stock   c47menu_el_set(0) = expected FAIL
Muted, off-screen, lockstep (fixed frame time), mouse untouched. Exit 0 = PASS."""
import os, shutil, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless, testcopy
import test_checkpoint as tc
import test_saves_ragdoll as rgt
from test_elevator_body_ride import name, houses, elev, ride, GUARD, DRAG, ASI, SetupError

# the module switch (tests/mutate.py const): c47menu_el_set(0) (= --stock; el_set at run time beats the ini)
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]
START = (-5120.0, 730.0, 1800.0)
DOOR_X = -5000.0

def build(p):
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), p)
    testcopy.place_hero(p, np.array(START))

def world(g, o):
    m = g.remote.alloc(bytes(64)); p = g.remote.alloc(bytes(16))
    g.remote.call(g.p.u32(g.p.u32(o) + 0x190), (m, p), this=o)
    return np.array(struct.unpack("<3f", g.p.read(p, 12)), float)

def attempt(rel, stock, checks):
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["invisible 1", "god 1"], plugins=[ASI], timeout=180)
    try:
        call = lambda nm, *a: g.plugin_call(ASI, nm, a)
        g.advance(2); g.press("esc"); g.advance(1)
        call("c47menu_el_set", 0 if stock else 1)
        h = g.hero(); room = lambda: g.p.u32(g.p.u32(h + 0x44) + 0x44)
        lobby = room()
        if "Lobby" not in name(g, lobby): raise SetupError("47 did not start in the lobby (%s)" % name(g, lobby))
        sign = -1
        for _ in range(10):                          # face -x (the lobby), back to the car
            e = (0.0 - g.hero_yaw() + 180) % 360 - 180
            if abs(e) < 4: break
            g.turn(int(sign * e / 0.0325)); g.advance(0.4)
            e2 = (0.0 - g.hero_yaw() + 180) % 360 - 180
            if abs(e2) > abs(e) + 1: sign = -sign
        cs = tc.chars(g); body = cs[GUARD]; p47 = np.array(g.hero_pos())
        for _ in range(4):
            tc.move(g, body, (p47[0] - 60.0, p47[1], p47[2])); g.advance(0.5)
            if g.p.u32(g.p.u32(body + 0x44) + 0x44) == lobby: break
        if g.p.u32(g.p.u32(body + 0x44) + 0x44) != lobby: raise SetupError("the guard is not in the lobby")
        rgt.ragdoll_kill(g, body, (0.0, 0.0, 0.0)); g.advance(3)
        g.remote.call(g.p.u32(g.p.u32(h) + 0x934), (body,), this=h); g.advance(1.0)
        P = rgt.particles(g, body)
        if P is None or not np.isfinite(P).all(): raise SetupError("no body")
        if not g.p.u32(h + 0x3034) & DRAG: raise SetupError("no drag")
        e0 = elev(g)
        print("dragging %s in %s, 47 %s, body middle %s" % (name(g, body), name(g, lobby), np.round(g.hero_pos()).tolist(),
              np.round(P.mean(0)).tolist()))
        g.hold("back", 5.0); g.advance(1.0)
        car = room(); hs = [o for o in houses(g) if g.p.u32(o + 8) == car]
        P = rgt.particles(g, body); e = elev(g)
        dragging = bool(g.p.u32(h + 0x3034) & DRAG)
        print("after the walk: 47 %s in %s, dragging %s, body group in %s, particles x %s..%s y >= %s, elev %s" % (
              np.round(g.hero_pos()).tolist(), name(g, car), dragging, name(g, g.p.u32(g.p.u32(body + 0x44) + 0x44)),
              round(float(P[:, 0].min())), round(float(P[:, 0].max())), round(float(P[:, 1].min())), e))
        checks["47 walked into the car room"] = bool(hs)
        checks["still dragging in the car"] = dragging
        checks["lifted over the sill once, box test off"] = e[11] - e0[11] == 1 and e[12] == 1
        checks["body group in the car room"] = g.p.u32(g.p.u32(body + 0x44) + 0x44) == car
        if not hs: return
        house = hs[0]; geom = g.p.u32(house + 8); mid = world(g, geom)
        checks["every particle past the door line, within 160 cm of the car's middle"] = bool(
            np.isfinite(P).all() and (P[:, 0] > DOOR_X).all() and (np.linalg.norm((P - mid)[:, [0, 2]], axis=1) < 160).all())
        checks["the body lies at 47's floor (within 60 cm)"] = abs(float(P[:, 1].min()) - g.hero_pos()[1]) < 60
        if not dragging: return
        tab = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        levs = []
        for o in (int(x) for x in tab[(tab != 0) & (tab != 0xffffffff)]):
            try:
                if name(g, o).startswith("LevDef_") and "Shaft04" in name(g, g.p.u32(o + 0x44)): levs.append(o)
            except Exception: pass
        ride(g, h, house, geom, body, levs, True, checks)
        checks["alive"] = g.alive()
    finally:
        g.close()

def main():
    stock = STOCK
    checks = {}
    for k in range(3):                                # setup flakes only (as test_elevator_body_ride)
        path, rel = headless.private_level("C1_HongKong")
        build(path)
        try:
            checks = {}
            attempt(rel, stock, checks); break
        except SetupError as e:
            print("setup flake (%s), fresh game" % e)
        finally:
            if os.path.exists(path): os.remove(path)
    bad = [k for k, v in checks.items() if not v] if checks else ["no run"]
    for k, v in checks.items(): print("  %s  %s" % ("PASS" if v else "FAIL", k))
    print("RESULT:", "PASS" if not bad else "FAIL")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
