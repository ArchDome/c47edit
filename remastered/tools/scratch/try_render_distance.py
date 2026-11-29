"""Scratch: C1_4 - 47 in a garden corner, turned towards Lee Hong's floor; screenshots with the gameplay cameras'
far clip at 4000 (stock) and 10000. python scratch/try_render_distance.py [x z]"""
import os, sys, math, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, c47spk as S

LEE = np.array([110.0, 715.0, 12402.0])
CAMS = ("MouseConCam", "PlaneCam", "NewFollowCamera", "ChangeClothesCam", "NewDialogCamera", "DeathCamera")
xz = [float(a) for a in sys.argv[1:3]] if len(sys.argv) > 2 else [-4400.0, 10400.0]
START = np.array([xz[0], float(sys.argv[3]) if len(sys.argv) > 3 else 150.0, xz[1]])

def build(p, far):
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), p)
    testcopy.place_hero(p, START)
    if far:
        lv = S.Level(p)
        for o in lv.objects:
            if o.classname == "ZCAMERA" and o.name in CAMS and o.path[:1] != ["<clip>"]: o.set("Far", float(far))
        tmp = p + ".t.zip"; lv.save(tmp); shutil.move(tmp, p)

def face(g, target):
    """Turn 47 (turn keys, lockstep) until he faces the target in the horizontal plane."""
    g.hold("forward", 0.2); g.advance(0.3)
    for _ in range(40):
        h = np.array(g.hero_pos()); yaw = g.hero_yaw()
        want = math.degrees(math.atan2(target[2] - h[2], target[0] - h[0]))
        # find the yaw <-> world direction relation once: forward moves along (cos, sin) of some offset
        d = ((want - g._yaw_to_dir(yaw)) + 180) % 360 - 180
        if abs(d) < 4: return d
        g.hold("turnleft" if d > 0 else "turnright", min(0.5, abs(d) / 150.0))
    return d

def main():
    shots = []
    for far in (None, 10000):
        path, rel = headless.private_level("C1_HongKong")
        try:
            build(path, far)
            g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1"], lock=True, res="1280x720")
            try:
                g.advance(1.0)
                # calibrate: direction of travel when walking forward vs reported yaw
                p0 = np.array(g.hero_pos()); y0 = g.hero_yaw(); g.hold("forward", 0.6); p1 = np.array(g.hero_pos())
                walk = math.degrees(math.atan2(p1[2] - p0[2], p1[0] - p0[0])); off = walk - y0
                g._yaw_to_dir = lambda yaw: yaw + off
                left = face(g, LEE); g.advance(1.0)
                h = np.array(g.hero_pos())
                print("far %s: 47 at %s, %.0f m from Lee's floor, facing error %.1f deg" % (far or "stock 4000", np.round(h), np.linalg.norm((LEE - h)) / 100, left))
                im = g.shot(os.path.join(TOOLS, "test-results", "render_far_%s.png" % (far or 4000))); shots.append(im)
            finally:
                g.close()
        finally:
            if os.path.exists(path): os.remove(path)
    from PIL import Image
    s = Image.new("RGB", (1280, 360))
    for i, im in enumerate(shots): s.paste(im.resize((640, 360)), (i * 640, 0))
    s.save(os.path.join(TOOLS, "test-results", "render_far_compare.png"))

if __name__ == "__main__":
    main()
