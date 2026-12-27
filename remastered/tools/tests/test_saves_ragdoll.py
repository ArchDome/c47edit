"""Automated headless test (h2-ragdoll lane, prototype): shot bodies keep their fallen pose through F5 / F9.

c47menu.ini [Saves] SavesRagdollPose (ragdoll_pose.rs, off by default; the test switches it on with
c47menu_rg_set). Without it a load re-kills every dead character with the scripts' Die native, which plays a death
animation - a body that fell as a ragdoll comes back in another pose, with no ragdoll at all.
Ragdoll particles are read through the CRagDoll (track-link vfunc 0x240("RagDoll"), +0x14 CPS, particle +0xc).

    python test_saves_ragdoll.py [--case basic|drag|anim|falling|twice|multi] [--stock]

basic   C1_4, real route, Easy, god. The garden patrol guard dies the shot way (BecomeRagDoll, a push); 6 s later his
        16 particles are read; F5, walk off, F9; 4 s after the load the particles are read again.
        Pass: re-killed with a ragdoll (16 finite particles), the pose written and not undone, median particle
        distance < 10 cm and every particle < 40 cm (the saved body was still settling).
drag    as basic, but the settled body is then moved 4 m (all particles shifted + woken: what a drag leaves; a real
        drag by 47 needs input this harness does not drive) and settles again before F5. Same pass rule.
anim    the guard dies the animated way (the scripts' Die native: what knife / fiber-wire / poison / script deaths have
        in common - no ragdoll). Pass: nothing captured, dead after the load, body within 1 m of where it lay.
falling F5 0.25 s after the shot, while the body still flies. Pass: the pose written, not undone, finite, centroid
        within 3 m of the saved one (the body lands from the saved spot; an exact match is not expected).
twice   basic, then a second F5 / walk / F9 of the restored body. Same pass rule for both rounds.
multi   C4_1: the 3 living characters nearest 47 are shot. Pass: all three captured, written, not undone, each within
        the basic rule.
--stock / without the feature: no ragdoll after the load -> FAIL (expected; anim passes either way).
"""
import os, shutil, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al

RUN_ALONE = True
# mutate.py: STOCK = its --stock (c47menu_rg_set(0): the saved ragdoll pose off, the old Die-native re-kill) -> red at
# "ragdoll after the load" / "same pose". The ini key [Saves] SavesRagdollPose=0 can't reach it: the test sets the
# switch itself at run time (c47menu_rg_set, ragdoll_pose.rs:62)
MUTATE = [("const", "STOCK", True)]
STOCK = "--stock" in sys.argv
ASI = tc.ASI
WHO = "AsianBodyguard_YoungGardenPtrl"
BECOME_RAGDOLL = 0x0fe009f0                       # thiscall(TLO, float hit[6]: position, push), ret 4
PSZ = 0x39

def ragdoll_kill(g, t, push):
    p = g.char_pos(t)
    v = g.remote.alloc(struct.pack("<6f", p[0], p[1] + 100.0, p[2], *push))
    fn = g.p.modules()["hitmandlc.dlc"] + (BECOME_RAGDOLL - 0x0fcc0000)
    code = (bytes([0x68]) + struct.pack("<I", v) + bytes([0xb9]) + struct.pack("<I", t) + bytes([0xb8]) + struct.pack("<I", fn)
            + bytes([0xff, 0xd0, 0xc2, 0x04, 0x00]))
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)

def _cps(g, t):
    s = g.remote.alloc(b"RagDoll\0")
    rd = g.remote.call(g.p.u32(g.p.u32(t) + 0x240), (s,), this=t)
    if not rd or g.p.u32(rd + 8) != t: return None, None
    cps = g.p.u32(rd + 0x14)
    n = struct.unpack("<i", g.p.read(cps + 0x28, 4))[0]
    if not 0 < n <= 32: return None, None
    return rd, cps

def particles(g, t):
    """The ragdoll particle positions (None: no ragdoll). Lookup = a name compare in the routine list, no allocation."""
    rd, cps = _cps(g, t)
    if not cps: return None
    n = struct.unpack("<i", g.p.read(cps + 0x28, 4))[0]; arr = g.p.u32(cps + 0xf)
    return np.array([struct.unpack("<3f", g.p.read(arr + i * PSZ + 0xc, 12)) for i in range(n)])

def drag(g, t, d):
    """Moves the whole body by d (cm) and wakes it - the state a drag leaves (positions, no velocity)."""
    rd, cps = _cps(g, t)
    n = struct.unpack("<i", g.p.read(cps + 0x28, 4))[0]; arr = g.p.u32(cps + 0xf)
    for i in range(n):
        q = np.array(struct.unpack("<3f", g.p.read(arr + i * PSZ + 0xc, 12))) + d
        for off in (0x0, 0xc, 0x18): g.p.write(arr + i * PSZ + off, struct.pack("<3f", *q))
    g.p.write(rd + 0x43, b"\0"); g.p.write(rd + 0x44, struct.pack("<i", 60)); g.p.write(rd + 0x1b4, struct.pack("<i", 0))
    g.p.write(cps + 4, b"\0")
    f = struct.unpack("<I", g.p.read(t + 0x75e, 4))[0]; g.p.write(t + 0x75e, struct.pack("<I", f | 0x2000000))

def dbg(call):
    try: d = call("c47menu_rg_dbg")
    except KeyError: d = 0
    return d & 0xff, (d >> 8) & 0xff, (d >> 16) & 0xff, d >> 24

