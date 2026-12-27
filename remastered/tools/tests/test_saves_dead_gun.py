"""Automated headless test: a dead guard's gun lying on the floor at the save lies there after the load.
Found by test_playthrough_messy (C1_2, seed 47, 2026-12-25): one Uzi on the ground at the save, none after the load.
Cause: the engine lists 47's items in blocks of 32 and the plugin read only the first; with more than 32 items the Uzi the load
gave him to put down was never found, so never dropped (and each check gave him one more). So the fault needs --giveall.

Route: menu -> C1_2 -> laptop -> power, Easy, god mode, invisible, `--giveall`: 47 carries everything,
as in the soak that found it; without it he has the laptop's start items. The nearest BlueLotusMember with a Uzi draws it (the engine's own PullWeapon) and dies; the gun falls. F5, F9. Then, for
10 s: as many Uzis as before lie in the level, within 1.5 m of each old spot; 47 has the items he had; the man is dead.
Printed: the plugin's counters (restore: kept / moved / made / taken; check: missing / dropped again / given again) and the
ref numbers of the Uzi's kind (SubUzi, the word before the object; 0 = the engine has not numbered it yet).
`--guns N`: N guards killed, N guns on the floor (default 1). `--again`: a second F5 / F9 after the first.  RUN_ALONE (~4 min)."""
import collections, os, shutil, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "scratch"))
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
from world_items_probe import wrappers
from item_msg_probe import inv

RUN_ALONE = True
RUN_ALL_SPLIT = [["--giveall", "--guns", "2"], []]
# mutate.py: SV_SKIP 8 = the load leaves the world items out -> red at "the gun lies there after the load"
MUTATE = [("const", "SV_SKIP", 8)]
SV_SKIP = 0
ASI = sys.argv[sys.argv.index("--asi") + 1] if "--asi" in sys.argv else tc.ASI
LEVEL, MODEL, KIND = "C1_2", "Uzi", "SubUzi"
PULL = 0x0fdff720
AGAIN = "--again" in sys.argv
GIVEALL = "--giveall" in sys.argv
GUNS = int(sys.argv[sys.argv.index("--guns") + 1]) if "--guns" in sys.argv else 1

def pull(g, t):
    fn = tc._rb(g) + PULL
    g.game_thread_call(g.remote.alloc(b"\xb9" + struct.pack("<I", t) + b"\xb8" + struct.pack("<I", fn) + b"\xff\xd0\xc2\x04\x00"), 0); g.step(1)

def kind_ref(g):
    """The raw ref of the kind's template (0 = not numbered yet), None = not in this level."""
    mgr = g.p.u32(g.sysinterface() + 0x59); db = g.remote.call(tc._vf(g, mgr, 0x30), (), this=mgr)
    out = g.remote.alloc(bytes(4)); g.remote.call(tc._vf(g, db, 0x9c), (g.remote.alloc(b"Items_Group\0"), out), this=db)
    t = g.p.u32(g.obj(g.p.u32(out)) + 0x70)
    while t:
        if tc._name(g, t) == KIND: return g.p.u32(t - 4)
        t = g.p.u32(t + 0x48)
    return None

def items(g):
    """47's items by model name, sorted. giveall also makes one with no model: a save cannot name it, so it is left out."""
    return sorted(m for _, m in inv(g) if m != "?")

