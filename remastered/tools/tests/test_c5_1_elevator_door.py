"""Automated headless test: C5_1's elevator door closes faster (owner, playtest 030: 47 sent the car up from inside and
stepped out before the doors shut, so the stairway under the shaft opened without the CIA agent).

C5_1 (direct load), c47menu loaded: the car LiftA (under C5-1_Elevator) and its SlidingDoor SDoor01 are found the
plugin's way (component records -> ZGEOM_ElevatorHouse / ZGROUP_SlidingDoor objects); the door's slide time (+0xc,
seconds; stock 0.78) must be elevator.rs C5_1_DOOR_S (0.35) 12 s in. `--stock`: without the plugin (expect 0.78).
The game runs with C47MENU_DOOR_EARLY=1: each 47's first look for the car doors sees nothing, as when 47 is there
before the elevator's records (full run 12-24, busy PC: the door stayed 0.78 because that look was never repeated).
So the door must be fast after a second look ~2 s (real time) later, and c47menu_elev[14] (looks) must be >= 2.
MUTATE C47MENU_DOOR_ONCE=1 (the old one look per 47) -> red.
"""
import os, sys, struct, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

MUTATE = [("no_plugin", "c47menu"), ("env", "C47MENU_DOOR_ONCE", "1")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
VC, VDOOR, VHOUSE = 0x0febc95c, 0x0feb04f4, 0x0feb0598      # HitmanDlc at its preferred base 0x0fcc0000

def looks(g):
    """c47menu_elev[14]: looks for the car doors by the current 47 (0 = export missing)."""
    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
    a = g.remote.call(k, (g.plugin_handles[ASI], g.remote.alloc(b"c47menu_elev\x00")))
    return g.p.u32(a + 4 * 14) if a else 0

def main():
    stock = "--stock" in sys.argv
    os.environ["C47MENU_DOOR_EARLY"] = "1"
    g = headless.Game("C5_Sanitarium/C5_1.zip", lock=True, cmds=["god 1", "invisible 1"], timeout=120,
                      plugins=[] if stock else [ASI])
    times = []; n = 0
    try:
        g.advance(12)
        t0 = time.time()                                 # the plugin looks every 2 s of REAL time: give it 3 looks
        while not stock and time.time() - t0 < 7: g.advance(1)
        n = 0 if stock else looks(g)
        rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000
        nm = lambda p: g.p.read(g.p.u32(p + 0x34), 40).split(b"\0")[0]
        raw = g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4)
        for (p,) in struct.iter_unpack("<I", raw):
            if p in (0, 0xffffffff): continue
            try:
                if g.p.u32(p) != VC + rb: continue
                d = g.p.u32(p + 8)
                if g.p.u32(d) != VDOOR + rb: continue
                room = g.p.u32(g.p.u32(d + 8) + 0x44)
                if nm(room) != b"LiftA" or not nm(g.p.u32(room + 0x44)).startswith(b"C5-1"): continue
                times.append(round(struct.unpack("<f", g.p.read(d + 0xc, 4))[0], 2))
            except OSError: continue
    finally:
        g.close()
    want = 0.78 if stock else 0.35
    print("C5_1 LiftA door slide time(s): %s (want %.2f); looks by this 47: %d (want >= 2: the early one + a real one)"
          % (times, want, n))
    ok = bool(times) and all(t == want for t in times) and (stock or n >= 2)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
