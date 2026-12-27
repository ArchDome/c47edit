"""PROBE, not a test (a3-redfix 12-24, item 2): test_saves_special_bodies' set-up, then after the load how far 47 and each
body move while he drags (the body dragged at F5 from several sides, the stripped one, one killed after the load), and
47 walking at the test's drag spot without a body. --release: let go of the drag before F5. Lines start with PROBE.
Results: tasks/notes/a3-redfix.md. The original test's docstring follows.

Automated headless test (owner, 2026-12-09, before playtest 020: "saves need to remember this properly"): the
special bodies survive a quicksave / quickload.

C1_2, real route, Easy, god + keep_alive. Three guards die the shot way (BecomeRagDoll, script to
Being.SleepForEver, as test_saves_drag):
  DRAGGED  RedDragonMember#NE1 (street): 47 drags it (hero vfunc 0x934, state bit 0x200000) and F5 is pressed WHILE
           he drags; then he drags it ~6 s further, lets go, and the ragdoll is moved 2.5 m: the body lies away from its spot at the save.
  STRIPPED RedDragonMember#NE2 (street): 47 takes its clothes the engine's way, in two halves: 47 dressed in its
           outfit (hero vfunc 0x504(outfit, "AllLevels/HitmanDress.zip\\HitmanDress"), what the checkpoint restore
           does), the body sent MSG_ChangeNude (its own handler dresses it "Nude" and removes its TakeClothes entry;
           what the real take sends it). The real T key needs the context menu aimed (test_take_clothes, C1_2 direct).
  CLOSET   RedDragonMember#inside2: moved into C1_2's storage room (C1-4_Storage07, behind Door2_01, which stays
           closed) and killed there - a body hidden in a closet.
F5 (while dragging), walk off, F9 (al.wait_load), 8 s.
Pass:
  DRAGGED  within 1 m of its spot at the save, finite, dead + asleep, 47 no longer dragging, and 47 can drag it
           again (moves >= 100 cm with him, still afterwards, not through the floor: test_saves_drag.try_drag).
  STRIPPED still "Nude", 47 still in its outfit, within 1 m, dead + asleep; the plugin counts 1 stripped body saved
           and 1 stripped again (c47menu_ck_nude).
  CLOSET   within 1 m, still behind the door (on the room's side of its plane), not through the floor, dead + asleep,
           Door2_01 still closed.
  The game is alive.  --asi PATH: another c47menu.asi (main's = before the fix).  RUN_ALONE (~5 min). exit 0 = pass"""
import glob, os, shutil, struct, sys
import numpy as np
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); HERE = os.path.join(TOOLS, "tests")
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
import test_saves_ragdoll as rgt
import test_saves_drag as sd
from test_saves_alert import state

RUN_ALONE = True
MUTATE = [("feature_off", "saves")]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)
ASI = sys.argv[sys.argv.index("--asi") + 1] if "--asi" in sys.argv else tc.ASI
sd.ASI = ASI
DRAGGED, STRIPPED, CLOSET = "RedDragonMember#NE1", "RedDragonMember#NE2", "RedDragonMember#inside2"
DLC0 = 0x0fcc0000
DRESS_PATH = 0x0fee4f04                     # "AllLevels/HitmanDress.zip\HitmanDress" (checkpoint.rs)

def dress_of(g, t):
    r = g.remote.call(g.p.u32(g.p.u32(t) + 0x508), (), this=t)
    return g.p.cstr(r, 80) if r else None

def door_world(g, d):
    """Door2_01's geometry: (world spot by its parent chain, unrotated; open status +0x7d: 3 = closed)."""
    o = g.p.u32(d + 0x91); p = np.zeros(3)
    for _ in range(12):
        if not o: break
        p += np.array(struct.unpack("<3f", g.p.read(o + 8, 12))); o = g.p.u32(o + 0x44)
    return p, g.p.u32(d + 0x7d)

def find_door(g, call, name):
    for i in range(16):
        d = call("c47menu_sv_door", i)
        if not d: return 0
        if g.p.cstr(g.p.u32(g.p.u32(d + 0x91) + 0x34), 40) == name: return d
    return 0

