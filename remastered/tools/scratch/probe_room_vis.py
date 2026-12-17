"""Scratch (a2, draw distance step 1, tasks/notes/re-draw-distance.md): which C1_4 room objects change their flags
(+0x3c, the 0x0c000000 'visibility' bits seen in saves-solid.md) as 47 turns at the F12 010 spot.
Yaw sweep YAW0 + (-40..+40, step 4) with 2 s between steps; per step prints the rooms whose flags differ from the
yaw-0 step, and a screenshot test-results/room_vis/y<d>.png.
python scratch/probe_room_vis.py [--pos x,y,z] [--yaw0 deg] [--step 4] [--span 40]
"""
import os, sys, math, struct, json
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
from test_saves_drag import scene_flags

OUT = os.path.join(TOOLS, "test-results", "room_vis"); os.makedirs(OUT, exist_ok=True)
def arg(name, dflt): return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else dflt
POS = tuple(float(v) for v in arg("--pos", "-190.1,-6.0,-175.3").split(","))
YAW0 = float(arg("--yaw0", "-177.7")); STEP = int(arg("--step", "4")); SPAN = int(arg("--span", "40"))

def place(g, pos, yaw):
    h = g.hero(); c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    bm = g.remote.alloc(struct.pack("<9f", c, 0, s, 0, 1, 0, -s, 0, c) + bytes(16))
    bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h)

def objects(g):
    """name -> address for every object under the world root (as scene_flags walks it)."""
    si = g.p.u32(g._globals()["?g_pSysInterface@@3PAVZSysInterface@@A"])
    root = g.p.u32(g.p.u32(si + 0x59) + 0x10a)
    out = {}; seen = set(); stack = [root]
    while stack and len(seen) < 60000:
        o = stack.pop()
        if not o or o in seen: continue
        seen.add(o)
        try: nm = g.p.cstr(g.p.u32(o + 0x34), 48)
        except Exception: continue
        k = nm; i = 1
        while k in out: i += 1; k = "%s#%d" % (nm, i)
        out[k] = o
        try:
            c = g.p.u32(o + 0x70)
            while c and c not in seen and len(seen) < 60000: stack.append(c); c = g.p.u32(c + 0x48)
        except Exception: pass
    return out

def main():
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, timeout=300, cmds=["god 1", "invisible 1"], plugins=[tc.ASI])
    try:
        tc.run(g, 3.0)
        place(g, POS, YAW0); tc.run(g, 2.0)
        objs = objects(g)
        print("objects:", len(objs), flush=True)
        def flags():
            r = {}
            for k, o in objs.items():
                try: r[k] = g.p.u32(o + 0x3c)
                except Exception: pass
            return r
        base = flags(); log = {"0": base}
        for d in list(range(-SPAN, SPAN + 1, STEP)):
            place(g, POS, YAW0 + d); tc.run(g, 2.0)
            f = flags(); log[str(d)] = f
            ch = sorted((k, base[k], f[k]) for k in f if k in base and (base[k] ^ f[k]) & 0x0c000000)
            g.shot(os.path.join(OUT, "y%+d.png" % d))
            print("yaw %+3d: %d objects differ in 0x0c000000: %s" % (d, len(ch), ", ".join("%s %x->%x" % (k, a >> 24, b >> 24) for k, a, b in ch[:12])), flush=True)
        json.dump({k: {n: v for n, v in f.items() if n.startswith("C1-4") or n.startswith("C1_4")} for k, f in log.items()},
                  open(os.path.join(OUT, "rooms.json"), "w"), indent=0)
    finally:
        g.close()

if __name__ == "__main__":
    main()
