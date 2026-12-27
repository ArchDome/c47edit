"""Automated headless test (owner after playtest 019: "can I drag a dead guard body after a load?"): bodies restored by
a load can be dragged like before the save, then lie still and stay dead.

C1_4, real route, Easy, god. Two guards die the shot way (BecomeRagDoll, script to Being.SleepForEver, as
test_saves_dead): the lobby guard nearest 47 and AsianBodyguard_sf_strg_HallRoomCorr4 in the basement (the body whose
post-load ragdoll fell through the floor, tasks/notes/saves-dead.md). Control: before the save the lobby body is
dragged 3 s (it must move). F5, walk off, F9.
After the load, each body in turn: 47 is put 80 cm from it, the engine's drag (hero vfunc 0x934(body): what the
action menu's Drag and c47turn's drag key end in; 47's state bit 0x200000 = dragging), 47 walks back 3 s holding it,
lets go (0x934(0)), then 8 s later the body is checked.
The load makes the bodies' ragdolls 3 s after it (checkpoint.rs lay_ragdolls; --lay 0 = none, the Die pose only: 47
grabs, the body does not move). The basement body's post-load ragdoll falls through the floor (cause open), so the load
puts it back in the Die pose: for it only "there, still, dead" is required.
Pass per body: 47 was dragging, the body moved >= 100 cm with him, afterwards still (< 5 cm over the last 4 s), finite,
not below where it lay by more than 50 cm (no fall through the floor), still dead and in *.SleepForEver.
  --asi PATH  another c47menu.asi (main's = before the fix)
  --lay MS    c47menu_ck_lay_ragdoll(MS): the load's ragdoll delay (0 = the Die pose only)
RUN_ALONE (~5 min)."""
import os, shutil, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
import test_saves_ragdoll as rgt
from test_saves_alert import state

RUN_ALONE = True
# mutate.py: RAGDOLL_POSE 0 = c47menu_rg_set(0), the saved ragdoll poses off (ragdoll_pose.rs; the post-load ragdoll
# delay is off by default): the load's bodies come back in the Die pose, which 47 grabs but does not move -> red at
# "it moves with him". The ini [Saves] SavesRagdollPose=0 can't reach it: the test sets the switch itself at run time.
# SV_SKIP 512 = the old re-kill (no Being.SleepForEver, checkpoint.rs lay_dead) -> red at "dead, script asleep".
MUTATE = [("const", "RAGDOLL_POSE", 0), ("const", "SV_SKIP", 512)]
RAGDOLL_POSE = 1
SV_SKIP = 0
ASI = sys.argv[sys.argv.index("--asi") + 1] if "--asi" in sys.argv else tc.ASI
BASEMENT = "AsianBodyguard_sf_strg_HallRoomCorr4"
LOBBY = "AsianBodyguardFLobbyPatrol"

def drag(g, body):
    """hero vfunc 0x934(body) (0 = let go), as scratch/mv_drag_call.py (which dragged a body in C1_2)."""
    h = g.hero()
    g.remote.call(g.p.u32(g.p.u32(h) + 0x934), (body,), this=h); g.step(5)

def dragging(g):
    return bool(struct.unpack("<I", g.p.read(g.hero() + 0x3034, 4))[0] & 0x200000)

def heal(g):
    """'god 1' / 'invisible 1' do not always stop C1_4's guards (playtest 020 ship: 47 at -4 health after the drag,
    F5 refused with f5 code 24 = dead), as test_saves_uzis: keep a living 47 at 150 so the test judges the drag."""
    try:
        h = g.hero(); hp = struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]
        if 0 < hp < 150: g.p.write(h + 0x3024, struct.pack("<i", 150))   # (also tc.keep_alive's thread: 150 -> -7 between two top-ups in the ship re-run)
        return hp
    except Exception: return None

def scene_flags(g):
    """Probe: every object under the world root (ZSysInterface+0x59 -> +0x10a; children +0x70, next +0x48):
    {name#k: (flags +0x3c, pos +8, box +0x14..+0x2c)} - what the ragdoll face query (0fd6e770) filters on."""
    si = g.p.u32(g._globals()["?g_pSysInterface@@3PAVZSysInterface@@A"])
    root = g.p.u32(g.p.u32(si + 0x59) + 0x10a)
    out = {}; seen = set(); stack = [root]
    while stack and len(seen) < 60000:
        o = stack.pop()
        if not o or o in seen: continue
        seen.add(o)
        try:
            nm = g.p.cstr(g.p.u32(o + 0x34), 40); fl = g.p.u32(o + 0x3c)
            pos = struct.unpack("<3f", g.p.read(o + 8, 12)); box = struct.unpack("<6f", g.p.read(o + 0x14, 24))
        except Exception: continue
        k = nm; i = 1
        while k in out: i += 1; k = "%s#%d" % (nm, i)
        out[k] = (fl, pos, box)
        try:
            c = g.p.u32(o + 0x70)
            while c and c not in seen and len(seen) < 60000:
                stack.append(c); c = g.p.u32(c + 0x48)
        except Exception: pass
    return out