def saves():
    return {f: os.path.getmtime(f) for f in glob.glob(os.path.join(ts.SAVES, "**", "*.sav"), recursive=True)}

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1", "invisible 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    checks = {}
    try:
        tc.to_mission(g); tc.wait_limo(g)
        tc.keep_alive(g)
        call("c47menu_sv_set_difficulty", 0)
        dlc = g.p.modules()["hitmandlc.dlc"]
        cs = tc.chars(g); start = np.array(g.hero_pos())
        missing = [n for n in (DRAGGED, STRIPPED, CLOSET) if n not in cs]
        if missing: raise RuntimeError("C1_2 has no %s" % missing)
        door = find_door(g, call, "Door2_01")
        dp, dst = door_world(g, door) if door else (None, None)
        print("Door2_01 at %s, status %s" % (None if dp is None else dp.round(), dst))
        # --- CLOSET: C1-4_Storage07's box is x -500..0, y 100..500, z 2600..3100 (centre, extents); Door2_01 (group at
        # x -490, z 2802) is in its west wall: the room is east of the door's plane x = -490 (scratch/closet_probe2.py:
        # 47 stands at (-370, 114, 2802)). 1.5 m inside, mid-room.
        side = 1.0
        spot = (float(dp[0]) + 150.0, float(dp[1]) + 10.0, float(dp[2]))
        # (tc.move with the guard's own +0x8c4 matrix put him at z NaN: a living NPC's is no rotation - use 47's)
        bm = g.remote.alloc(g.p.read(g.hero() + 0x8c4, 36) + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *spot) + bytes(4))
        g.remote.call(g.p.u32(g.p.u32(cs[CLOSET]) + 0x5a0), (bm, bp), this=cs[CLOSET]); tc.run(g, 0.5)
        print("closet guard put at %s (asked %s)" % (np.round(g.char_pos(cs[CLOSET])), np.round(spot)))
        # --- the three deaths
        for nm in (CLOSET, STRIPPED, DRAGGED):
            rgt.ragdoll_kill(g, cs[nm], (0.0, 0.0, 0.0)); sd.set_state(g, cs[nm], "Being.SleepForEver")
        for _ in range(8): sd.heal(g); tc.run(g, 0.5)
        # --- STRIPPED: 47 in its outfit, the body nude
        outfit = dress_of(g, cs[STRIPPED])
        h = g.hero()
        g.remote.call(g.p.u32(g.p.u32(h) + 0x504), (g.remote.alloc(outfit.encode() + b"\0"), dlc + DRESS_PATH - DLC0), this=h)
        t = cs[STRIPPED]
        g.remote.call(g.p.u32(g.p.u32(t) + 0x268), (tc._msg(g, "MSG_ChangeNude"), 0, 0), this=t); tc.run(g, 1.0)
        worn = tc.dress(g)
        print("stripped: guard's outfit %r; 47 now wears %r, the body %r" % (outfit, worn, dress_of(g, t)))
        checks["set-up: 47 in the guard's outfit, the body nude"] = worn not in (None, "Hero") and dress_of(g, t) == "Nude"
        # --- DRAGGED: 47 beside it, drags it, F5 while dragging
        t = cs[DRAGGED]; p = sd.wpos(g, t)
        for tries in range(3):
            tc.move(g, g.hero(), (float(p[0]) + 70.0, float(p[1]) + 10.0, float(p[2]))); tc.run(g, 0.5)
            if float(np.linalg.norm((np.array(g.hero_pos()) - p)[[0, 2]])) < 150: break
        for i in range(20):
            if not struct.unpack("<I", g.p.read(g.hero() + 0x3034, 4))[0] & 0x2000: break
            tc.run(g, 0.25)
        b0 = sd.bpos(g, t)
        sd.drag(g, t); g.hold("back", 1.5); sd.heal(g); g.hold("back", 1.5)
        b1 = sd.bpos(g, t)
        print("dragged: 47 drags %s, body moved %.0f cm" % (sd.dragging(g), float(np.linalg.norm((b1 - b0)[[0, 2]]))))
        checks["set-up: 47 drags the body before the save"] = sd.dragging(g) and float(np.linalg.norm((b1 - b0)[[0, 2]])) >= 25
        lay = {}
        for tries in range(5):
            sd.heal(g); old = saves()
            lay = {nm: sd.bpos(g, cs[nm]) for nm in (DRAGGED, STRIPPED, CLOSET)}
            if "--release" in sys.argv and sd.dragging(g): sd.drag(g, 0); tc.run(g, 0.5); print("PROBE drag released before F5")
            drag_at_f5 = sd.dragging(g)
            g.press("f5"); tc.run(g, 1.5)
            new = saves()
            if any(f not in old or new[f] > old[f] for f in new): break
            print("  F5 not saved (try %d): sv_f5 %d, sv_msg %#x, blocked %d, 47 state %#x" % (tries + 1, call("c47menu_sv_f5"),
                  call("c47menu_sv_msg"), call("c47menu_sv_blocked"), struct.unpack("<I", g.p.read(g.hero() + 0x3034, 4))[0]))
            tc.run(g, 2.0)
        checks["quicksave written while 47 drags"] = bool(saves()) and drag_at_f5
        checks["set-up: the closet body lies in the room"] = abs(float(lay[CLOSET][1]) - float(dp[1])) < 60 and (lay[CLOSET][0] - dp[0]) * side > 20
        print("at the save: %s; ck_nude %#x" % ({k: v.round() for k, v in lay.items()}, call("c47menu_ck_nude")))
        for _ in range(4): sd.heal(g); g.hold("back", 1.5)          # ~6 s more: the body ends > 1 m from its spot at the save
        sd.drag(g, 0); tc.run(g, 1.0)
        # 47 drags slowly: then the ragdoll is moved 2.5 m whole (test_saves_ragdoll.drag), so the load has to put it back
        try: rgt.drag(g, cs[DRAGGED], np.array([250.0, 0.0, 0.0])); tc.run(g, 3.0)
        except Exception as e: print("  ragdoll move: %s" % e)
        moved_after = float(np.linalg.norm((sd.bpos(g, cs[DRAGGED]) - lay[DRAGGED])[[0, 2]]))
        print("after the save the body was moved %.0f cm further" % moved_after)
        checks["set-up: after the save the dragged body lies >= 150 cm away"] = moved_after >= 150
        tc.move(g, g.hero(), tuple(float(v) for v in start)); tc.run(g, 2.0)
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9"); tc.run(g, 0.3)
        checks["load done"] = al.wait_load(g, call, loads0, "C1_2", True, [0]) and g.alive()
        if checks["load done"]:
            g._hero = 0; tc.run(g, 8.0)
            cs2 = tc.chars(g); nude = call("c47menu_ck_nude")
            print("  ck_nude %#x (saved %d, stripped again %d), ck_laid %#x, ck_world %d" % (nude, nude & 0xffff, nude >> 16,
                  call("c47menu_ck_laid"), call("c47menu_ck_world")))
            for nm in (DRAGGED, STRIPPED, CLOSET):
                t = cs2.get(nm); b = sd.bpos(g, t) if t else None
                fin = b is not None and bool(np.all(np.isfinite(b)))
                off = float(np.linalg.norm(b - lay[nm])) if fin else 1e9
                st = (state(g, t) or "") if t else ""
                print("  after the load %s: at %s, %.0f cm from the save, dead %s, state %s, dress %r" % (nm, None if b is None else b.round(),
                      off, al.dead(g, t) if t else None, st, dress_of(g, t) if t else None))
                checks["%s: within 1 m of its spot at the save" % nm] = fin and off < 100
                checks["%s: dead, script asleep" % nm] = bool(t) and bool(al.dead(g, t)) and st.endswith("SleepForEver")
            # ---- probe (a3-redfix item 2): how far 47 and each body move while he drags, after the load
            def trial(t, tag, secs):
                p = sd.wpos(g, t)
                for tries in range(3):
                    tc.move(g, g.hero(), (float(p[0]) + 70.0, float(p[1]) + 10.0, float(p[2]))); tc.run(g, 0.5)
                    if float(np.linalg.norm((np.array(g.hero_pos()) - p)[[0, 2]])) < 150: break
                for i in range(20):
                    if not struct.unpack("<I", g.p.read(g.hero() + 0x3034, 4))[0] & 0x2000: break
                    tc.run(g, 0.25)
                b0 = sd.bpos(g, t); h0 = np.array(g.hero_pos()); sd.drag(g, t)
                st = struct.unpack("<I", g.p.read(g.hero() + 0x3034, 4))[0]
                n = int(round(secs / 1.5)); trace = []
                for k in range(n):
                    sd.heal(g); g.hold("back", 1.5)
                    trace.append((round(float(np.linalg.norm((np.array(g.hero_pos()) - h0)[[0, 2]]))),
                                  round(float(np.linalg.norm((sd.bpos(g, t) - b0)[[0, 2]])))))
                drg = sd.dragging(g); sd.drag(g, 0); tc.run(g, 1.0)
                print("PROBE %-34s %4.1f s: 47 state %#x, dragging at the end %s; (47 cm, body cm) every 1.5 s: %s"
                      % (tag, secs, st, drg, trace), flush=True)
            t = cs2.get(DRAGGED)
            if t:                                              # the spot: 47 walks there without dragging
                p = sd.wpos(g, t); tc.move(g, g.hero(), (float(p[0]) + 70.0, float(p[1]) + 10.0, float(p[2]))); tc.run(g, 1.0)
                h0 = np.array(g.hero_pos()); g.hold("back", 3.0); tc.run(g, 0.3)
                print("PROBE no drag at DRAGGED's spot +70 x: 47 walked back %.0f cm in 3 s" % float(np.linalg.norm((np.array(g.hero_pos()) - h0)[[0, 2]])), flush=True)
                for ox, oz in ((-70.0, 0.0), (0.0, 70.0), (0.0, -70.0)):   # drag it from the other sides
                    p = sd.wpos(g, t); tc.move(g, g.hero(), (float(p[0]) + ox, float(p[1]) + 10.0, float(p[2]) + oz)); tc.run(g, 1.0)
                    b0 = sd.bpos(g, t); h0 = np.array(g.hero_pos()); sd.drag(g, t)
                    for _ in range(2): sd.heal(g); g.hold("back", 1.5)
                    print("PROBE DRAGGED from side (%+.0f, %+.0f), 3 s back: 47 %.0f cm, body %.0f cm, dragging %s" % (ox, oz,
                          float(np.linalg.norm((np.array(g.hero_pos()) - h0)[[0, 2]])), float(np.linalg.norm((sd.bpos(g, t) - b0)[[0, 2]])),
                          sd.dragging(g)), flush=True)
                    sd.drag(g, 0); tc.run(g, 1.0)
            for secs in (3.0, 12.0):
                if cs2.get(DRAGGED): trial(cs2[DRAGGED], "DRAGGED (dragged at F5)", secs)
                if cs2.get(STRIPPED): trial(cs2[STRIPPED], "STRIPPED (lying at F5)", secs)
            fresh = [n for n, c in cs2.items() if n.startswith("RedDragonMember") and n not in (DRAGGED, STRIPPED, CLOSET)
                     and not al.dead(g, c)]
            if fresh:
                f = cs2[fresh[0]]; rgt.ragdoll_kill(g, f, (0.0, 0.0, 0.0)); sd.set_state(g, f, "Being.SleepForEver")
                for _ in range(8): sd.heal(g); tc.run(g, 0.5)
                for secs in (3.0, 12.0): trial(f, "FRESH %s (killed after the load)" % fresh[0], secs)
            else: print("PROBE no living RedDragonMember left for the fresh body")
            print("PROBE 47 outfit now %r" % tc.dress(g))
    except Exception as e:
        import traceback; traceback.print_exc()
    finally:
        g.close()
        shutil.rmtree(ts.SAVES, ignore_errors=True)

if __name__ == "__main__":
    main()
