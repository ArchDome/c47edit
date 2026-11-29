"""Scratch: does the console 'startscene <level zip>' load another level in the same process?"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re"))
import headless, gsc
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "test-results")
def nscripts(g):
    try:
        c = g.p.u32(gsc.COMP); return g.p.u32(c + 0x5bd) if c else 0
    except OSError: return -1
t = time.time()
g = headless.Game("C1_4", cmds=["god 1"])
print("C1_4 ready after %.1f s, scripts %d" % (time.time() - t, nscripts(g)))
try:
    g.capture_log()
    for cmd in sys.argv[1:] or ["startscene C2_RotterdamHarbor\C2_1.zip"]:
        t = time.time(); g.cmd(cmd); last = None; stable = 0
        while time.time() - t < 40 and g.alive():
            n = nscripts(g)
            stable = stable + 1 if n == last and n > 0 else 0; last = n
            if stable > 10 and time.time() - t > 3: break
            time.sleep(0.2)
        print("%s -> alive %s, scripts %s after %.1f s" % (cmd, g.alive(), last, time.time() - t))
        g.shot(os.path.join(OUT, "startscene_%d.png" % sys.argv.index(cmd) if cmd in sys.argv else "startscene.png"))
    for l in g.take_log()[-8:]: print("  log:", l[:150])
finally:
    if g.alive(): g.close()