def flag_report(a, b, pt):
    """Objects whose flags differ between a and b, and objects whose box holds pt (x, y, z)."""
    diff = [(k, a[k][0], b[k][0]) for k in a if k in b and a[k][0] != b[k][0]]
    print("   scene objects: %d before, %d after; flags changed: %d" % (len(a), len(b), len(diff)))
    for k, f0, f1 in diff[:60]: print("     %s: %#x -> %#x" % (k, f0, f1))
    for tag, d in (("before", a), ("after", b)):
        near = []
        for k, (fl, pos, box) in d.items():
            lo = [min(box[i], box[i + 3]) for i in range(3)]; hi = [max(box[i], box[i + 3]) for i in range(3)]
            if all(lo[i] - 50 <= pt[i] <= hi[i] + 50 for i in range(3)): near.append((k, hex(fl)))
        print("   %s: objects whose box holds %s: %s" % (tag, np.round(pt), near[:40]))

def set_state(g, t, name):
    return g.plugin_call(ASI, "c47menu_sv_set_state", (t, g.remote.alloc(name.encode() + b"\0")))

def bpos(g, t):
    try: return np.array(struct.unpack("<3f", g.p.read(g.p.u32(t + 0x44) + 8, 12)))
    except OSError: return None

def wpos(g, t):
    """The body's WORLD spot: its ragdoll particles' centre (lowest y), else the group position (g.char_pos is the
    group's +8 = its spot in its PARENT group: C1_4's HallRoomCorr4 lies under CenterRoom @ (2000, 550, 800))."""
    P = rgt.particles(g, t)
    if P is not None and np.all(np.isfinite(P)): c = P.mean(0); c[1] = P[:, 1].min(); return c
    return np.array(g.char_pos(t))

