"""Automated headless test (owner 2026-12-10: "you can't drag a body into an elevator"): with c47menu elevator.rs on
(feature elevator_body_ride), a body 47 drags into an elevator car rides the car with him.

C1_4, a private copy with 47 starting in the basement Shaft04 car (testcopy.place_hero, as scratch/elev_drag_probe.py).
A guard (GuardQ1Ptrl) is put beside 47 in the car and killed the shot way (BecomeRagDoll); 47 grabs him (hero vfunc
0x934(body), what the action menu's Drag and c47turn's drag key end in). (Dragging a body in over the door sill is not
done here: a headless 47 walking off a teleport lurches ~60 cm in the first frame and the drag ends - see
tasks/notes/elevator-drag.md.) Then the button press, the way the engine does it: 47's action handler lets go
(0x934(0), the drop 0x0fddeec0 makes on MSG_PUSHBUTTON) and the car is sent to its lowest stop (ZGEOM_ElevatorHouse
move-to 0x0fccb620(target geom), what the panel's ReqMoveTo ends in). A headless 47 is never offered the car panel's
floor entries (only the landing door's Open/CloseDoor), so the press is emulated with these two engine calls.
Pass: the car went down > 900 cm with 47; after it stops the body lies with him (its particles' middle within 80 cm of
47's height and 250 cm of him), every particle finite; 47 still drags it (re-grabbed after the press, c47menu_elev[2]
+ 1; a drop the engine makes mid-ride is taken back at the stop, elev[7]) and it was
carried (elev[3] > 50 frames); 3 s after he lets go it is still on the car floor (no fall through the floor). Then he
takes it again and the same ride goes back up to the top stop (the floor rising into the body), with the same checks.
  --stock   feature off (c47menu_el_set(0)) = expected FAIL: the body stays up at the old stop
Muted, off-screen, lockstep (fixed frame time), mouse untouched. Exit 0 = PASS."""
import os, struct, sys, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless, testcopy
from mem import regions
import test_checkpoint as tc
import test_saves_ragdoll as rgt

ASI = tc.ASI
# the module switch (tests/mutate.py const): c47menu_el_set(0) = the feature off (= --stock). An ini sabotage
# ([Elevator] BodyRide=0) would be dead here: the test turns the feature on at run time with el_set(1)
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]
CAR = (-4861.0, 730.0, 1797.0)          # C1_4 Shaft04 car (scratch/elev_probe.py); its door faces -x (door line x -5000)
HOUSE_VT, MOVE_TO = 0x0feb0598, 0x0fccb620
DRAG = 0x200000
GUARD = "RedDragonMember_sf_guard_GuardQ1Ptrl"

def build(p):
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), p)
    testcopy.place_hero(p, np.array(CAR))

def name(g, o):
    try: return g.p.cstr(g.p.u32(o + 0x34), 48)
    except Exception: return "?"

def houses(g):
    """ElevatorHouse objects by a memory scan (independent of the plugin's own lookup)."""
    vt = g.p.modules()["hitmandlc.dlc"] + HOUSE_VT - 0x0fcc0000; pat = struct.pack("<I", vt); out = []
    for b, s, t in regions(g.p):
        if t == 0x1000000: continue
        for o in range(0, s, 0x1000000):
            try: d = g.p.read(b + o, min(0x1000000, s - o))
            except OSError: continue
            i = d.find(pat)
            while i >= 0:
                if i % 4 == 0: out.append(b + o + i)
                i = d.find(pat, i + 1)
    return out

def elev(g):
    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
    a = g.remote.call(k, (g.plugin_handles[ASI], g.remote.alloc(b"c47menu_elev\x00")))
    return struct.unpack("<13I", g.p.read(a, 52)) if a else (0,) * 13

def setup(g, call, stock):
    """47 in the Shaft04 car, a fresh body beside him, dragged. Returns (hero, house, car geom, body, levdefs).
    SetupError: the setup itself went wrong (not the feature) - the caller starts a fresh game."""
    g.advance(2); g.press("esc"); g.advance(1)
    call("c47menu_el_set", 0 if stock else 1)
    h = g.hero(); room = g.p.u32(g.p.u32(h + 0x44) + 0x44)
    hs = [o for o in houses(g) if g.p.u32(o + 8) == room]
    if not hs: raise SetupError("47 is not in an elevator car (room %s)" % name(g, room))
    house = hs[0]; geom = g.p.u32(house + 8)
    tab = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    levs = []
    for o in (int(x) for x in tab[(tab != 0) & (tab != 0xffffffff)]):
        try:
            if name(g, o).startswith("LevDef_") and "Shaft04" in name(g, g.p.u32(o + 0x44)): levs.append(o)
        except Exception: pass
    cs = tc.chars(g); p47 = np.array(g.hero_pos())
    near = sorted((float(np.linalg.norm(np.array(g.char_pos(t)) - p47)), nm) for nm, t in cs.items())
    who = GUARD if GUARD in cs else near[0][1]        # a fixed guard: the nearest one varies with patrols (one in ROOT went NaN)
    body = cs[who]
    for _ in range(4):                           # beside 47 in the car (elev_drag_probe.py); a move that lands him in
        tc.move(g, body, (p47[0], p47[1], p47[2] + 70.0)); g.advance(0.5)          # ROOT (1 run in 8) is made again
        if g.p.u32(g.p.u32(body + 0x44) + 0x44) == room: break
    rgt.ragdoll_kill(g, body, (0.0, 0.0, 0.0)); g.advance(3)
    print("body %s killed in the car, its group in %s; 47 in %s" % (who, name(g, g.p.u32(g.p.u32(body + 0x44) + 0x44)), name(g, room)))
    g.remote.call(g.p.u32(g.p.u32(h) + 0x934), (body,), this=h); g.advance(1.0)
    P = rgt.particles(g, body)
    print("dragging %s, 47 at %s, body middle %s" % (bool(g.p.u32(h + 0x3034) & DRAG), np.round(g.hero_pos()),
          None if P is None else np.round(P.mean(0))))
    # setup flakes seen (2 of 8 runs): the guard's group lands in ROOT and his body falls out of the world, or 47 drops
    # through the car floor at the level start
    if g.p.u32(g.p.u32(body + 0x44) + 0x44) != room: raise SetupError("the body is not in the car room")
    if P is None or not np.isfinite(P).all() or abs(float(P[:, 1].mean()) - g.hero_pos()[1]) > 80: raise SetupError("the body is not on the car floor")
    if abs(g.hero_pos()[1] - p47[1]) > 50: raise SetupError("47 left the car floor")
    if not g.p.u32(h + 0x3034) & DRAG: raise SetupError("no drag")
    return h, house, geom, body, levs