def compare(checks, tag, p0, p1, loose=False):
    ok1 = p1 is not None and len(p1) == len(p0) and bool(np.all(np.isfinite(p1)))
    checks["%s: ragdoll after the load (%d particles, finite)" % (tag, len(p0))] = ok1
    if not ok1: checks["%s: same pose" % tag] = False; return
    d = np.linalg.norm(p1 - p0, axis=1); dc = float(np.linalg.norm(p1.mean(0) - p0.mean(0)))
    print("  %s: particle distance median %.1f cm, max %.1f cm, centroid %.1f cm" % (tag, np.median(d), d.max(), dc))
    if loose: checks["%s: centroid within 3 m" % tag] = dc < 300
    else: checks["%s: same pose (median < 10 cm, max < 40 cm)" % tag] = float(np.median(d)) < 10 and float(d.max()) < 40

def save_load(g, call, level, checks, tag):
    g.press("f5"); tc.run(g, 1.5)
    cap = dbg(call)[0]; print("  %s: captured at the save: %d" % (tag, cap))
    g.hold("back", 1.5); tc.run(g, 0.5)
    loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
    g.press("f9"); tc.run(g, 0.3)
    checks["%s: load done" % tag] = al.wait_load(g, call, loads0, level, True, [0]) and g.alive()
    if not checks["%s: load done" % tag]: raise RuntimeError("load did not finish")
    tc.run(g, 4.0)
    return cap

def main():
    stock = STOCK
    case = sys.argv[sys.argv.index("--case") + 1] if "--case" in sys.argv else "basic"
    level = "C4_1" if case == "multi" else "C1_4"
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1", "invisible 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    checks = {}
    print("== case %s (%s)%s" % (case, level, " --stock" if stock else ""))
    try:
        al.to_level(g, al.ROW[level], True)
        call("c47menu_sv_set_difficulty", 0)
        try: call("c47menu_rg_set", 0 if stock else 1)
        except KeyError: print("  (a build without ragdoll_pose.rs)")
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        if case == "multi":
            tc.run(g, 30.0)                                   # C4_1's intro: 47 reads (0,0,0) until it is over
            cs = {nm: t for nm, t in tc.chars(g).items() if al.skeleton(g, t) and al.dead(g, t) is False}
            hp = np.array(g.hero_pos())
            names = sorted((nm for nm in cs if al.pos(g, cs[nm]) is not None and "Heli" not in nm),
                           key=lambda nm: np.linalg.norm(al.pos(g, cs[nm]) - hp))[:3]
        else:
            cs = tc.chars(g); names = [WHO]
        print("  victims: %s" % names)
        for nm in names:
            if case == "anim": al.kill(g, cs[nm])
            else: ragdoll_kill(g, cs[nm], (0.0, 0.0, 300.0))
        if case == "anim":
            tc.run(g, 6.0)
            p0 = al.pos(g, cs[WHO]); print("  body at %s; ragdoll: %s" % (p0.round(), particles(g, cs[WHO]) is not None))
            cap = save_load(g, call, level, checks, "anim")
            checks["anim: nothing captured (no ragdoll)"] = cap == 0 or stock
            t2 = tc.chars(g).get(WHO)
            checks["anim: dead after the load"] = bool(t2 and al.dead(g, t2))
            p1 = al.pos(g, t2) if t2 else None
            dd = float(np.linalg.norm(p1 - p0)) if p1 is not None else 1e9
            print("  anim: body %.0f cm from where it lay" % dd)
            checks["anim: body within 1 m"] = dd < 100
            raise StopIteration
        tc.run(g, 0.25 if case == "falling" else 6.0)
        if case == "drag":
            sh = [float(v) for v in sys.argv[sys.argv.index("--shift") + 1].split(",")] if "--shift" in sys.argv else [0.0, 0.0, -250.0]
            drag(g, cs[WHO], np.array(sh)); tc.run(g, 6.0)
            print("  dragged; track-link position now %s" % np.array(g.char_pos(cs[WHO])).round())
        p0 = {nm: particles(g, cs[nm]) for nm in names}
        checks["ragdolls at the save"] = all(p is not None and bool(np.all(np.isfinite(p))) for p in p0.values())
        if not checks["ragdolls at the save"]: raise RuntimeError("no ragdoll before the save")
        for nm, p in p0.items(): print("  %s saved: centroid %s, spread %.0f cm" % (nm, p.mean(0).round(), np.linalg.norm(p - p.mean(0), axis=1).max()))
        rounds = 2 if case == "twice" else 1
        for r in range(rounds):
            tag = "round %d" % (r + 1)
            cap = save_load(g, call, level, checks, tag)
            c, w, s, u = dbg(call)
            print("  %s: rg_dbg captured %d, written %d, skipped %d, undone %d" % (tag, c, w, s, u))
            checks["%s: all captured, written, none undone" % tag] = c == len(names) and w == len(names) and u == 0
            cs2 = tc.chars(g)
            p1 = {}
            for nm in names:
                t2 = cs2.get(nm)
                checks["%s: %s dead after the load" % (tag, nm[:30])] = bool(t2 and al.dead(g, t2))
                p1[nm] = particles(g, t2) if t2 else None
                compare(checks, "%s %s" % (tag, nm[:30]), p0[nm], p1[nm], loose=case == "falling")
            if r + 1 < rounds:
                tc.run(g, 3.0); cs = cs2
                p0 = {nm: particles(g, cs[nm]) for nm in names}
    except StopIteration:
        pass
    except Exception as e:
        print("  error: %s" % e)
    finally:
        g.close()
    ok = bool(checks) and all(checks.values()) and len(checks) >= 4
    for k, v in checks.items(): print("  %-70s %s" % (k, "ok" if v else "FAIL"))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
