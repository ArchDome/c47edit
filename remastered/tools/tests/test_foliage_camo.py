"""Automated test: jungle camo (c47menu spotting.rs, [Spotting] Camo*; tasks/notes/detection-warning.md).

Owner 2026-12-17: "while in the jungle suit you should be able to blend into the foliage a bit. I think if you're
standing right up against a tree and staying perfectly still or crouching in some leaves you should be very well
hidden. But only if you aren't making much movement."

Live (headless, muted, god 1; the TEST install's C4_1, 47 in his jungle suit; one game; StillPercent=100 so standing
and moving rise alike apart from the camo):
  table   the plugin found C4_1's trees and undergrowth (c47menu_spot[5] / [6] > 1000; c47menu_sp_foliage lists them).
  tree    47 is put 70 cm from a tree that stands 7-14 m in front of a soldier (on the soldier's side of the trunk) and
          stands still: within 1.3 s the cover factor is CamoStill (15 %) (c47menu_spot[2]) and "HIDDEN" is drawn
          ([14] > 0). If the soldier sees him there (meter rising), the rise rate (c47menu_spot[9]) still vs while 47
          jitters on the spot (8 cm a frame = moving) is ~0.15 (+-25 %); reported, judged when both were measured.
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
    sp = {"StillPercent": 100}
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
        # a tree 7-14 m in front of a soldier
        pick = None
        for A in soldiers:
            gp = g.char_pos(A); fx, fz = R.view_dir(g, A)
            for tp in trees:
                dx, dz = tp[0] - gp[0], tp[2] - gp[2]; d = math.hypot(dx, dz)
                if 700 <= d <= 1400 and abs(tp[1] - gp[1]) < 200 and (dx * fx + dz * fz) / d > math.cos(math.radians(20)):
                    pick = (A, gp, tp, d); break
            if pick: break
        if not pick: check("tree: a tree in front of a soldier", False); return
        A, gp, tp, d = pick
        ux, uz = (gp[0] - tp[0]) / d, (gp[2] - tp[2]) / d
        spot = (tp[0] + ux * 70.0, tp[1] + 120.0, tp[2] + uz * 70.0)
        R.place(g, spot, math.degrees(math.atan2(uz, ux))); g.step(2)
        hp0 = g.hero_pos()
        print("tree at %s, %.1f m in front of %s; 47 at %s (%.0f cm from the tree)" % (
            [round(v) for v in tp], d / 100, R.name_of(g, A), [round(v) for v in hp0], R.hdist(hp0, tp)))
        hid = rig.spot()[14]
        t_hidden = wait_factor(rig, 150, 1.5)
        s = rig.spot()
        check("tree: still by a tree -> CamoStill 15 % within 1.3 s", t_hidden is not None and t_hidden <= 1.3 and s[3] == 1,
              "after %s s, factor %.2f, near tree %d" % (t_hidden, s[2] / 1000.0, s[3]))
        g.advance(0.3)
        check("tree: HIDDEN drawn", rig.spot()[14] > hid)
        # the soldier's view of him: still, then jittering
        r_still = r_move = None; t0 = g.time()
        while g.time() - t0 < 3.0:
            g.step(1); s = rig.spot(); u = rig.sus()
            if s[9] and s[10] == 6 and s[2] <= 160: r_still = s[9]
        moved = None; t0 = g.time(); k = 0
        while g.time() - t0 < 1.0:
            k += 1; off = 8.0 if k % 2 else -8.0
            R.place(g, (hp0[0] + off * uz, hp0[1] + 30.0, hp0[2] - off * ux)); g.step(1)
            s = rig.spot()
            if moved is None and s[2] >= 990: moved = g.time() - t0
            if s[9] and s[10] == 6 and s[2] >= 990: r_move = s[9]
        check("move: moving -> no camo within 0.15 s", moved is not None and moved <= 0.15, "%s s" % moved)
        if r_still and r_move:
            print("info soldier's rise: still %.3f/s, moving %.3f/s -> x %.2f" % (r_still / 1000, r_move / 1000, r_still / r_move))
            check("tree: rise still / moving ~ 0.15", abs(r_still / r_move - 0.15) <= 0.25 * 0.15)
        else:
            print("info the soldier didn't see 47 by that tree in both phases (still %s, moving %s): rate ratio not judged" % (r_still, r_move))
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