class SetupError(Exception): pass

def press(g, h, house, levs, down):
    """The panel press as the engine does it: 47 lets go, the car is sent to its lowest (highest) stop."""
    f = min if down else max
    tgt = f(levs, key=lambda o: struct.unpack("<f", g.p.read(o + 0xc, 4))[0])
    g.remote.call(g.p.u32(g.p.u32(h) + 0x934), (0,), this=h)
    g.remote.call(g.p.modules()["hitmandlc.dlc"] + MOVE_TO - 0x0fcc0000, (tgt,), this=house)
    return name(g, tgt)

def ride(g, h, house, geom, body, levs, down, checks):
    tag = "down" if down else "up"
    car0 = struct.unpack("<f", g.p.read(geom + 0xc, 4))[0]; y0 = g.hero_pos()[1]; e0 = elev(g)
    print("press: %s to %s" % (tag, press(g, h, house, levs, down)))
    arrived = False
    for k in range(60):                                   # up to 30 s
        g.advance(0.5)
        st = g.p.u32(house + 0x4c); cy = struct.unpack("<f", g.p.read(geom + 0xc, 4))[0]
        P = rgt.particles(g, body)
        if k % 4 == 0:
            print("  t %4.1f s: car state %d y %+.0f, 47 y %.0f, body middle y %s, dragging %s, elev %s" % (
                  (k + 1) * 0.5, st, cy - car0, g.hero_pos()[1], None if P is None else float(np.round(P[:, 1].mean())),
                  bool(g.p.u32(h + 0x3034) & DRAG), elev(g)[:7]))
        if st == 0 and abs(cy - car0) > 100: arrived = True; break
    g.advance(2.0)
    e = elev(g); hp = np.array(g.hero_pos()); P = rgt.particles(g, body)
    moved = struct.unpack("<f", g.p.read(geom + 0xc, 4))[0] - car0
    mid = None if P is None else P.mean(0)
    print("%s: arrived %s, car moved %+.0f cm, 47 y %.0f (was %.0f), body middle %s, dragging %s, elev %s" % (
          tag, arrived, moved, hp[1], y0, None if mid is None else np.round(mid), bool(g.p.u32(h + 0x3034) & DRAG), e))
    checks[tag + ": the car went > 900 cm with 47"] = arrived and abs(moved) > 900 and abs(hp[1] - y0) > 900
    checks[tag + ": body particles finite"] = P is not None and bool(np.isfinite(P).all())
    checks[tag + ": the body arrived with 47 (height within 80 cm, within 250 cm of him)"] = (mid is not None
        and np.isfinite(mid).all() and abs(mid[1] - hp[1]) < 80 and float(np.linalg.norm((mid - hp)[[0, 2]])) < 250)
    checks[tag + ": 47 still drags it (re-grabbed after the press)"] = bool(g.p.u32(h + 0x3034) & DRAG) and e[2] > e0[2]
    checks[tag + ": it was carried (> 50 frames)"] = e[3] - e0[3] > 50
    g.remote.call(g.p.u32(g.p.u32(h) + 0x934), (0,), this=h); g.advance(3.0)
    P2 = rgt.particles(g, body)
    low = None if P2 is None else float(P2[:, 1].min())
    print("%s: 3 s after letting go, lowest particle %s (47 feet %.0f)" % (tag, None if low is None else round(low), g.hero_pos()[1]))
    checks[tag + ": let go, it stays on the car floor"] = low is not None and np.isfinite(low) and low > g.hero_pos()[1] - 50

def main():
    stock = STOCK
    path, rel = headless.cached_level("C1_HongKong", build, key=("elevator_body_ride", CAR),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), os.path.join(TOOLS, "re", "testcopy.py")])
    checks = {}
    try:
        for attempt in range(3):                 # a fresh game after a setup flake (never after a feature check)
            g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["invisible 1", "god 1"], timeout=300, plugins=[ASI])
            call = lambda n, *a: g.plugin_call(ASI, n, a)
            try:
                try: h, house, geom, body, levs = setup(g, call, stock)
                except SetupError as ex:
                    print("setup flake (%s): a fresh game" % ex); continue
                ride(g, h, house, geom, body, levs, True, checks)
                # back up: the body is taken again where it lies, then the same press to the top stop
                g.remote.call(g.p.u32(g.p.u32(h) + 0x934), (body,), this=h); g.advance(1.0)
                ride(g, h, house, geom, body, levs, False, checks)
                checks["game alive"] = g.alive()
                break
            finally:
                g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    for k, v in checks.items(): print("  %-70s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
