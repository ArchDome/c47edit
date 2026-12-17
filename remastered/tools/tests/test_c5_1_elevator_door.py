"""Automated headless test: C5_1's elevator door closes faster (owner, playtest 030: 47 sent the car up from inside and
stepped out before the doors shut, so the stairway under the shaft opened without the CIA agent).

C5_1 (direct load), c47menu loaded: the car LiftA (under C5-1_Elevator) and its SlidingDoor SDoor01 are found the
plugin's way (component records -> ZGEOM_ElevatorHouse / ZGROUP_SlidingDoor objects); the door's slide time (+0xc,
seconds; stock 0.78) must be elevator.rs C5_1_DOOR_S (0.35) 12 s in. `--stock`: without the plugin (expect 0.78).
"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
VC, VDOOR, VHOUSE = 0x0febc95c, 0x0feb04f4, 0x0feb0598      # HitmanDlc at its preferred base 0x0fcc0000

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C5_Sanitarium/C5_1.zip", lock=True, cmds=["god 1", "invisible 1"], timeout=120,
                      plugins=[] if stock else [ASI])
    times = []
    try:
        g.advance(12)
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
    print("C5_1 LiftA door slide time(s): %s (want %.2f)" % (times, want))
    ok = bool(times) and all(t == want for t in times)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