def lying(g):
    """[world position] of the visible Uzis lying in the level (not ROOT's, 47's or a character's)."""
    chars = set(tc.chars(g)); out = []
    for o, holder, model, pname, pos, ppos, mpos, mparn, ref in wrappers(g):
        if model != MODEL or pname in ("ROOT", "Hero", "") or pname in chars or g.p.u32(o + 0x3c) & 0x400: continue
        out.append(np.array(pos, float) + np.array(ppos, float))
    return out

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1", "invisible 1"] + (["giveall"] if GIVEALL else []), lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    checks = {}
    try:
        al.to_level(g, al.ROW[LEVEL], True)
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        tc.keep_alive(g); tc.wait_limo(g); tc.run(g, 2.0)
        print("  %s's ref at the start: %r; Uzis lying: %d" % (KIND, kind_ref(g), len(lying(g))))
        cs = tc.chars(g); hp = np.array(g.hero_pos()); who = []
        for nm in sorted((n for n in cs if n.startswith("BlueLotusMember")), key=lambda n: np.linalg.norm(np.array(g.char_pos(cs[n])) - hp)):
            pull(g, cs[nm]); tc.run(g, 1.5)
            gun = [w for w in wrappers(g) if w[2] == MODEL and w[3] == nm]
            print("  %s, %d cm away, draws: %s" % (nm, np.linalg.norm(np.array(g.char_pos(cs[nm])) - hp), "a Uzi" if gun else "something else"))
            if gun: who.append(nm)
            if len(who) == GUNS: break
        checks["set-up: a guard with a Uzi in his hand"] = len(who) == GUNS
        if len(who) != GUNS: raise RuntimeError("no Uzi")
        for nm in who: al.kill(g, cs[nm])
        tc.run(g, 8.0)
        before = lying(g); items0 = items(g)
        print("  dead: %s; Uzis lying at the save: %s; 47 at %s, has %s; %s's ref %#x" % ([al.dead(g, cs[nm]) for nm in who], [p.tolist() for p in before], np.round(g.hero_pos()), "%d items: %s" % (len(items0), items0), KIND, kind_ref(g)))
        checks["set-up: his gun on the floor"] = len(before) == GUNS
        if len(before) != GUNS: raise RuntimeError("no gun on the floor")
        if SV_SKIP: call("c47menu_sv_skip", SV_SKIP)
        for n in range(1, 3 if AGAIN else 2):
            files = set(os.path.join(d, f) for d, _, fs in os.walk(ts.SAVES) for f in fs if f.endswith(".sav"))
            for _ in range(5):
                g.press("f5"); tc.run(g, 2.0)
                now = set(os.path.join(d, f) for d, _, fs in os.walk(ts.SAVES) for f in fs if f.endswith(".sav"))
                if now - files: break
            checks["%d: saved" % n] = bool(now - files)
            loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
            g.take_log(); g.press("f9"); tc.run(g, 0.3)
            done = al.wait_load(g, call, loads0, LEVEL, True, [0]) and g.alive()
            checks["%d: load done" % n] = done
            if not done: break
            g._hero = 0; print("  load done; %s's ref now %r" % (KIND, kind_ref(g)))
            seen = []
            for s in range(10): tc.run(g, 1.0); seen.append(lying(g))
            it, fx = call("c47menu_sv_items"), call("c47menu_sv_items_fix")
            print("  Uzis lying, each second: %s; at the end %s" % ([len(x) for x in seen], [p.tolist() for p in seen[-1]]))
            print("  restore kept %d moved %d made %d taken %d; check missing %d, dropped again %d, given again %d; %s's ref %r"
                  % (it & 255, it >> 8 & 255, it >> 16 & 255, it >> 24 & 255, fx & 255, fx >> 8 & 255, fx >> 16 & 255, KIND, kind_ref(g)))
            items1 = items(g); cs = tc.chars(g)
            checks["%d: the gun lies there after the load" % n] = len(seen[-1]) >= GUNS
            checks["%d: not more than there were" % n] = len(seen[-1]) <= GUNS
            checks["%d: where it lay (1.5 m)" % n] = all(any(np.linalg.norm(p - b) < 150 for p in seen[-1]) for b in before)
            checks["%d: 47 has the items he had" % n] = items1 == items0
            a, b = collections.Counter(items0), collections.Counter(items1); print("  47 now has %d items; lost %s, more %s" % (len(items1), dict(a - b), dict(b - a)))
            checks["%d: the man is dead" % n] = all(nm in cs and al.dead(g, cs[nm]) for nm in who)
        checks["alive"] = g.alive()
    except Exception as e:
        import traceback; traceback.print_exc()
        print("  error: %s" % e)
    finally:
        g.close()
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    want = 3 + 7 * (2 if AGAIN else 1)
    for k, v in checks.items(): print("  %-55s %s" % (k, "ok" if v else "FAIL"))
    if len(checks) != want: print("  %d of %d checks reached" % (len(checks), want))
    ok = len(checks) == want and all(checks.values())
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
