"""Scratch: C1_4 sea views. Hold-places 47 at x,y,z every 0.2 s for HOLD s (until the area streams in), then for each
yaw in DEGS (comma list) re-places him facing it and takes a screenshot into test-results/sea_view/<tag>_<deg>.png.
usage: python sea_view.py x,y,z degs tag [hold_s]
env: C47_GAME = test install, C47_LEVEL = level zip to use (default: the install's C1_4), C47_ASI = c47menu.asi.
Checks no other hitman.exe runs first (waits)."""
import math, os, shutil, struct, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
POS = [float(v) for v in sys.argv[1].split(",")]; DEGS = [float(v) for v in sys.argv[2].split(",")]; TAG = sys.argv[3]
HOLD = float(sys.argv[4]) if len(sys.argv) > 4 else 7.0
HOLD = HOLD
ASI = os.environ.get("C47_ASI", os.path.join(headless.GAME, "scripts", "c47menu.asi"))
OUT = os.path.join(TOOLS, "test-results", "sea_view"); os.makedirs(OUT, exist_ok=True)

def place(g, pos, deg):
    yaw = math.radians(deg - 180.0); h = g.hero(); c, s = math.cos(yaw), math.sin(yaw)
    m = struct.pack("<9f", c, 0, s, 0, 1, 0, -s, 0, c)
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=h)

while "hitman.exe" in subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower(): time.sleep(10)
src = os.environ.get("C47_LEVEL") or os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
path, rel = headless.private_level("C1_HongKong"); shutil.copy2(src, path)
try:
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1"], lock=True, plugins=[ASI] if os.path.exists(ASI) else [], timeout=180)
    try:
        g.advance(3.0); print("start", [round(v) for v in g.hero_pos()])
        for i in range(int(HOLD / 0.2)):
            place(g, POS, DEGS[0]); g.advance(0.2)
        print("after hold", [round(v) for v in g.hero_pos()])
        for d in DEGS:
            place(g, POS, d); g.step(int(os.environ.get('STEPS','3')))
            f = os.path.join(OUT, "%s_%d.png" % (TAG, d)); g.shot(f); print(f, [round(v) for v in g.hero_pos()])
    finally:
        g.close()
finally:
    if os.path.exists(path): os.remove(path)
