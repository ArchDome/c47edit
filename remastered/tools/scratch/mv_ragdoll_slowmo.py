"""WIP PROBE (not a test yet: Die-native kills never start the particle body - needs a projectile kill).
Automated headless test: a body keeps falling until it lies on the ground, also in bullet time at high frame rates
(playtest 004: "bodies shot in slow-mo freeze in mid-air: gravity must always apply"; c47turn Ragdoll section,
c47turn.ini [Physics] RagdollTime=1).

The body simulation (HitmanDlc 0xfe59660, the Verlet particle body of Engine\\Dynamics - also what a dragged body hangs
from 47's hands with) puts a body to sleep (+0x43 = 1, frozen where it is) when a step counter (+0x44, 1000 when woken)
runs out or the motion energy stays under a threshold that grows 0.2 % per FRAME for 20 frames - all per frame: at
165 fps in bullet time (time scale 0.1) 1000 frames are 0.6 s of game time, and the threshold is x27 after 1 s.
C1_2: the nearest NPC killed (the scripts' Die native), 47 drags him (hero vfunc 0x934(body)) and walks back 1 s, then
drops him (vfunc 0x934(0)) - the body falls from 47's hands. Run A: 30 fps, time scale 1 (the reference). Run B: the
drop at 165 fps with time scale 0.1 (the owner's bullet time), followed for 3 s of game time. A test-only stub at the
update's entry records the body; its 16 particles ([[rd+0x14]+0xf], 0x39 bytes each, position at +0xc) give its height.
Pass = in B the body ends as low as in A (highest particle within 25 cm) and did not go to sleep higher up.
--stock: without c47turn (expected FAIL).   exit 0 = pass
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
RUN_ALONE = True      # long lockstep run
PB = 0x0fcc0000
RD_UPDATE = 0x0fe59660
RD_ORIG = bytes.fromhex("558bec81ec80010000")      # push ebp; mov ebp,esp; sub esp,0x180
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")

def run(stock, fps, scale, game_secs):
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"],
                      plugins=[] if stock else [os.path.join(PL, "c47turn.asi")])
    try:
        g.advance(1.5)
        dlc = g.p.modules()["hitmandlc.dlc"]; site = RD_UPDATE - PB + dlc
        assert g.p.read(site, 9) == RD_ORIG, "body update differs"
        buf = g.remote.alloc(bytes(16))
        code = b"\x89\x0d" + struct.pack("<I", buf) + b"\xff\x05" + struct.pack("<I", buf + 4) + RD_ORIG   # mov [buf],ecx; inc [buf+4]
        stub = g.remote.alloc(code + bytes(5)); j = stub + len(code)
        g.patch_memory(j, b"\xe9" + struct.pack("<i", site + 9 - (j + 5)))
        g.patch_memory(site, b"\xe9" + struct.pack("<i", stub - (site + 5)) + b"\x90" * 4)
        hero = g.hero(); h = np.array(g.hero_pos())
        npc = min((t for t in g.characters() if t != hero), key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
        g.remote.call(dlc + (0xfe009c0 - PB), (), this=npc)                       # Die native
        g.advance(3.0)
        root = np.array(g.char_pos(npc))
        m = g.p.read(hero + 0x8c4, 36)
        bm = g.remote.alloc(m + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *(root + np.array([25.0, 10.0, 0.0]))) + bytes(4))
        g.remote.call(g.p.u32(g.p.u32(hero) + 0x5a0), (bm, bp), this=hero); g.advance(0.5)
        toggle = g.p.u32(g.p.u32(hero) + 0x934)
        g.remote.call(toggle, (npc,), this=hero); g.step(5)
        g.hold("back", 1.0); g.step(10)
        rd = g.p.u32(buf) if g.p.u32(buf + 4) else 0
        ground = g.hero_pos()[1]
        si = g.sysinterface()
        g.p.write(g._vdt, struct.pack("<d", 1.0 / fps)); g.p.write(si + 0x398d, struct.pack("<f", scale)); g.step(2)
        t0 = g.time()
        g.remote.call(toggle, (0,), this=hero)                                    # drop
        trace = []; slept = None
        per = max(1, int(round(fps * 0.1 / scale)))                               # ~10 samples per game second
        while rd and g.time() - t0 < game_secs:
            g.step(per)
            parts = g.p.u32(g.p.u32(rd + 0x14) + 0xf)
            ys = [struct.unpack("<f", g.p.read(parts + 0x39 * k + 0x10, 4))[0] for k in range(16)]
            asleep = g.p.read(rd + 0x43, 1)[0]
            top = max(ys) - ground
            trace.append((g.time() - t0, top, asleep))
            if asleep and slept is None: slept = (g.time() - t0, top)
        return trace, slept, rd
    finally:
        g.close()

def main():
    stock = "--stock" in sys.argv
    ta, sa, ra = run(stock, 30, 1.0, 3.0)
    tb, sb, rb = run(stock, 165, 0.1, 3.0)
    for name, t, s in (("A 30 fps, x1", ta, sa), ("B 165 fps, bullet time x0.1", tb, sb)):
        pts = [t[int(i * (len(t) - 1) / 6)] for i in range(7)] if t else []
        print("%s: highest particle above the ground: %s; asleep at %s" % (
            name, ", ".join("%.2fs %.0f cm%s" % (x, y, " (asleep)" if z else "") for x, y, z in pts),
            "%.2f s game time, %.0f cm up" % s if s else "never"))
    ok = bool(ta and tb) and abs(tb[-1][1] - ta[-1][1]) < 25 and (sb is None or sb[1] < ta[-1][1] + 25)
    print("body found A %s B %s; end height A %.0f cm, B %.0f cm" % (bool(ra), bool(rb), ta[-1][1] if ta else -1, tb[-1][1] if tb else -1))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
