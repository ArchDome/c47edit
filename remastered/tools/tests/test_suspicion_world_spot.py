"""Automated test: the suspicion meter measures from where a guard really stands (c47menu suspicion.rs; the same read in
spotting.rs' blending in and suspicion.rs' "47 beside a body" uses the one helper, sedative::world_spot).

A character's group +8 is his spot inside his PARENT group. In C1_4 HallRoomCorr4's man hangs under CenterRoom at
(2000, 550, 800): the meter took his distance and view angle to 47 from a point some 20 m away (Antigravity's audit,
2026-12-25). The built C1_4, lockstep, muted, god 1, the shipped suspicion on, 47's own suit made a hostile outfit in the
test's ini (so every sight of him fills a meter along the [Spotting] curve).
Men whose world spot (vfunc 0x190) is over 3 m from their group's +8 are looked for in the level; 47 is put 3 m in front of
one, facing him, on a floor and with nothing between them. While he is the top watcher (c47menu_sus[5]):
  - c47menu_sus[8] (his distance to 47, cm) is within 40 cm of the real one (his world spot to 47's);
  - c47menu_sus[9] (degrees off his view direction) is within 15 of the real one;
  - his meter's needle (c47menu_meter[1]) points at him: within 20 degrees of the real bearing.
Control: the same for a man whose group is not displaced.
C47_SUS_ASI=<older c47menu.asi>: the build from before the fix is judged by the distance alone and must fail it for the displaced man
(his view angle and needle can be right by chance there: they are only printed).
No man who sees 47 for long enough, or he walks off first: "SKIP: test could not judge" (run_all: NORUN), not a failure of the plugin.
"""
import math, os, re, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import detection_rig as R

ok = True; OLD = bool(os.environ.get("C47_SUS_ASI")); unjudged = []
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra), flush=True)
wrap = lambda a: (a + 180) % 360 - 180

def main():
    rig = R.Rig(R.C1_4, "worldspot", {"HostileSuits": "Hitman,Hero", "InstantCm": 0, "Ms2m": 20000, "Ms5m": 20000, "Ms10m": 20000,
                                      "Ms20m": 20000, "Ms30m": 20000}); g = rig.g
    try:
        g.advance(3.0); g.press("esc"); g.advance(2.0); g._hero = 0; h = g.hero()
        print("  47's outfit:", R.outfit(g, h))
        bm, bp = g.remote.alloc(bytes(64)), g.remote.alloc(bytes(16))
        def pos(t):
            g.remote.call(g.p.u32(g.p.u32(t) + 0x190), (bm, bp), this=t); return np.array(struct.unpack("<3f", g.p.read(bp, 12)))
        a_ray = R.sym(g, rig.asi, "c47menu_lean_ray")
        def ray(p, d): return g.remote.call(a_ray, (g.remote.alloc(struct.pack("<3f", *p)), g.remote.alloc(struct.pack("<3f", *d)))) & 1
        men = [t for t in g.characters() if t != h and g.p.u32(t + 0xa43) and not g.p.read(t + 0x76e, 1)[0]
               and re.search("Guard|RedDragon", R.name_of(g, t) or "") and g.p.u32(t + 0xa00)]
        off = {t: float(np.linalg.norm(pos(t) - np.array(g.char_pos(t)))) for t in men}
        far = [t for t in men if off[t] > 300]; near = [t for t in men if off[t] < 5]
        print("  displaced:", [(R.name_of(g, t), int(off[t])) for t in far])
        check("a man under a displaced room is in the level", far)
        chest = np.array([0, 120.0, 0])
        for label, cands in (("displaced", far), ("control", near)):
            done = False
            for t in cands[:14]:
                p = pos(t); fx, fz = R.view_dir(g, t); u = np.array([fx, 0, fz]); q = p + chest + u * 300
                if ray(p + chest + u * 30, u * 260) or not ray(q, (0, -190.0, 0)):
                    print("  %s %s: no clear floor 3 m in front of him" % (label, R.name_of(g, t))); continue
                c0 = rig.sus()[0]; tops = set()
                R.place(g, q - chest + [0, 5, 0], math.degrees(math.atan2(-fz, -fx)))
                got = []; walked = False
                for _ in range(300):                       # a man who had nobody near starts looking after 0..5 s
                    g.step(1); s = rig.sus(); tops.add(s[5])
                    if np.linalg.norm(pos(t) - p) > 100: walked = True; break
                    if len(got) >= 60: break
                    if s[5] != t or s[4] == 0: continue
                    a, b = pos(t), np.array(struct.unpack("<3f", g.p.read(h + 0x8e8, 12))); d = b - a
                    vx, vz = R.view_dir(g, t); l = math.hypot(d[0], d[2])
                    deg = math.degrees(math.acos(max(-1, min(1, (vx * d[0] + vz * d[2]) / l)))) if np.linalg.norm(d) > 200 else 0.0
                    yaw = math.degrees(math.atan2(-fz, -fx))                 # 47's facing; the needle: + = to his right (test_suspicion)
                    needle = wrap(-(math.degrees(math.atan2(-d[2], -d[0])) - yaw))
                    got.append((s[8] - np.linalg.norm(d), s[9] - deg, wrap(rig.meter()[1] - needle), np.linalg.norm(d)))
                if len(got) < 10:
                    print("  %s %s%s: %d frames as top watcher, %d sights of 47, top watchers %s, state %s" % (label, R.name_of(g, t), " walked off" if walked else "", len(got),
                          rig.sus()[0] - c0, [R.name_of(g, x) for x in tops if x], R.state(g, t))); continue
                e = np.median(np.array(got), axis=0); done = True
                x = "%s, %.0f cm away: distance off by %+.0f cm, view angle by %+.0f, needle by %+.0f degrees (%d frames)" % (R.name_of(g, t), e[3], e[0], e[1], e[2], len(got))
                check("%s: distance" % label, abs(e[0]) < 40, x)
                if not OLD: check("%s: view angle" % label, abs(e[1]) < 15); check("%s: needle" % label, abs(e[2]) < 20)
                break
            if not done: unjudged.append(label)
    finally:
        rig.close()

if __name__ == "__main__":
    main()
    if ok and unjudged: print("SKIP: test could not judge: no man (%s) saw 47 for long enough" % ", ".join(unjudged)); sys.exit(0)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
