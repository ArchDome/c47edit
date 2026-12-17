"""Probe (fp-jitter, steady head): which way is 47's face in the model's own axes, and how do they relate to his world
heading matrix (hero+0x8c4, rows = forward / up / right)?  Final deformed points: buffer at hero+0x64, 12 bytes each; head
render points are 251..543 (re-model-fidelity.md)."""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
os.environ["C47_CRASHLOG"] = "0"

def main():
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[])
    try:
        g.advance(3)
        h = g.hero()
        skin = g.p.u32(h + 0x1f6); arr = g.p.u32(skin + 0x18); n = g.p.u32(h + 0x5c)
        print("points", n, "buffer", hex(g.p.u32(h + 0x64)))
        pts = struct.unpack("<%df" % (3 * 544), g.p.read(g.p.u32(h + 0x64), 12 * 544))
        head = [pts[3 * i:3 * i + 3] for i in range(251, 544)]
        c = [sum(p[k] for p in head) / len(head) for k in range(3)]
        b6 = struct.unpack("<3f", g.p.read(arr + 6 * 0x30, 12))
        print("head centroid", [round(x, 1) for x in c], "bone 6 origin", [round(x, 1) for x in b6], "offset", [round(c[k] - b6[k], 1) for k in range(3)])
        for k, name in enumerate("xyz"):
            vs = [p[k] for p in head]; print("  head %s: %.1f .. %.1f" % (name, min(vs), max(vs)))
        m = struct.unpack("<9f", g.p.read(h + 0x8c4, 36))
        f, u, r = m[0:3], m[3:6], m[6:9]
        cr = (f[1] * u[2] - f[2] * u[1], f[2] * u[0] - f[0] * u[2], f[0] * u[1] - f[1] * u[0])
        print("hero rows fwd", [round(x, 2) for x in f], "up", [round(x, 2) for x in u], "right", [round(x, 2) for x in r], "fwd x up", [round(x, 2) for x in cr])
        print("hero yaw (rad)", g.hero_yaw(), "= atan2(fwd.z, fwd.x)", math.atan2(f[2], f[0]))
        # also where the right hand's gun-side / arm bones are: bone 8 vs 15 x sign
        print("model x of bone 8 (arm A) %.1f, bone 15 (arm B) %.1f" % (struct.unpack("<f", g.p.read(arr + 8 * 0x30, 4))[0], struct.unpack("<f", g.p.read(arr + 15 * 0x30, 4))[0]))
    finally:
        g.close()

if __name__ == "__main__":
    main()
