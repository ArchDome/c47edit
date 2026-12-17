"""Scratch (a2, playtest 022 F12 010-014): the far building at the end of C1_4's street is missing until 47 turns or walks
closer. 47 at the F12 010 spot; per DrawDistance value (c47menu.ini [Menu], next to the harness's c47menu.asi; restored
after) shots at yaw 010 (-177.7) and turned by +-15 / +-30 deg; prints the camera Far.
python scratch/probe_draw_distance_c1_4.py [VALUES=250,600] [--pos x,y,z]   -> test-results/dd_c1_4/dd<value>_y<yaw>.png
"""
import os, sys, math, struct, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
from test_draw_distance import find_cam

OUT = os.path.join(TOOLS, "test-results", "dd_c1_4"); os.makedirs(OUT, exist_ok=True)
POS = (-190.1, -6.0, -175.3); YAW0 = -177.7
CRLF = "\r\n"

def place(g, pos, yaw):
    h = g.hero(); c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    bm = g.remote.alloc(struct.pack("<9f", c, 0, s, 0, 1, 0, -s, 0, c) + bytes(16))
    bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h)

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    vals = (args[0] if args else "250,600").split(",")
    pos = POS
    if "--pos" in sys.argv: pos = tuple(float(v) for v in sys.argv[sys.argv.index("--pos") + 1].split(","))
    ini = os.path.join(os.path.dirname(tc.ASI), "c47menu.ini"); keep = open(ini, "rb").read() if os.path.exists(ini) else None
    try:
        for v in vals:
            open(ini, "w", newline="").write("[Menu]" + CRLF + "DrawDistance=%s" % v + CRLF)
            g = headless.Game("C1_HongKong/C1_4.zip", lock=True, timeout=240, cmds=["god 1", "invisible 1"], plugins=[tc.ASI])
            try:
                tc.run(g, 3.0)
                cam = find_cam(g)
                for dy in [int(x) for x in os.environ.get("DYS", "0,15,-15,30,-30").split(",")]:
                    place(g, pos, YAW0 + dy); tc.run(g, 2.0)
                    far = struct.unpack("<d", g.p.read(cam + 0x186, 8))[0] if cam else -1
                    g.shot(os.path.join(OUT, "dd%s_y%+d.png" % (v, dy)))
                    print("DrawDistance %s yaw %+d: hero %s, camera Far %.0f" % (v, dy, [round(x) for x in g.hero_pos()], far), flush=True)
            finally: g.close()
    finally:
        if keep is None: os.remove(ini)
        else: open(ini, "wb").write(keep)

if __name__ == "__main__":
    main()
