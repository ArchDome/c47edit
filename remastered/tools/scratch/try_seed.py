"""Scratch: with deterministic=1/30, is the RNG state at a given game time the same in two runs?"""
import os, sys, struct, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re"))
import headless

def run(det):
    g = headless.Game("C1_4", cmds=["god 1"], deterministic=det)
    try:
        si = g.sysinterface(); out = {}
        t0 = time.time()
        while time.time() - t0 < 4:
            raw = g.p.read(si + 0x37c5, 8); st = g.p.u32(si + headless.RNG_STATE)
            t = struct.unpack("<d", raw)[0]; hi = struct.unpack("<II", raw)[1]
            if st != hi:                                   # skip reads taken right after the per-frame reseed
                out.setdefault(round(t, 4), set()).add(st)
        return out
    finally:
        g.close()

for det in (1 / 30.0, None):
    a, b = run(det), run(det)
    common = sorted(set(a) & set(b))
    same = sum(bool(a[t] & b[t]) for t in common)
    print("deterministic=%s: %d frames in common, %d share an RNG state, %d don't %s" %
          (det, len(common), same, len(common) - same, [(t, a[t], b[t]) for t in common if not a[t] & b[t]][:3]))
