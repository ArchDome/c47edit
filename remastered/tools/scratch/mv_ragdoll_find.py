"""Find a dying NPC's ragdoll particles: C1_2, nearest NPC killed (Die native), heap snapshots a few frames apart;
float triples within 150 cm (x/z) of the body that changed = particle positions. Prints clusters (address, count).
Then follows the cluster for FOLLOW frames at time scale SCALE and prints the mean height and motion per 30 frames.
python tools/scratch/mv_ragdoll_find.py   (env SCALE=0.1, FOLLOW=600)"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, mem
import numpy as np
scale = float(os.environ.get("SCALE", "0.1")); follow = int(os.environ.get("FOLLOW", "600"))
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
plugins = [] if os.environ.get("NOPLUG") else [os.path.join(PL, "c47turn.asi"), os.path.join(PL, "c47menu.asi")]
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins)
try:
    g.advance(1.5)
    hero = g.hero(); h = np.array(g.hero_pos())
    npc = min((t for t in g.characters() if t != hero), key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
    body = np.array(g.char_pos(npc)); print("body root", body)
    si = g.sysinterface(); g.p.write(si + 0x398d, struct.pack("<f", scale)); g.step(2)
    g.remote.call(g.p.modules()["hitmandlc.dlc"] + (0xfe009c0 - 0x0fcc0000), (), this=npc)
    g.step(3)
    mods = g.p.modules()
    regs = [(b, s) for b, s, t in mem.regions(g.p) if s <= 32 << 20 and t == 0x20000 and not any(v <= b < v + 0x400000 for v in mods.values())]
    snap = lambda: {b: np.frombuffer(g.p.read(b, s - s % 4), dtype="<f4").copy() for b, s in regs if True}
    def safe_snap():
        out = {}
        for b, s in regs:
            try: out[b] = np.frombuffer(g.p.read(b, s - s % 4), dtype="<f4").copy()
            except OSError: pass
        return out
    a = safe_snap(); g.step(int(os.environ.get("GAP", "4"))); c = safe_snap()
    hits = []
    for b in a:
        if b not in c or len(a[b]) != len(c[b]): continue
        x, y = a[b], c[b]
        n = len(x) - 2
        with np.errstate(invalid="ignore"):
            near = (np.abs(y[:n] - body[0]) < 150) & (np.abs(y[2:n + 2] - body[2]) < 150) & (np.abs(y[1:n + 1] - body[1]) < 250)
            ch = (x[:n] != y[:n]) | (x[1:n + 1] != y[1:n + 1]) | (x[2:n + 2] != y[2:n + 2])
        for i in np.nonzero(near & ch)[0]: hits.append(b + 4 * int(i))
    hits.sort()
    clusters = []
    for a_ in hits:
        if clusters and a_ - clusters[-1][-1] < 0x100: clusters[-1].append(a_)
        else: clusters.append([a_])
    clusters.sort(key=len, reverse=True)
    for cl in clusters[:8]: print("cluster %#x..%#x  %d hits" % (cl[0], cl[-1], len(cl)))
    if clusters:
        cl = clusters[0]
        t0 = g.time()
        for k in range(follow // 30):
            pts = np.array([struct.unpack("<3f", g.p.read(x, 12)) for x in cl])
            print("f%4d game +%.2fs mean y %.1f (min %.1f max %.1f)" % (30 * k, g.time() - t0, pts[:, 1].mean(), pts[:, 1].min(), pts[:, 1].max()))
            g.step(30)
finally:
    g.close()
