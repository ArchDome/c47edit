"""Draw distance (007 notes: "outside Lee Hong's restaurant, distant grey objects pop in and out down the street").
C1_2: the gameplay camera (MouseConCam, by name in the object table) - its doubles / floats that look like the ZCAMERA
members (Near 0.1, Far, fog near / far), and the console variables r_fog_far / r_fog_near / r_fog_near_far_override.
python tools/scratch/mv_drawdist.py [LEVEL]"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
lvl = sys.argv[1] if len(sys.argv) > 1 else "C1_HongKong/C1_2.zip"
g = headless.Game(lvl, lock=True, cmds=["god 1", "invisible 1"])
try:
    g.advance(2)
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    cams = []
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        try:
            if g.p.cstr(g.p.u32(int(p) + 0x34), 16) == "MouseConCam": cams.append(int(p))
        except OSError: pass
    for cam in cams[:1]:
        d = g.p.read(cam, 0x600)
        for o in range(0, 0x600 - 8):
            v = struct.unpack_from("<d", d, o)[0]
            if v in (0.1,) or (500 <= v <= 100000 and v == int(v)): print("cam %#x +%#x double %g" % (cam, o, v))
        for o in range(0, 0x600 - 4, 1):
            v = struct.unpack_from("<f", d, o)[0]
            if 500 <= v <= 100000 and abs(v - round(v)) < 1e-3: print("cam +%#x float %g" % (o, v))
    cam = cams[0]
    print("fog enabled %d near %g far %g; FOV %g" % (struct.unpack("<i", g.p.read(cam + 0x1ba, 4))[0],
          *struct.unpack("<2f", g.p.read(cam + 0x1be, 8)), struct.unpack("<d", g.p.read(cam + 0x1a2, 8))[0]))
    out = os.path.join(HERE, "drawdist"); os.makedirs(out, exist_ok=True)
    from PIL import Image
    hero = g.hero(); pos = g.hero_pos(); fars = [float(x) for x in os.environ.get("FARS", "6000,12000").split(",")]
    import math
    for k in range(8):
        a = math.radians(45 * k); c, s_ = math.cos(a), math.sin(a)
        M0 = np.array(struct.unpack("<9f", g.p.read(hero + 0x8c4, 36))).reshape(3, 3) if k == 0 else M0
        R = np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]])
        m = tuple((R @ M0).reshape(-1))                    # turned about world up from his start facing
        bm = g.remote.alloc(struct.pack("<9f", *m) + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
        g.remote.call(g.p.u32(g.p.u32(hero) + 0x5a0), (bm, bp), this=hero); g.advance(1.5)
        shots = []
        for far in fars:
            g.p.write(cam + 0x186, struct.pack("<d", far)); g.step(4)
            t0 = __import__("time").perf_counter(); g.step(20); ms = (__import__("time").perf_counter() - t0) * 1000 / 20
            f = os.path.join(out, "%s_h%d_far%d.png" % (os.path.basename(lvl)[:4], 45 * k, far)); g.shot(f)
            shots.append((far, ms, np.asarray(Image.open(f).convert("L"), np.int16)))
        diff = (np.abs(shots[0][2] - shots[-1][2]) > 12).mean() * 100
        print("heading %3d: %.2f %% of pixels differ between Far %g and %g; ms/frame %s" % (45 * k, diff, fars[0], fars[-1],
              ", ".join("%.1f" % x[1] for x in shots)))
finally:
    g.close()
