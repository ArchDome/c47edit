"""Automated headless test: a body keeps falling until it lies on the ground, in bullet time and at high frame rates
(playtest 004: "bodies shot in slow-mo freeze in mid-air: gravity must always apply", "high-fps bugs (physics?)";
c47turn Ragdoll section, c47turn.ini [Physics] RagdollTime=1).

The body simulation (HitmanDlc 0xfe59660, the Verlet particle body of Engine\\Dynamics) puts a body to sleep (+0x43 = 1,
frozen where it is, also in mid-air) when a step counter (+0x44, 1000 when woken) runs out or the motion energy stays
under a threshold that grows 0.2 % per FRAME for 20 frames - all per frame, so at 165 fps in bullet time (time scale
0.1) 1000 frames are 0.6 s of game time.
Set-up: C1_2, the nearest NPC gets the scripts' own BecomeRagDoll(px, py, pz, dx, dy, dz, force) native (0xfe009f0:
thiscall on the NPC, one pointer to the 7 floats; it enables his "ZIKLNKOBJ_RagDoll" component and sends it
"RagDollHit") with an upward push at his chest: he goes limp, is thrown up, then falls. A test-only stub at the body
update's entry records the body object; its 16 particles ([[obj+0x14]+0xf], 0x39 bytes each, position +0xc) give its
height above the ground.
  A  30 fps, time scale 1: the reference.
  B  lockstep at 165 fps, time scale 0.1 (the owner's bullet time), 3 s of game time.
  C  lockstep at 300 fps, time scale 1, 3 s.
  D  as B with the plugin's 64-slot body table first filled with stale bodies (c47turn_ragdoll_fill), as a long
     session leaves it (playtest 006 "some guards still float": a full table made live bodies evict each other).
Pass = B and C end as low as A (highest particle within 30 cm of A's end height) and never went to sleep higher than
30 cm above A's end, the push throws all three about as high (peak within 25 % of A's: the same simulation), and in B
the body is drawn moving on > 80 % of 60 frames in a row (the plugin steps it in 0.025 s game-time steps = every ~41
frames there, and draws it blended between steps). --stock: without c47turn (expected FAIL).   exit 0 = pass
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
RUN_ALONE = "timing"  # long lockstep runs
MUTATE = [("ini", "c47turn", "Physics", "RagdollTime", "0")]   # tests/mutate.py (c47turn lib.rs:1636 RD_ON; audit batch 9)
PB = 0x0fcc0000
RD_UPDATE = 0x0fe59660                        # the body update (its entry: push ebp; mov ebp,esp; sub esp,0x180)
RD_ORIG = bytes.fromhex("558bec81ec80010000")
RAGDOLL = 0x0fe009f0                          # script native BecomeRagDoll(px, py, pz, dx, dy, dz, force)
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
PUSH = float(os.environ.get("PUSH", "20"))
SECS = float(os.environ.get("SECS", "4"))
DIR = [float(x) for x in os.environ.get("DIR", "0.3,1,0").split(",")]
RESULT = {}

def run(stock, fps, scale, game_secs, fill=False):
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"],
                      plugins=[] if stock else [os.path.join(PL, "c47turn.asi")])
    try:
        g.advance(1.5)
        dlc = g.p.modules()["hitmandlc.dlc"]
        hero = g.hero(); h = np.array(g.hero_pos())
        npc = min((t for t in g.characters() if t != hero), key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
        root = np.array(g.char_pos(npc)); ground = root[1]
        site = RD_UPDATE - PB + dlc                                              # test-only: record the body object
        assert g.p.read(site, 9) == RD_ORIG, "body update differs"
        buf = g.remote.alloc(bytes(16))
        code = b"\x89\x0d" + struct.pack("<I", buf) + b"\xff\x05" + struct.pack("<I", buf + 4) + RD_ORIG
        stub = g.remote.alloc(code + bytes(5)); j = stub + len(code)
        g.patch_memory(j, b"\xe9" + struct.pack("<i", site + 9 - (j + 5)))
        g.patch_memory(site, b"\xe9" + struct.pack("<i", stub - (site + 5)) + b"\x90" * 4)
        si = g.sysinterface()
        g.p.write(g._vdt, struct.pack("<d", 1.0 / fps)); g.p.write(si + 0x398d, struct.pack("<f", scale)); g.step(2)
        if fill and not stock:                                                   # the table full of stale bodies
            from pe_util import Bin
            asi = os.path.join(PL, "c47turn.asi"); b = Bin(asi)
            g.remote.call(g.p.modules()["c47turn.asi"] + b.exports["c47turn_ragdoll_fill"] - b.base, ())
        args = g.remote.alloc(struct.pack("<7f", root[0], root[1] + 100.0, root[2], DIR[0], DIR[1], DIR[2], PUSH))
        t0 = g.time()
        g.remote.call(RAGDOLL - PB + dlc, (args,), this=npc)
        g.step(1)
        body = g.p.u32(buf) if g.p.u32(buf + 4) else 0
        if not body: return [], None, 0
        trace = []; slept = None
        smooth = None
        if fps == 165 and scale < 1:                                              # 60 frames in a row early in the flight
            g.step(int(fps * 0.02 / scale))
            parts = g.p.u32(g.p.u32(body + 0x14) + 0xf); seen = []
            for _ in range(60):
                g.step(1); seen.append(max(struct.unpack("<f", g.p.read(parts + 0x39 * k + 0x10, 4))[0] for k in range(16)))
            smooth = sum(1 for a, b in zip(seen, seen[1:]) if a != b) / 59.0
            RESULT["smooth"] = smooth
        per = max(1, int(round(fps * float(os.environ.get("SAMPLE", "0.05")) / scale)))   # ~20 samples per game second
        while g.time() - t0 < game_secs:
            g.step(per)
            parts = g.p.u32(g.p.u32(body + 0x14) + 0xf)
            ys = [struct.unpack("<f", g.p.read(parts + 0x39 * k + 0x10, 4))[0] for k in range(16)]
            asleep = g.p.read(body + 0x43, 1)[0]
            top = max(ys) - ground
            trace.append((g.time() - t0, top, asleep))
            if asleep and slept is None: slept = (g.time() - t0, top)
        return trace, slept, body
    finally:
        g.close()

def main():
    stock = "--stock" in sys.argv
    names = ("A 30 fps x1", "B 165 fps bullet time x0.1", "C 300 fps x1", "D as B, the plugin's body table full")
    runs = dict(zip(names, (run(stock, 30, 1.0, SECS), run(stock, 165, 0.1, SECS), run(stock, 300, 1.0, SECS),
                            run(stock, 165, 0.1, SECS, fill=True))))
    for name, (t, s, b) in runs.items():
        pts = [t[int(i * (len(t) - 1) / 8)] for i in range(9)] if t else []
        peak = max(x[1] for x in t) if t else -1
        print("%s: body %s, peak %.0f cm; highest particle above ground: %s; asleep at %s" % (
            name, hex(b), peak, ", ".join("%.2fs %.0f%s" % (x, y, "z" if z else "") for x, y, z in pts),
            "%.2f s game time, %.0f cm up" % s if s else "never"))
    ta = runs[names[0]][0]
    ok = bool(ta) and max(x[1] for x in ta) > 60                                  # the push really threw him up
    if ok:
        end = ta[-1][1]
        for k in names[1:]:
            t, s, _ = runs[k]
            ok = ok and bool(t) and abs(t[-1][1] - end) < 30 and (s is None or s[1] < end + 30)
            ok = ok and abs(max(x[1] for x in t) - max(x[1] for x in ta)) < 0.25 * max(x[1] for x in ta)
        print("end heights: A %.0f cm, B %.0f cm, C %.0f cm, D %.0f cm" % tuple(runs[k][0][-1][1] if runs[k][0] else -1 for k in names))
        sm = RESULT.get("smooth")
        print("B drawn smoothly: the body moved on %.0f %% of 60 frames in a row in flight (steps alone: 1 in 41)" % (100 * (sm or 0)))
        ok = ok and sm is not None and sm > 0.8
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
