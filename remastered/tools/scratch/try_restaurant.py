"""Scratch: C1_4 - 47 starts on the street at (x, z), walks through waypoints into the restaurant, then waits.
Prints every script log line + HUD/dialog text key with game time, and 47's position along the way.
python scratch/try_restaurant.py [--god] [--wait SECS] [--start X,Z] [--via X,Z ...] [--at SECS_BEFORE_WALK]"""
import math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy

def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default
start = [float(v) for v in arg("--start", "-2300,4800").split(",")]
vias = [[float(v) for v in sys.argv[i + 1].split(",")] for i, a in enumerate(sys.argv) if a == "--via"] \
       or [[-1910, 5286], [-1241, 5375], [-700, 5400]]
wait = float(arg("--wait", "40")); pre = float(arg("--at", "2"))

SD = "Scripts/C1_HongKong/"
def build(p):
    import shutil, zipfile
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    # zone logging: the guard leader's uprintf -> System.print (+ every zone name), door guards' box names
    z = zipfile.ZipFile(src)
    lead = z.read(SD + "C1_4_PatrolGuardLeader.sdl").replace(b"ip.uprintf(", b"System.print(") \
        .replace(b"sleep(10);", b'sleep(1); int iRRa = Com.GetSceneInt("HitmanNotAllowedHere"); int iRRb = Com.GetSceneInt("HitmanInRestaurant"); string sRR = "RRFLAGS nogo " # iRRa # " rest " # iRRb; System.print(sRR);') \
        .replace(b"String szTmp = ev.name;", b'String szTmp = ev.name; System.print("RRZONE enter " # szTmp);')
    door = z.read(SD + "C1_4_DoorGuard.sdl").replace(b"szTmp = ev.name;",
        b'szTmp = ev.name; System.print("RRDOORBOX enter " # szTmp # " visible " # bHitmanVisible);')
    z.close()
    testcopy.make(src, p, drop=[SD.replace("/", "\\") + "C1_4_PatrolGuardLeader.sdl"],
                  scripts={SD + "C1_4_PatrolGuardLeader.sdl": lead, SD + "C1_4_DoorGuard.sdl": door})
    testcopy.place_hero(p, (start[0], 60.0, start[1]))
path, rel = headless.cached_level("C1_HongKong", build, key=("restaurant-log4", tuple(start)),
    depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), os.path.join(TOOLS, "re", "testcopy.py")])
t0 = time.time()
try:
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"] if "--god" in sys.argv else [], lock=True, text=True)
    try:
        g.capture_log(); print("scripts compiled:", g.scripts, "(30 = all)")
        if g.scripts < 30:
            import gsc
            c = gsc.GSC(g.p); c.set_interfaces(c.find_interfaces(("TrackLinkObj", "GeomObj", "Ctrl")))
            for n in (r"Scripts\C1_HongKong\C1_4_PatrolGuardLeader.sdl",):
                r = c.compile(n); print(n, r["errors"]); print("\n".join(r["log"][-12:]))
            c.restore()
        def dump():
            for l in g.take_log():
                if "--all" in sys.argv or any(k in l for k in ("RRSAY", "Hitman", "Warn", "estaurant", "NoGo", "allowed", "Target", "RR", "Dinner")):
                    print("   log %6.1f  %s" % (g.time(), l.strip()[:150]))
            for t, k, _ in g.take_text():
                print("   hud %6.1f  %s" % (g.time(), k))
        g.advance(pre); dump()
        g.shot(os.path.join(TOOLS, "test-results", "restaurant_start.png"))
        p = np.array(g.hero_pos()); print("47 start", np.round(p), "yaw %.0f" % g.hero_yaw())
        # calibrate: which yaw does 'forward' move along?
        g.hold("forward", 0.4); q = np.array(g.hero_pos()); d = q - p
        off = math.degrees(math.atan2(d[2], d[0])) - g.hero_yaw()
        print("forward heading = yaw %+.0f" % off)
        for wx, wz in vias:
            for k in range(60):
                h = np.array(g.hero_pos()); v = np.array([wx - h[0], wz - h[2]]); dist = float(np.linalg.norm(v))
                if dist < 120: break
                want = math.degrees(math.atan2(v[1], v[0])) - off
                err = (want - g.hero_yaw() + 180) % 360 - 180
                if abs(err) > 12:
                    g.turn(-err * 4); g.step(3)                # sign/scale tuned below if it diverges
                    err2 = (want - g.hero_yaw() + 180) % 360 - 180
                    if abs(err2) > abs(err): g.turn(err * 8); g.step(3)
                    continue
                g.hold("forward", 0.5); dump()
            print("reached %s: 47 at %s (%.0f cm off)" % ((wx, wz), np.round(g.hero_pos()), dist))
        for _ in range(int(wait / 2)):
            g.advance(2.0); dump()
            if not g.alive(): print("game exited"); break
        g.shot(os.path.join(TOOLS, "test-results", "restaurant_end.png"))
        print("end: 47 at", np.round(g.hero_pos()))
    finally:
        g.close()
finally:
    if os.path.exists(path): os.remove(path)
print("%.0f s" % (time.time() - t0))
