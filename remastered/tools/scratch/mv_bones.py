"""47's bones (for first person following his head). Blood Money's link object (ReHitman Glacier/IK/ZLNKOBJ.h, reference
only) has GetBoneMatPos(mat, pos, bone) 8 virtual slots before GetFocusMatPos(mat, pos); C47's player vfunc 0x520 (the
scope's "head" call) looks like the latter, so 0x500 may be the former. C1_2: call VF (env, default 0x500) on 47 for
bones 0..N, standing and crouched; print positions relative to his feet.  python tools/scratch/mv_bones.py"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
VF = int(os.environ.get("VF", "0x500"), 16); N = int(os.environ.get("N", "32"))
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"])
try:
    g.advance(2)
    hero = g.hero(); fn = g.p.u32(g.p.u32(hero) + VF)
    print("vfunc %#x -> %#x (HitmanDlc %#x)" % (VF, fn, fn - g.p.modules()["hitmandlc.dlc"] + 0x0fcc0000))
    mat = g.remote.alloc(bytes(0x100)); pos = g.remote.alloc(bytes(16))
    def bones(tag):
        f = g.hero_pos(); rows = []
        for b in range(N):
            g.p.write(pos, bytes(12))
            g.remote.call(fn, (mat, pos, b), this=hero)
            p = struct.unpack("<3f", g.p.read(pos, 12))
            rows.append("%d:(%.0f,%.0f,%.0f)" % (b, p[0] - f[0], p[1] - f[1], p[2] - f[2]))
        print(tag, " ".join(rows))
    bones("stand")
    g.key_down("sneak"); g.advance(1.5); bones("crouch"); g.key_up("sneak")
finally:
    g.close()
