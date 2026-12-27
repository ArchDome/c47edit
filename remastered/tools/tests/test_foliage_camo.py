"""Automated test: jungle camo (c47menu spotting.rs, [Spotting] Camo*; tasks/notes/detection-warning.md).

Owner 2026-12-17: "while in the jungle suit you should be able to blend into the foliage a bit. I think if you're
standing right up against a tree and staying perfectly still or crouching in some leaves you should be very well
hidden. But only if you aren't making much movement."

Live (headless, muted, god 1; the TEST install's C4_1, 47 in his jungle suit; one game; StillPercent=100 so standing
and moving rise alike apart from the camo):
  table   the plugin found C4_1's trees and undergrowth (c47menu_spot[5] / [6] > 1000; c47menu_sp_foliage lists them).
  tree    47 is put 70 cm from a tree that stands 5-14 m in front of a soldier (on the soldier's side of the trunk) and
          stands still: within 1.3 s the cover factor is CamoStill (15 %) (c47menu_spot[2]) and "HIDDEN" is drawn
          ([14] > 0). The rise rate (c47menu_spot[9] x [11]) of a soldier who sees him there, still vs while 47 goes
          40 cm to and fro (8 cm a frame = moving), is ~0.15 (+-25 %); up to 120 pairs of soldier and tree are tried until one sees
          him in both phases (until 12-24 it was only judged if the first one happened to, and he never did).
  move    the jitter: the factor is back to 100 % within 0.15 s.
  leaves  low (the sneak walk, Space; c47menu's Ctrl crouch has no clips in this C4_1) beside undergrowth with no tree within 2.5 m: CamoCrouch (25 %) within 1.3 s;
          standing up there: 100 % (leaves count only crouched).
`--stock`: [Spotting] CamoStill=CamoCrouch=100 (no camo) - expected FAIL.
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import detection_rig as R

STOCK = "--stock" in sys.argv
MUTATE = [("ini", "c47menu", "Spotting", "CamoStill", "100"), ("ini", "c47menu", "Spotting", "CamoCrouch", "100")]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def foliage(rig, kind):
    return R.foliage(rig, kind)

def wait_factor(rig, want, secs):
    g = rig.g; t0 = g.time()
    while g.time() - t0 < secs:
        g.step(1)
        if abs(rig.spot()[2] - want) <= 10: return g.time() - t0
    return None

def main():
    sp = {"StillPercent": 100, "PeripheryPercent": 100}      # nothing but the camo may change the rise
    sp.update({k: 6000 for k in ("Ms2m", "Ms5m", "Ms10m", "Ms20m", "Ms30m")})     # one slow rise at any distance: time to measure
    if STOCK: sp.update({"CamoStill": 100, "CamoCrouch": 100})
    rig = R.Rig(R.C4_1, "camo", sp)
    g = rig.g
    try:
        g.advance(3.0); g.press("esc"); g.advance(3.0); g._hero = 0
        g.advance(0.5); s = rig.spot()
        print("47 wears %r; camo outfit %d; trees %d, undergrowth %d" % (R.outfit(g, g.hero()), s[13], s[5], s[6]))
        check("table: the jungle suit counts and C4_1's foliage was found", s[13] == 1 and s[5] > 1000 and s[6] > 1000)
        trees = foliage(rig, 0); leaves = foliage(rig, 1)
        soldiers = [t for t in g.characters() if t != g.hero() and (R.name_of(g, t) or "").startswith("ColumbianSoldier")
                    and R.state(g, t).startswith("Guard.")]
        # trees 5-14 m in front of a soldier: up to 8 for each, the nearest to his view line first
        per = []
        for A in soldiers:
            gp = g.char_pos(A); fx, fz = R.view_dir(g, A); c = []
            for tp in trees:
                dx, dz = tp[0] - gp[0], tp[2] - gp[2]; d = math.hypot(dx, dz)
                if 500 <= d <= 1400 and abs(tp[1] - gp[1]) < 200 and (dx * fx + dz * fz) / d > math.cos(math.radians(35)):
                    c.append((-(dx * fx + dz * fz) / d, tp))
            per.append([(A, tp) for _, tp in sorted(c)[:8]])
        picks = [x[i] for i in range(8) for x in per if i < len(x)]          # every soldier's best tree, then the second ...
        if not picks: check("tree: a tree in front of a soldier", False); return
        def by_tree(A, tp):
            """47 70 cm from the tree on the soldier's side, facing him: (his spot, the way to the soldier, distance)."""
            gp = g.char_pos(A); d = R.hdist(gp, tp); ux, uz = (gp[0] - tp[0]) / d, (gp[2] - tp[2]) / d
            R.place(g, (tp[0] + ux * 70.0, tp[1] + 120.0, tp[2] + uz * 70.0), math.degrees(math.atan2(uz, ux))); g.step(2)
            return g.hero_pos(), ux, uz, d
        def rise(held, wanted):
            """The soldier's rise scaled to one distance (rate x curve seconds), only from a frame in which one saw 47;
            wanted: the cover factor in force when the frame began (the records come before it is worked out again)."""
            s, h = rig.spot(), rig.sus()[1]
            return (s[9] * s[11] / 1e6 if h != held and s[9] and s[10] == 6 and wanted else None), h
        A, tp = picks[0]
        hp0, ux, uz, d = by_tree(A, tp)
        print("tree at %s, %.1f m in front of %s; 47 at %s (%.0f cm from the tree)" % (
            [round(v) for v in tp], d / 100, R.name_of(g, A), [round(v) for v in hp0], R.hdist(hp0, tp)))
        hid = rig.spot()[14]
        t_hidden = wait_factor(rig, 150, 1.5)
        s = rig.spot()
        check("tree: still by a tree -> CamoStill 15 % within 1.3 s", t_hidden is not None and t_hidden <= 1.3 and s[3] == 1,
              "after %s s, factor %.2f, near tree %d" % (t_hidden, s[2] / 1000.0, s[3]))
        g.advance(0.3)
        check("tree: HIDDEN drawn", rig.spot()[14] > hid)
        # the soldiers' view of him: still, then jittering; the next soldier and tree if nobody sees him there
        r_still = r_move = moved = None
        for n, (A, tp) in enumerate(picks[:120]):
            if n:                                         # seen there at all? (a record comes within 0.35 s of a look)
                held = rig.sus()[1]; hp0, ux, uz, d = by_tree(A, tp); g.advance(1.0)
                if rig.sus()[1] == held: continue
                wait_factor(rig, 150, 1.5)
            r_still = r_move = None; t0 = g.time(); held = rig.sus()[1]
            while g.time() - t0 < 3.0:
                f0 = rig.spot()[2]; g.step(1); r, held = rise(held, f0 <= 160)
                if r: r_still = r
            if n and not r_still: continue                    # (the first tree also gives the "move" case)
            mv = None; t0 = g.time(); k = 0
            while g.time() - t0 < 1.0:
                # 40 cm to and fro at 8 cm a frame (240 cm/s). The plugin takes his speed from two spots 3-4 frames apart:
                # the old jitter, left and right each frame, came out as standing still whenever it took 4
                k += 1; off = 8.0 * (5 - abs(k % 20 - 10)); f0 = rig.spot()[2]
                R.place(g, (hp0[0] + off * uz, hp0[1] + 30.0, hp0[2] - off * ux)); g.step(1)
                s = rig.spot()
                if mv is None and s[2] >= 990: mv = g.time() - t0
                r, held = rise(held, f0 >= 960)
                if r: r_move = r
            if n == 0: moved = mv
            print("  %s, tree %.1f m in front of him: rise still %s, moving %s" % (R.name_of(g, A), d / 100, r_still, r_move))
            if r_still and r_move: break
        check("move: moving -> no camo within 0.15 s", moved is not None and moved <= 0.15, "%s s" % moved)
        check("tree: a soldier sees him by a tree, still and moving", r_still and r_move, "%d trees tried" % (n + 1))
        if r_still and r_move:
            check("tree: rise still / moving ~ 0.15", abs(r_still / r_move - 0.15) <= 0.25 * 0.15, "x %.3f" % (r_still / r_move))
        # undergrowth with no tree within 2.5 m
        lp = next((p for p in leaves if all(R.hdist(p, q) > 250 for q in trees if abs(q[0] - p[0]) < 300 and abs(q[2] - p[2]) < 300)), None)
        if not lp: check("leaves: undergrowth away from trees", False); return
        R.place(g, (lp[0] + 50.0, lp[1] + 120.0, lp[2])); g.advance(1.5)
        s = rig.spot()
        check("leaves: standing (not crouched) -> no camo", s[2] >= 990 and s[4] == 0, "factor %.2f" % (s[2] / 1000.0))
        g.press("sneak"); g.step(3)                     # low: the stock sneak walk (Space) - c47menu's Ctrl crouch needs its clips in C4_1
        t_c = wait_factor(rig, 250, 1.6)
        s = rig.spot()
        sn = g.p.u32(g.hero() + 0x3034) & 0x40000
        print("  sneak bit %#x, 47 at %s, undergrowth at %s" % (sn, [round(v) for v in g.hero_pos()], [round(v) for v in lp]))
        check("leaves: low -> CamoCrouch 25 % within 1.3 s", t_c is not None and t_c <= 1.3 and s[4] == 1,
              "after %s s, factor %.2f, in leaves %d" % (t_c, s[2] / 1000.0, s[4]))
        check("game alive", g.alive())
    finally:
        rig.close()

if __name__ == "__main__":
    main()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
