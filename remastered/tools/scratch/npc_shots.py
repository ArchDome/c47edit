import os, sys, math, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, numpy as np
from test_body_blame import name, place
OUT = os.path.join(TOOLS, "test-results", "pistol_views"); os.makedirs(OUT, exist_ok=True)
ASI = os.environ.get("C47_ASI")
level, tag, nmax = sys.argv[1], sys.argv[2], int(sys.argv[3])
g = headless.Game(level, lock=True, cmds=["god 1", "invisible 1"], plugins=[ASI] if ASI else [])
try:
    g.advance(2.5)
    h0 = np.array(g.hero_pos())
    cs = [(name(g, t), t) for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - h0) > 50]
    print(len(cs), [n for n, _ in cs][:60])
    m0 = g.p.read(g.hero() + 0x8c4, 36); M = np.array(struct.unpack("<9f", m0)).reshape(3, 3); print("hero matrix", np.round(M, 2))
    g.hold("forward", 0.8)
    d = np.array(g.hero_pos()) - h0; print("walk delta", np.round(d))
    fwd = None
    for i in range(3):
        for sgn in (1, -1):
            v = sgn * M[i]; v = np.array([v[0], 0, v[2]]); 
            if np.linalg.norm(v) > .1 and np.dot(v / np.linalg.norm(v), d / (np.linalg.norm(d) + 1e-9)) > .9: fwd = v / np.linalg.norm(v); print("fwd = row", i, sgn)
    if fwd is None: print("fwd unknown"); sys.exit(1)
    def put(pos, theta=None):
        bm = g.remote.alloc(m0 + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
        h = g.hero(); g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h)
    n = 0
    for nm, t in cs:
        if n >= nmax: break
        if not any(k in nm for k in ("Guard", "Member", "Enforcer", "Soldier", "Bodyguard", "Triad", "Lotus", "Tzun", "Mercer", "Security")): continue
        p = np.array(g.char_pos(t)); n += 1
        g.cmd("invisible 1"); put(p - fwd * 260.0 + np.array([fwd[2], 0, -fwd[0]]) * 110.0); g.advance(0.5); g.cmd("invisible 0")
        for k in range(3):
            g.advance(0.7)
            g.shot(os.path.join(OUT, "%s_npc%d_%s_%d.png" % (tag, n, nm.replace("#", "_")[:20], k)))
        print(nm, np.round(p), np.round(g.hero_pos()))
finally:
    g.close()
