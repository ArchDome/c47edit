"""Automated headless test: no save while an elevator car moves (c47menu elevator.rs + saves.rs, feature
elevator_body_ride; owner rule 2026-12-09: an edge case a quick player action resolves -> refuse the save and say why).
A body or a character saved mid-shaft is restored in the shaft with the car back at its stop.

C1_4 by the real route (as test_saves_falling), Easy (unlimited quicksaves), god + keep_alive. 47 is put in the
basement Shaft04 car (test_elevator_body_ride's spot) and the car is sent to its lowest stop (ZGEOM_ElevatorHouse
move-to 0x0fccb620, what the panel's ReqMoveTo ends in). While it moves: F5 -> refused with "Can't save while the
elevator is moving" (sv_msg 18), c47menu_elev[4] + 1, no quicksave file written. After it stops: F5 -> "Quicksaved"
and the file is written.
  --stock   feature off (c47menu_el_set(0)) = expected FAIL: F5 saves mid-shaft
Muted, off-screen, posted keys only, mouse untouched. RUN_ALONE (saves folder). Exit 0 = PASS."""
import os, struct, sys, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc, test_saves as ts, test_saves_all_levels as al
from test_saves_falling import quicksave_mtime
from test_elevator_body_ride import CAR, MOVE_TO, houses, name, elev

RUN_ALONE = True
ASI = tc.ASI
# the module switch (tests/mutate.py const): c47menu_el_set(0) (= --stock; the test sets it at run time, so an ini
# sabotage would be dead)
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]
MSG_QUICK, MSG_ELEVATOR = 12, 18

def main():
    stock = STOCK
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1", "invisible 1"], lock=True, timeout=300, own_profile=True, plugins=[ASI])
    call = lambda n, *a: g.plugin_call(ASI, n, a)
    checks = {}
    def msg(): return call("c47menu_sv_msg") & 0xff
    def f5():
        m0 = quicksave_mtime(); g.press("f5"); tc.run(g, 1.0)
        return msg(), quicksave_mtime() > m0
    try:
        al.to_level(g, al.ROW["C1_4"], True)
        tc.keep_alive(g, hp=5000)
        call("c47menu_sv_set_difficulty", 0)
        call("c47menu_el_set", 0 if stock else 1)
        tc.run(g, 3.0); g._hero = 0
        h = g.hero()
        tc.move(g, h, CAR); tc.run(g, 2.0)
        room = g.p.u32(g.p.u32(h + 0x44) + 0x44)
        hs = [o for o in houses(g) if g.p.u32(o + 8) == room]
        print("47 at %s in %s; cars found by the plugin %d" % (np.round(g.hero_pos()), name(g, room), elev(g)[0]))
        checks["47 is in the Shaft04 car"] = bool(hs)
        if not hs: raise RuntimeError("47 is not in an elevator car")
        house = hs[0]; geom = g.p.u32(house + 8)
        tab = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        levs = []
        for o in (int(x) for x in tab[(tab != 0) & (tab != 0xffffffff)]):
            try:
                if name(g, o).startswith("LevDef_") and "Shaft04" in name(g, g.p.u32(o + 0x44)): levs.append(o)
            except Exception: pass
        m, wrote = f5()
        print("before the ride: F5 -> message %d, file written %s" % (m, wrote))
        checks["at rest: F5 saves"] = m == MSG_QUICK and wrote
        tgt = min(levs, key=lambda o: struct.unpack("<f", g.p.read(o + 0xc, 4))[0])
        car0 = struct.unpack("<f", g.p.read(geom + 0xc, 4))[0]
        g.remote.call(g.p.modules()["hitmandlc.dlc"] + MOVE_TO - 0x0fcc0000, (tgt,), this=house)
        tc.run(g, 2.5)
        st = g.p.u32(house + 0x4c); cy = struct.unpack("<f", g.p.read(geom + 0xc, 4))[0]
        r0 = elev(g)[4]
        m, wrote = f5()
        e = elev(g)
        print("riding (car state %d, %+.0f cm): F5 -> message %d, file written %s, refusals %d -> %d, moving flag %d" % (
              st, cy - car0, m, wrote, r0, e[4], e[1]))
        checks["riding: the car is moving"] = st != 0
        checks["riding: F5 refused with the elevator message"] = m == MSG_ELEVATOR and e[4] == r0 + 1
        checks["riding: no quicksave written"] = not wrote
        for _ in range(60):
            tc.run(g, 0.5)
            if g.p.u32(house + 0x4c) == 0: break
        tc.run(g, 1.0)
        moved = struct.unpack("<f", g.p.read(geom + 0xc, 4))[0] - car0
        m, wrote = f5()
        print("arrived (car %+.0f cm, state %d): F5 -> message %d, file written %s" % (moved, g.p.u32(house + 0x4c), m, wrote))
        checks["arrived: the car went down > 900 cm"] = moved < -900
        checks["arrived: F5 saves"] = m == MSG_QUICK and wrote
        checks["game alive"] = g.alive()
    finally:
        g.close()
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-60s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
