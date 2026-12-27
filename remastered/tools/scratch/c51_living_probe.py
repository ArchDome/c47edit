"""C5_1: where the living stand around an F5 -> F9, against the same game's own no-load trajectory.

  python tools/scratch/c51_living_probe.py      (env: SETTLE=60 game s before the F5, AFTER=25 s recorded after
                                                 the F5 and after the load, KILLS=n SWAT engine-killed first, OUT=file.json)
One game (lockstep, hidden, muted, own profile): level list -> C5_1 -> Easy; SETTLE s; F5 at game time T; 47 stands;
AFTER s recorded (= the control: what the level does with NO load from T on); F9; every 0.25 s during the load and
AFTER s after it: game time, the scripts' clock, sv_dbg (placed count), every living character's group position
(the soak's reading, +0x44 -> +8). Prints per character: distance from the saved spot at load end +0 / +1.5 / +5 /
+10 / +20 s, and the control's distance at the same time after the save.
Read-only on the install (saves folder of the TEST install is cleared, like the saves tests). RUN_ALONE.
"""
import json, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import numpy as np
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
from test_saves_alert import state as script_state

ASI = tc.ASI
SETTLE = float(os.environ.get("SETTLE", "60"))
AFTER = float(os.environ.get("AFTER", "25"))
KILLS = int(os.environ.get("KILLS", "0"))
WORLD = os.environ.get("WORLD", "1") == "1"     # also each one's world position (one game-thread call per sample)
OUT = os.environ.get("OUT", os.path.join(TOOLS, "test-results", "c51_living_probe.json"))


def batch_wpos(g, tlos):
    """Every character's own world position (vfunc 0x190, the plugin's own_pos / what sv_save stores) in ONE game-thread
    call (al.wpos costs a frame per character)."""
    n = len(tlos)
    buf = g.remote.alloc(bytes(64 + 16 * n)); P = lambda v: struct.pack("<I", v)
    code = b"\x60"
    for i, t in enumerate(tlos):
        code += b"\x68" + P(buf + 64 + 16 * i) + b"\x68" + P(buf) + b"\xb9" + P(t) + b"\x8b\x01\xff\x90" + P(0x190)
    code += b"\x61\xc2\x04\x00"
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)
    raw = g.p.read(buf + 64, 16 * n)
    return [list(struct.unpack_from("<3f", raw, 16 * i)) for i in range(n)]


