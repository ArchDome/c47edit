"""Scratch: the gameplay camera (MouseConCam) in a running mission: find it by name in the engine's object table,
dump its floats (to spot follow distance / height), and its world position next to 47's, before/after 47 turns."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"])
try:
    g.advance(2)
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    cams = {}
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            nm = g.p.cstr(g.p.u32(p + 0x34), 32)
        except OSError: continue
        if nm in ("MouseConCam", "NewFollowCamera", "ScopeCamera", "OverviewCamera"): cams[nm] = p
    print({k: hex(v) for k, v in cams.items()})
    cam = cams["MouseConCam"]
    def floats(p, n=0x400):
        b = g.p.read(p, n)
        return [(o, struct.unpack_from("<f", b, o)[0]) for o in range(0, n - 3)]
    hero = np.array(g.hero_pos())
    print("47 at", np.round(hero))
    # any float triple in the camera near 47 (within 6 m) = a world position
    b = g.p.read(cam, 0x1000)
    for o in range(0, 0x1000 - 12):
        v = np.array(struct.unpack_from("<3f", b, o))
        if np.all(np.isfinite(v)) and np.linalg.norm(v - hero) < 600 and np.linalg.norm(v) > 100:
            print("   +%03x  %s  (%.0f cm from 47)" % (o, np.round(v, 1), np.linalg.norm(v - hero)))
    f0 = dict(floats(cam, 0x1000))
    g.turn(400); g.step(30)
    f1 = dict(floats(cam, 0x1000))
    print("changed after a turn:", [(hex(o), round(f0[o], 2), round(f1[o], 2)) for o in range(0, 0x1000 - 3, 1)
                                    if o % 1 == 0 and np.isfinite(f0[o]) and np.isfinite(f1[o]) and abs(f0[o] - f1[o]) > 1e-3
                                    and abs(f0[o]) < 1e5 and abs(f1[o]) < 1e5 and o % 4 in (0, 1, 2, 3)][:60])
finally:
    g.close()