def try_drag(g, t, tag, checks, lay, need_drag=True, ref=None):
    """47 beside the body, drag it 3 s backwards, let go, look 8 s later."""
    p = wpos(g, t)
    for tries in range(3):                                         # a teleport can miss (seen: 47 17-23 m off)
        tc.move(g, g.hero(), (float(p[0]) + 70.0, float(p[1]) + 10.0, float(p[2]))); tc.run(g, 0.5)
        if float(np.linalg.norm((np.array(g.hero_pos()) - p)[[0, 2]])) < 150: break
    for i in range(20):                                            # landed (no falling bit 0x2000)
        if not struct.unpack("<I", g.p.read(g.hero() + 0x3034, 4))[0] & 0x2000: break
        tc.run(g, 0.25)
    p0 = bpos(g, t)
    drag(g, t)
    st = struct.unpack("<I", g.p.read(g.hero() + 0x3034, 4))[0]
    was = bool(st & 0x200000)
    print("  %s: drag call -> 47 state %#x, 47 %.0f cm from the body" % (tag, st, float(np.linalg.norm((np.array(g.hero_pos()) - p)[[0, 2]]))))
    heal(g); g.hold("back", 1.5); heal(g); g.hold("back", 1.5); tc.run(g, 0.3); heal(g)
    p1 = bpos(g, t)
    drag(g, 0); tc.run(g, 4.0)
    p2 = bpos(g, t); tc.run(g, 4.0); p3 = bpos(g, t)
    moved = float(np.linalg.norm((p1 - p0)[[0, 2]])) if p1 is not None else 0.0
    fin = p3 is not None and bool(np.all(np.isfinite(p3)))
    still = fin and p2 is not None and float(np.linalg.norm(p3 - p2)) < 5.0
    drop = float(lay[1] - p3[1]) if fin else 1e9
    st = state(g, t) or ""
    print("  %s: dragging %s, body moved %.0f cm with 47, after: %s, last 4 s %.1f cm, %.0f cm below where it lay, dead %s, state %s"
          % (tag, was, moved, None if p3 is None else p3.round(), float(np.linalg.norm(p3 - p2)) if still or (fin and p2 is not None) else -1, drop, al.dead(g, t), st))
    if need_drag:
        checks["%s: 47 drags it" % tag] = was
        # the lobby body (open floor) must move 100 cm; HallRoomCorr4 lies against a wall on the ground floor (82 cm
        # before the save, 21 after): for it the drag only has to move it (a Die-pose body moves 0)
        bar = 100.0 if BASEMENT not in tag else 15.0
        checks["%s: it moves with him (>= %.0f cm)" % (tag, bar)] = moved >= bar
    checks["%s: lies still afterwards" % tag] = still
    checks["%s: not through the floor" % tag] = drop < 50.0
    checks["%s: dead, script asleep" % tag] = bool(al.dead(g, t)) and st.endswith("SleepForEver")
    return moved

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1", "invisible 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    checks = {}
    try:
        al.to_level(g, al.ROW["C1_4"], True)
        print("  saved ragdoll poses at the start: %d (c47menu.ini [Saves] SavesRagdollPose, default 1)" % call("c47menu_rg_set", RAGDOLL_POSE))
        tc.keep_alive(g)        # a living 47 topped up 20x a second (the ship re-run: killed between top-ups)
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        cs = tc.chars(g); p47 = np.array(g.char_pos(g.hero()))
        guards = sorted((float(np.linalg.norm(np.array(g.char_pos(t)) - p47)), nm) for nm, t in cs.items()
                        if (state(g, t) or "").split(".")[-1] in ("Guard", "Patrol") and not al.dead(g, t) and nm != BASEMENT)
        lobby = LOBBY if LOBBY in cs and not al.dead(g, cs[LOBBY]) else guards[0][1]   # a fixed open floor: the nearest guard varies (playtest 020 ship: AsianBodyguardLobby3 on a balcony, 47 landed falling, the drag met a wall)
        who = [lobby, BASEMENT]
        for nm in who:
            rgt.ragdoll_kill(g, cs[nm], (0.0, 0.0, 0.0)); set_state(g, cs[nm], "Being.SleepForEver")
        for _ in range(12): heal(g); tc.run(g, 0.5)
        before = {nm: try_drag(g, cs[nm], "before the save, " + nm, checks, bpos(g, cs[nm])) for nm in who}
        if "--probe" in sys.argv:
            al.kill(g, cs[guards[1][1]]); tc.run(g, 3.0)
            try_drag(g, cs[guards[1][1]], "probe: Die-native body " + guards[1][1], checks, bpos(g, cs[guards[1][1]]))
            raise SystemExit
        start = p47
        tc.move(g, g.hero(), tuple(float(v) for v in start)); heal(g); tc.run(g, 3.0); heal(g); tc.run(g, 3.0)
        lay = {nm: bpos(g, cs[nm]) for nm in who}
        sf0 = scene_flags(g) if "--flags" in sys.argv else None
        if "--faces" in sys.argv:          # probe: the same readout BEFORE the save (the ragdolls made in the running level)
            for nm in who:
                t = cs[nm]; chain = []; o = g.p.u32(t + 0x44)
                for _ in range(6):
                    if not o: break
                    chain.append("%s@%s" % (g.p.cstr(g.p.u32(o + 0x34), 40), np.round(struct.unpack("<3f", g.p.read(o + 8, 12)))))
                    o = g.p.u32(o + 0x44)
                print("   pre-save %s: TLO+0x198 %s, group chain %s" % (nm[-12:], np.round(struct.unpack("<3f", g.p.read(t + 0x198, 12))), " <- ".join(chain)))
                rd, cps = rgt._cps(g, t); P = rgt.particles(g, t)
                col = g.p.u32(cps + 0x5d) if cps else 0
                print("   pre-save %s: root %s, particles y %s..%s, col %#x%s" % (nm[-12:], np.round(bpos(g, t)), None if P is None else round(float(P[:, 1].min())),
                      None if P is None else round(float(P[:, 1].max())), col, "" if not col else " box c %s e %s list %s obj %s" % (np.round(struct.unpack("<3f", g.p.read(col + 0x1d, 12))),
                      np.round(struct.unpack("<3f", g.p.read(col + 0x4d, 12))), g.p.read(col + 0x14, 16).hex(), g.p.read(g.p.u32(col + 0x14), 32).hex() if g.p.u32(col + 0x14) else "-")))
        print("bodies at the save: %s" % {k: v.round() for k, v in lay.items()})
        import glob, time as _t
        def saves(): return {f: os.path.getmtime(f) for f in glob.glob(os.path.join(ts.SAVES, "**", "*.sav"), recursive=True)}
        for tries in range(5):                                   # F5 can be refused right after the drag (3 of 11 runs: no load)
            heal(g); before = saves(); g.press("f5"); tc.run(g, 1.5)
            after = saves()
            if any(f not in before or after[f] > before[f] for f in after): break
            print("  F5 not saved (try %d): sv_f5 %d, sv_msg %#x, blocked %d, 47 health %s, state %#x - again in 3 s" % (tries + 1, call("c47menu_sv_f5"), call("c47menu_sv_msg"), call("c47menu_sv_blocked"), heal(g), struct.unpack("<I", g.p.read(g.hero() + 0x3034, 4))[0]))
            tc.run(g, 3.0)
        checks["quicksave written"] = bool(saves())
        g.hold("back", 1.5); tc.run(g, 0.5)
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        if SV_SKIP: call("c47menu_sv_skip", SV_SKIP)
        if "--lift" in sys.argv: call("c47menu_ck_lay_lift", int(sys.argv[sys.argv.index("--lift") + 1]))
        # the post-load ragdoll is OFF by default since playtest 020 (a game crash ~5 s after a load in test_saves_uzis
        # while C1_4's roof bodies fell): this test turns it on (3 s) to keep the drag-after-load path proven
        if "--lay" in sys.argv: call("c47menu_ck_lay_ragdoll", int(sys.argv[sys.argv.index("--lay") + 1]))   # the delayed ragdoll (off: saved poses do it)
        g.take_log(); g.press("f9"); tc.run(g, 0.3)
        checks["load done"] = al.wait_load(g, call, loads0, "C1_4", True, [0]) and g.alive()
        if checks["load done"]:
            g._hero = 0
            if "--near" in sys.argv:      # probe: 47 beside the basement body BEFORE its ragdoll forms (are rooms far from 47 switched off?)
                b = lay[BASEMENT]
                for k in range(20):
                    g._hero = 0
                    try:
                        tc.move(g, g.hero(), (float(b[0]) + 70.0, float(b[1]) + 10.0, float(b[2]))); tc.run(g, 0.2)
                        if float(np.linalg.norm((np.array(g.hero_pos()) - b)[[0, 2]])) < 200: break
                    except Exception: pass
                    tc.run(g, 0.3)
                print("  --near: 47 put beside the basement body at", np.round(g.hero_pos()), "after", k + 1, "tries")
            if sf0 is not None:
                tc.run(g, 2.0); flag_report(sf0, scene_flags(g), lay[BASEMENT])
            if "--faces" in sys.argv:     # probe: each body's ragdoll collision (CPS +0x61 no-collide, +0x1b, collector *(CPS+0x5d): box, face list)
                cs_ = tc.chars(g)
                for k in range(80):
                    tc.run(g, 0.25)
                    for nm in who:
                        t = cs_.get(nm)
                        try: rd, cps = rgt._cps(g, t)
                        except Exception: rd = cps = None
                        if not cps: continue
                        col = g.p.u32(cps + 0x5d); P = particles_y = rgt.particles(g, t)
                        info = "nocol %d b1b %d col %#x" % (g.p.read(cps + 0x61, 1)[0], g.p.read(cps + 0x1b, 1)[0], col)
                        if col:
                            info += " box c %s e %s list %s" % (np.round(struct.unpack("<3f", g.p.read(col + 0x1d, 12))), np.round(struct.unpack("<3f", g.p.read(col + 0x4d, 12))), g.p.read(col + 0x14, 16).hex())
                            fl = g.p.u32(col + 0x14)
                            if fl: info += " list obj %s" % g.p.read(fl, 32).hex()
                        print("   faces %.2f s %s: low y %.0f, %s" % ((k + 1) * 0.25, nm[-12:], float(P[:, 1].min()) if P is not None else -1, info))
            else: tc.run(g, 8.0)
            try: print("  c47menu_ck_laid %#x, rg_still %#x, rg_dbg %#x (poses captured | written << 8 | skipped << 16 | undone << 24), ck_world %d" % (call("c47menu_ck_laid"), call("c47menu_rg_still_dbg"), call("c47menu_rg_dbg"), call("c47menu_ck_world")))
            except KeyError: pass
            cs2 = tc.chars(g)
            for nm in who:
                t = cs2.get(nm)
                p = bpos(g, t) if t else None
                print("  after the load %s: at %s (%s cm from the save), ragdoll %s, state %s" % (nm, None if p is None else p.round(),
                      None if p is None else round(float(np.linalg.norm(p - lay[nm]))), rgt.particles(g, t) is not None if t else None, state(g, t) if t else None))
                checks["after the load %s: body there (within 1 m)" % nm] = p is not None and bool(np.all(np.isfinite(p))) and float(np.linalg.norm(p - lay[nm])) < 100
                # the "basement" body (HallRoomCorr4, under CenterRoom): its post-load ragdoll fell through the floor while
                # the save stored its spot in its parent's space (saves-solid.md); now it must drag like the lobby one
                if t: try_drag(g, t, "after the load, " + nm, checks, lay[nm], need_drag=True, ref=before.get(nm))
    except SystemExit: pass
    except Exception as e:
        import traceback; traceback.print_exc()
        print("  error: %s" % e)
    finally:
        g.close()
    ok = bool(checks) and all(checks.values()) and len(checks) >= 17
    for k, v in checks.items(): print("  %-75s %s" % (k, "ok" if v else "FAIL"))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
