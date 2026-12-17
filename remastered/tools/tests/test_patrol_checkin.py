"""Automated headless test: a patrol guard who stops walking his round is missed (c47menu patrol.rs; feature
`patrol_checkin`, [Alert] PatrolMissS; needs alert_levels; tasks/notes/notoriety.md "Rank 8b").

Own c47menu.ini: [Alert] Enabled=1 Messages=1 PatrolMissS=5 (test value; the build writes 90).
  1. the real route into C1_2; after a few seconds c47menu_patrol[0] (patrol guards tracked) > 0, and the test finds
     the same guards itself (script state table: a state named "*.Patrol"; VM = track-link +0xa43, table +0x5d,
     count +0x65, record +8 = name).
  2. one patrol guard killed far from 47 (nobody sees it; HitmanDlc DIE as test_checkpoint) -> c47menu_patrol[1] = 1.
  3. within 5 + 3 game seconds: c47menu_patrol[2] = 1 (round missed) and the alert level (c47menu_alert[1]) >= 1;
     before the 5 s, [2] stays 0.
`--stock`: the main checkout's c47menu.asi - expected to FAIL (no patrol module).
"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_checkpoint as tc

RUN_ALONE = True
PLUG = os.path.join(TOOLS, "test-results", "patrol_plugin")
STOCK_ASI = r"J:\GameDev\C47\mod\assets\plugins\c47menu.asi"
INI = "[Alert]\nEnabled=1\nMessages=1\nPatrolMissS=5\n"

def is_patrol(g, t):
    try:
        vm = g.p.u32(t + 0xa43)
        if not vm: return False
        tab, n = g.p.u32(vm + 0x5d), g.p.u32(vm + 0x65)
        if not 0 < n <= 512: return False
        for i in range(n):
            if g.p.cstr(g.p.u32(g.p.u32(tab + 4 * i) + 8), 96).endswith(".Patrol"): return True
    except OSError: pass
    return False

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(STOCK_ASI if stock else tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write(INI)
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=200, own_profile=True, plugins=[asi])
    def arr(name, n):
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(name.encode() + b"\x00")))
        return struct.unpack("<%di" % n, g.p.read(base, 4 * n)) if base else None
    checks = {}
    try:
        tc.run(g, 1.0)
        tc.to_mission(g); tc.run(g, 4.0)
        p0 = arr("c47menu_patrol", 5)
        cs = tc.chars(g)
        pats = {n: t for n, t in cs.items() if is_patrol(g, t)}
        print("patrol export %r; patrol guards here: %s" % (p0, sorted(pats)))
        checks["patrol guards tracked"] = bool(p0) and p0[0] > 0 and p0[0] == len(pats)
        if pats:
            import numpy as np
            h = np.array(g.hero_pos())
            name, victim = max(pats.items(), key=lambda kv: np.linalg.norm(np.array(g.char_pos(kv[1])) - h))
            die = g.p.modules()["hitmandlc.dlc"] + (tc.DIE - 0x0fcc0000)
            g.remote.call(die, (), this=victim); t_kill = g.time()
            print("killed %s (%.0f m from 47)" % (name, np.linalg.norm(np.array(g.char_pos(victim)) - h) / 100))
            tc.run(g, 2.0)
            p1 = arr("c47menu_patrol", 5); a1 = arr("c47menu_alert", 12)
            print("after 2 s: patrol %r, alert level %r" % (p1, a1 and a1[1]))
            checks["dead one counted, not missed yet"] = bool(p1) and p1[1] == 1 and p1[2] == 0
            while g.time() - t_kill < 9.0: tc.run(g, 0.5)
            p2 = arr("c47menu_patrol", 5); a2 = arr("c47menu_alert", 12)
            print("after %.0f s: patrol %r, alert level %r" % (g.time() - t_kill, p2, a2 and a2[1]))
            checks["round missed -> alert level 1"] = bool(p2) and p2[2] == 1 and bool(a2) and a2[1] >= 1
            g.shot(os.path.join(TOOLS, "test-results", "patrol_checkin.png"))
    finally:
        g.close()
    for k, v in checks.items(): print("%-40s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()) and len(checks) == 3
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
