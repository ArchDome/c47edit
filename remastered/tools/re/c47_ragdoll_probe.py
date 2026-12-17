"""Probe: C47's ragdoll particle layout at runtime (re-h2-ragdoll.md section 4/5).

Kills a C1_4 guard headless the shot way (BecomeRagDoll, a push), then reads TLO vfunc 0x240("RagDoll") = the
routine's state = CRagDoll, CRagDoll+0x14 = ConstrainedParticleSystem (+4 asleep, +0xf particles, +0x28 count), each
particle 0x39 bytes. Prints the particles while falling and after rest, and the state fields.

python re/c47_ragdoll_probe.py [level] [guard name]"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import numpy as np
import headless
import test_checkpoint as tc
import test_saves_all_levels as al
from c47_ragdoll_find import ragdoll_kill

RAGDOLL_NAME = b"ZIKLNKOBJ_RagDoll\0"

def cragdoll(g, t, verbose=False):
    """TLO vfunc 0x240(name) (thiscall, ret 4) = the named routine's state object (vfunc 0x23c(name) = the routine,
    found by comparing routine+0x20 with the name, HitmanDlc 0xfd63e10) -> CRagDoll; +0x14 = the CPS."""
    for nm in (b"ZIKLNKOBJ_RagDoll\0", b"RagDoll\0"):
        s = g.remote.alloc(nm)
        r = g.remote.call(g.p.u32(g.p.u32(t) + 0x23c), (s,), this=t)
        rd = g.remote.call(g.p.u32(g.p.u32(t) + 0x240), (s,), this=t)
        if verbose: print("  name %s: routine %x state %x%s" % (nm[:-1].decode(), r, rd, (" routine+0x20 '%s'" % g.p.cstr(g.p.u32(r + 0x20), 40)) if r else ""))
        if rd: return r, rd, g.p.u32(rd + 0x14)
    return 0, 0, 0

def particles(g, cps):
    n = struct.unpack("<i", g.p.read(cps + 0x28, 4))[0]; arr = g.p.u32(cps + 0xf)
    out = []
    for i in range(max(0, min(n, 64))):
        b = g.p.read(arr + i * 0x39, 0x39)
        f = struct.unpack_from("<14f", b, 0)
        out.append({"prev": f[0:3], "pos": f[3:6], "old": f[6:9], "acc": f[9:12], "f30": f[12], "f34": f[13], "use": b[0x38]})
    return n, out

def state(g, rd, cps):
    b = g.p.read(rd, 0x1c0)
    return {"on40": b[0x40], "sim41": b[0x41], "res42": b[0x42], "settled43": b[0x43],
            "frames44": struct.unpack_from("<i", b, 0x44)[0], "f48": struct.unpack_from("<f", b, 0x48)[0],
            "f4c": struct.unpack_from("<f", b, 0x4c)[0], "drag50": b[0x50], "still1b4": struct.unpack_from("<i", b, 0x1b4)[0],
            "cps_asleep4": g.p.read(cps + 4, 1)[0]}

def main():
    level = sys.argv[1] if len(sys.argv) > 1 else "C1_4"
    who = sys.argv[2] if len(sys.argv) > 2 else "AsianBodyguard_YoungGardenPtrl"
    g = headless.Game(level, cmds=["god 1", "invisible 1"], lock=True, timeout=240)
    try:
        cs = tc.chars(g); t = cs[who]
        print("victim", who, hex(t), "pos", np.round(g.char_pos(t)))
        r, rd, cps = cragdoll(g, t, True)
        print("before death: routine %x CRagDoll %x CPS %x" % (r, rd, cps))
        ragdoll_kill(g, t, (0.0, 0.0, 300.0))
        for k, secs in enumerate([0.1, 0.5, 1.0, 2.0, 4.0, 8.0]):
            tc.run(g, secs if k == 0 else secs - [0.1, 0.5, 1.0, 2.0, 4.0, 8.0][k - 1])
            r, rd, cps = cragdoll(g, t, k == 0)
            if not cps: print("t=%.1f no CPS (routine %x, CRagDoll %x)" % (secs, r, rd)); continue
            n, ps = particles(g, cps)
            print("t=%.1f n=%d %s body %s" % (secs, n, state(g, rd, cps), np.round(g.char_pos(t))))
            for i, p in enumerate(ps[:n]):
                if k in (0, 5) or i < 2:
                    print("   %2d use %d pos %s old %s prev %s acc %s f30 %.3f f34 %.3f" % (i, p["use"], np.round(p["pos"], 1),
                          np.round(p["old"], 1), np.round(p["prev"], 1), np.round(p["acc"], 2), p["f30"], p["f34"]))
    finally:
        g.close()

if __name__ == "__main__":
    main()
