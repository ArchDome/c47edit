"""Automated headless test: first person switches to third person while 47 picks something up, then back
(feature first_person, c47menu first_person.rs fp3_tick; owner request 2026-12-02, like Hitman 2 / Contracts).

C1_2, first person (F1). 47 is put next to a world item and gets the engine's pickup message (MSG_PICKUPITEM, the same
queue call 0xfd9b030 key 0x2000 the action key reaches). The camera view (export c47menu_cam[1]: 0 classic, 1 over
the shoulder, 2 first person) must leave 2 within 1 s, and be 2 again by ThirdPersonPickupMs + 3 s. The F2 mode / V
distance / H shoulder slots (c47menu_cam[0], [2], [9]) must be the same afterwards. Ladders: state bit 0x400 (set by the test) does the same, and the view returns when it clears; then the exact signal: C1_2's sewer ladder guide is put into hero+0x2efe (as the grab 0xfdec310 does), the engine climbs him, and the view returns when its exit zeroes +0x2efe. Then, in third person (F1 off), a
second pickup (drop + pick up the item again) must NOT switch to first person afterwards (nothing was changed).
`--stock`: without the plugin (expected to FAIL: no first person at all).   exit 0 = pass
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "scratch"))
import headless
import numpy as np

RUN_ALONE = False
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    ok = False
    try:
        import test_checkpoint as tc
        from world_items_probe import wrappers
        from item_msg_probe import send
        g.advance(2); g.press("esc"); g.advance(1)
        g.press("f1"); g.advance(2)                          # first person
        if stock: print("no c47menu: no first person"); return
        from pe_util import Bin
        b = Bin(ASI); base = g.p.modules()["c47menu.asi"] - b.base
        cam = lambda: struct.unpack("<12I", g.p.read(base + b.exports["c47menu_cam"], 48))
        pq = lambda: struct.unpack("<8I", g.p.read(base + b.exports["c47menu_pq"], 32))
        h = g.hero(); tgt = [w for w in wrappers(g) if w[3] != "ROOT"][0]
        tc.move(g, h, np.array(tgt[4], dtype=float) + np.array([0.0, 5.0, 60.0])); g.advance(1.0)
        c0 = cam(); print("before: view %d  mode %d dist %d flags %#x" % (c0[1], c0[0], c0[2], c0[9]))
        send(g, "MSG_PICKUPITEM", tgt[8])
        left = back = None
        for f in range(400):
            g.step(2); v = cam()[1]
            if left is None and v != 2: left = f * 2
            if left is not None and back is None and v == 2: back = f * 2
            if back is not None: break
        c1 = cam()
        print("pickup: left first person after %s frames, back after %s frames; pq %s" % (left, back, list(pq())[:8]))
        same = (c1[0], c1[2], c1[9]) == (c0[0], c0[2], c0[9])
        print("F2 mode / V distance / H shoulder unchanged: %s" % same)
        ok = c0[1] == 2 and left is not None and left < 40 and back is not None and c1[1] == 2 and same
        # ladder: state bit 0x400 = "Climbing Ladder" (FUN_0fdefc10); no way found to put 47 on a real ladder headless, so the
        # test sets the bit itself (every frame, as the engine would while he climbs), then clears it
        st = lambda: g.p.u32(h + 0x3034)
        w32 = lambda v: g.p.write(h + 0x3034, struct.pack("<I", v))
        lv0 = cam()[1]; left = None
        for f in range(60):
            w32(st() | 0x400); g.step(2)
            if left is None and cam()[1] != 2: left = f * 2
        mid = cam()[1]; w32(st() & ~0x400); back2 = None
        for f in range(400):
            g.step(2)
            if cam()[1] == 2: back2 = f * 2; break
        c2 = cam(); same2 = (c2[0], c2[2], c2[9]) == (c0[0], c0[2], c0[9])
        print("ladder: view %d -> %d while the bit is set (left after %s frames) -> back to %d after %s frames after it clears; F2/V/H same: %s"
              % (lv0, mid, left, c2[1], back2, same2))
        ok = ok and lv0 == 2 and mid != 2 and back2 is not None and c2[1] == 2 and same2
        # ladder, exact signal: [hero+0x2efe] = the ladder guide 47 holds (set by the grab 0xfdec310 from "T1GuideList",
        # zeroed by the climb's exit in 0xfde8c60). The test hands him C1_2's sewer ladder guide the way the grab does
        # (+0x2efe = guide, +0x2f02 = 0.5 along it); the engine's own per-frame climb then runs and its exit ends it.
        guide = None
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        for o in raw[(raw != 0) & (raw != 0xffffffff)]:
            try:
                if g.p.cstr(g.p.u32(int(o) + 0x34), 48).startswith("T1Guide_SewerLadder"): guide = int(o); break
            except Exception: pass
        v0 = cam()[1]; on = left3 = back3 = None
        if guide:
            g.p.write(h + 0x2f02, struct.pack("<d", 0.5))                 # double at +0x2f02 (the engine passes +0x2f02 / +0x2f06 as its halves)
            g.p.write(h + 0x2efe, struct.pack("<I", guide))
            for f in range(600):
                g.step(2)
                lad = g.p.u32(h + 0x2efe)
                if left3 is None and cam()[1] != 2: left3 = f * 2
                if on is None and lad == 0: on = f * 2
                if on is not None and cam()[1] == 2: back3 = f * 2; break
            if on is None: g.p.write(h + 0x2efe, struct.pack("<I", 0)); g.step(4)
        print("ladder guide %s: view %d, left first person after %s frames, climb ended (+0x2efe = 0) after %s, back to "
              "first person after %s" % (hex(guide) if guide else None, v0, left3, on, back3))
        ok = ok and guide is not None and v0 == 2 and left3 is not None and left3 < 40 and on is not None and back3 is not None
        # third person: a pickup must not drag the camera into first person afterwards
        g.press("f1"); g.advance(0.5); v1 = cam()[1]
        n6 = pq()[6]
        from item_msg_probe import inv
        w = [w for w, m in inv(g) if m == "R93Tactical"]
        ref = g.p.u32(w[0] - 4)
        send(g, "MSG_DROPITEM", ref); g.advance(1.0); send(g, "MSG_PICKUPITEM", ref)
        g.advance(5.0); v2 = cam()[1]
        print("third person (view %d): after a pickup view %d, switches %d -> %d" % (v1, v2, n6, pq()[6]))
        ok = ok and v1 != 2 and v2 == v1 and pq()[6] == n6
    finally:
        g.close()
        print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