def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI], cmds=["giveall"])
    call = lambda n, *a: g.plugin_call(ASI, n, a) or 0
    rec = {"settle": SETTLE, "kills": KILLS}
    def sample():
        out = {}; ts_ = []
        seen = {}
        for t in g.characters():                    # every character: tc.chars keeps ONE per name (a dict)
            if t == g.hero(): continue
            try: nm = g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
            except OSError: continue
            if nm.startswith("Hero"): continue
            k = seen.get(nm, 0); seen[nm] = k + 1
            if k: nm = "%s@%d" % (nm, k)              # the k-th of that name in object-table order
            d = al.dead(g, t); p = al.pos(g, t)
            try: sk = g.p.u32(t + 0x1f6)                   # saves.rs has_skeleton: no block = not saved / not placed
            except OSError: sk = 0
            out[nm] = [bool(d), None if p is None else [float(x) for x in p], None, bool(sk), script_state(g, t)]; ts_.append((nm, t))
        if WORLD:
            try:
                for (nm, t), w in zip(ts_, batch_wpos(g, [t for _, t in ts_])): out[nm][2] = w if all(np.isfinite(w)) else None
            except Exception as e: print("wpos:", e)
        return out
    try:
        g.capture_log(); g.menu_start_level("C5_1")
        sc = [l for l in g.take_log() if "cene" in l]
        if not any("C5_Sanitarium\\C5_1" in l for l in sc): print("C5_1 did not start", sc[-3:]); return
        g.press("esc"); g.advance(8.0); g.press("esc"); g.advance(3.0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.press("esc"); tc.run(g, 5.0)
        call("c47menu_sv_set_difficulty", 0); tc.run(g, 1.0)
        g.hold("forward", 1.5); tc.run(g, 1.0)
        t_ready = g.time()
        if SETTLE > t_ready: tc.run(g, SETTLE - t_ready)
        if KILLS:
            import test_saves_ragdoll as rgt
            sw = [(nm, t) for nm, t in tc.chars(g).items() if nm.startswith("Police SWAT") and al.dead(g, t) is False][:KILLS]
            for nm, t in sw: rgt.ragdoll_kill(g, t, (0.0, 0.0, 0.0)); tc.run(g, 1.0); print("killed", nm)
        # F5
        f0 = call("c47menu_sv_dbg") & 0xff
        for k in range(10):
            s0 = sample(); T = g.time(); g.press("f5"); tc.run(g, 1.5)
            if call("c47menu_sv_dbg") & 0xff > f0: break
            tc.run(g, 4.0)
        else: print("F5 refused"); return
        print("F5 at game time %.2f; 47 at %s; %d characters" % (T, np.round(g.hero_pos()), len(s0)))
        rec["T"] = T; rec["save"] = s0
        ctrl = []                                   # no load: the level's own course from T on
        while g.time() - T < AFTER + 1.5:
            ctrl.append([g.time() - T, sample()]); tc.run(g, 0.25)
        rec["ctrl"] = ctrl
        # F9
        if os.environ.get("SKIP"): call("c47menu_sv_skip", int(os.environ["SKIP"]))   # saves.rs SV_SKIP: bisect the load's steps
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); w0 = time.time(); g.press("f9"); g.step(3)
        during = []; done_at = None; scenes = []
        while time.time() - w0 < 150:
            tc.run(g, 0.25)
            scenes += [l.rstrip()[-40:] for l in g.take_log() if "cene" in l]
            dbg = call("c47menu_sv_dbg"); st = call("c47menu_sv_state")
            try: s = sample(); gt = g.time()
            except Exception: s = {}; gt = None
            during.append([gt, dbg, st, call("c47menu_sv_noskel"), s])
            if time.time() - w0 > 3 and ((dbg >> 8) & 0xff) > loads0 and (st >> 28) == 0:
                done_at = len(during) - 1; break
        print("load %s in %.1f s wall; scenes %s; placed %d, noskel %d, sv_err %#x, tofs %s" % (
              "done" if done_at is not None else "NOT done", time.time() - w0, scenes[-4:], (call("c47menu_sv_dbg") >> 16) & 0xff,
              call("c47menu_sv_noskel"), call("c47menu_sv_err"), call("c47menu_sv_tofs")), "shared_live %#x" % call("c47menu_sv_shared_live"))
        rec["during"] = during
        after = []; g0 = g.time()
        while g.time() - g0 < AFTER:
            after.append([g.time() - g0, sample()]); tc.run(g, 0.25)
        rec["after"] = after
    finally:
        try: g.close()
        except Exception as e: print("close:", e)
        shutil.rmtree(ts.SAVES, ignore_errors=True)
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w") as f: json.dump(rec, f)
        print("wrote", OUT)
    report(rec, 1); report(rec, 2)


def report(rec, k=1):
    print("== %s positions ==" % ("group (+0x44 -> +8, the soak's)" if k == 1 else "world (vfunc 0x190, the plugin's)"))
    s0 = rec["save"]; ctrl = rec["ctrl"]; after = rec["after"]
    def at(series, secs):
        return min(series, key=lambda e: abs(e[0] - secs))[1]
    marks = [0.0, 1.5, 5.0, 10.0, 20.0]
    print("%-28s %s | %s" % ("distance from saved spot (cm)", " ".join("ld+%-5g" % m for m in marks), " ".join("ct+%-5g" % m for m in marks)))
    over = 0; n = 0
    for nm, e0 in sorted(s0.items()):
        dead, p = e0[0], e0[k] if len(e0) > k else None
        if dead or p is None: continue
        P = np.array(p)
        def dist(snap):
            e = snap.get(nm)
            return None if not e or len(e) <= k or e[k] is None else float(np.linalg.norm(np.array(e[k]) - P))
        ld = [dist(at(after, m)) for m in marks]; ct = [dist(at(ctrl, m)) for m in marks]
        n += 1; over += (ld[1] or 0) > 200
        f = lambda v: "   -   " if v is None else "%7.0f" % v
        flag = " <-- >2 m at +1.5" if (ld[1] or 0) > 200 else ""
        print("%-28s %s | %s%s" % (nm[:28], " ".join(f(v) for v in ld), " ".join(f(v) for v in ct), flag))
    print("over 2 m at load +1.5 s: %d of %d" % (over, n))


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--report":
        r = json.load(open(sys.argv[2])); report(r, 1); report(r, 2)
    else: main()
