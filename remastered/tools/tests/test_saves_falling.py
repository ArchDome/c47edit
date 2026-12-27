"""No save while 47 is falling (c47menu saves.rs, owner 2026-12-09: "prohibit the player from saving with the reason
why"). C1_4, Easy (unlimited quicksaves), god + keep_alive:
  1. fall: 47 is put 20 m above the floor (C1_4's start: he lands on a roof 3.3 m up); once he drops (falling = > 600 cm/s down over 250 ms), F5 -> refused with "Can't save while falling - try again on
     solid ground" (sv_msg 16, the refusal counter + 1, no new quicksave file); after he lands, F5 -> "Quicksaved".
  2. stairs: 47 at the top of the Triad HQ stairs (where RedDragonMemberTriadHQStairsUp stands; the guard is moved
     away). The walk direction that changes his height most is the stairs. F5 while walking it, while walking back,
     while running down and while crouch-walking down -> each "Quicksaved", and the falling flag never set on the stairs.
Muted, off-screen, posted keys only. RUN_ALONE (saves folder). Exit 0 = PASS.
"""
import glob, os, sys, time, struct, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import numpy as np
import headless
import test_checkpoint as tc, test_saves as ts, test_saves_all_levels as al

RUN_ALONE = True
# mutate.py: saves off -> sv_fall_tick never runs (sv_tick returns, saves.rs:1135) -> red at "the falling flag comes up".
# The refusal has no switch of its own
MUTATE = [("feature_off", "saves")]
ASI = tc.ASI
MSG_QUICK, MSG_FALLING = 12, 16
STAIRS_GUARD = "RedDragonMemberTriadHQStairsUp"

def y_of(g):
    return struct.unpack("<f", g.p.read(g.hero() + 0x8ec, 4))[0]

def hp_of(g):
    return struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]

def quicksave_mtime():
    f = ts.quick_saves()
    return max(os.path.getmtime(x) for x in f) if f else 0.0

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1", "giveall"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda n, *a: g.plugin_call(ASI, n, a)
    checks = {}
    def msg(): return call("c47menu_sv_msg") & 0xff
    def falls(): return call("c47menu_sv_falling") >> 8
    def f5_now():
        call("c47menu_sv_msg")      # (no reset export: the message id is read after)
        m0 = quicksave_mtime(); g.press("f5"); tc.run(g, 1.5)
        return msg(), quicksave_mtime() > m0
    try:
        al.to_level(g, al.ROW["C1_4"], True)
        tc.keep_alive(g, hp=5000)       # C1_4's guards shoot him on the stairs: one burst between top-ups to 150 killed him on a busy PC (022 checks: F5 "dead", then no 47)
        call("c47menu_sv_set_difficulty", 0)
        tc.run(g, 3.0); g._hero = 0
        # ---- 1. a fall from 20 m
        p = np.array(struct.unpack("<3f", g.p.read(g.hero() + 0x8e8, 12)))
        fl0 = falls()
        tc.move(g, g.hero(), tuple(float(v) for v in p + np.array([0.0, 2000.0, 0.0])))
        t0 = time.time(); seen = False
        while time.time() - t0 < 4.0:
            tc.run(g, 0.03)
            if call("c47menu_sv_falling") & 1: seen = True; break
        y_f5 = y_of(g); m0 = quicksave_mtime(); g.press("f5"); tc.run(g, 0.4)
        m_fall = msg()
        tc.run(g, 3.0)
        print("fall: falling seen %s, F5 at y %.0f (floor %.0f): message %d, refusals %d -> %d, file written %s, now y %.0f" % (
              seen, y_f5, p[1], m_fall, fl0, falls(), quicksave_mtime() > m0, y_of(g)))
        checks["fall: the falling flag comes up"] = seen
        checks["fall: F5 mid-air is refused with the falling message"] = m_fall == MSG_FALLING and falls() == fl0 + 1
        checks["fall: no quicksave written mid-air"] = quicksave_mtime() == m0
        checks["fall: the flag is down after landing"] = call("c47menu_sv_falling") & 1 == 0
        m, wrote = f5_now()
        print("landed: F5 -> message %d, file written %s" % (m, wrote))
        checks["landed: F5 saves"] = m == MSG_QUICK and wrote
        # ---- 2. the Triad HQ stairs
        cs = tc.chars(g); t = cs.get(STAIRS_GUARD)
        if not t: raise RuntimeError("C1_4 has no %s" % STAIRS_GUARD)
        top = np.array(al.pos(g, t))
        tc.move(g, t, tuple(float(v) for v in top + np.array([0.0, 0.0, 3000.0]))); tc.run(g, 0.5)   # the guard out of the way
        top = np.array([-120.0, 460.0, 11340.0])       # on the flight itself: the guard's own spot is a flat corridor by now, (535, 700, 11790) on 12-26
        def to_top():
            tc.move(g, g.hero(), tuple(float(v) for v in top + np.array([0.0, 100.0, 0.0]))); tc.run(g, 1.5)
        best = None
        for d in ("forward", "back", "left", "right"):
            to_top(); y0 = y_of(g); g.hold(d, 1.5); y1 = y_of(g)
            print("  from the top, %-7s 1.5 s: height %+.0f cm (47 health %d)" % (d, y1 - y0, hp_of(g)))
            if best is None or abs(y1 - y0) > abs(best[1]): best = (d, y1 - y0)
        d, dy = best
        checks["stairs: found (a walk changes 47's height > 30 cm)"] = abs(dy) > 30
        back = {"forward": "back", "back": "forward", "left": "right", "right": "left"}[d]
        down = d if dy < 0 else back
        flagged = []
        def save_while(keys, start_top, tag):
            if start_top: to_top()
            for k in keys: g.key_down(k)
            t0 = time.time(); y0 = y_of(g); fl = False; tr = []
            def sample():
                nonlocal fl
                tc.run(g, 0.03); fl = fl or bool(call("c47menu_sv_falling") & 1); tr.append((g.time(), y_of(g)))
            while time.time() - t0 < 0.7: sample()
            m0 = quicksave_mtime(); g.press("f5")
            while time.time() - t0 < 1.6: sample()
            vmax = 0.0
            for i in range(len(tr)):
                for j in range(i):
                    if tr[i][0] - tr[j][0] >= 0.1: vmax = max(vmax, (tr[j][1] - tr[i][1]) / (tr[i][0] - tr[j][0]))
            print("    trace (game s, y):", [(round(a, 2), round(b)) for a, b in tr][::3], "max drop %.0f cm/s over >= 0.1 s" % vmax)
            for k in keys: g.key_up(k)
            tc.run(g, 1.0)
            m = msg(); wrote = quicksave_mtime() > m0
            print("  %-22s height %+.0f cm: message %d, file written %s, falling flag %s (sv_f5 %s, blocked %s)" % (tag, y_of(g) - y0, m, wrote, fl,
                  call("c47menu_sv_f5"), call("c47menu_sv_blocked")))
            checks["stairs: F5 %s saves" % tag] = m == MSG_QUICK and wrote
            if fl: flagged.append(tag)
        save_while([d], True, "walking (%s)" % d)
        save_while([back], False, "walking back (%s)" % back)
        def to_down_start():                         # the top if `d` goes down, else the bottom (2 s along `d`)
            to_top()
            if down != d: g.hold(d, 2.0); tc.run(g, 0.5)
        to_down_start(); save_while(["run", down], False, "running down")
        to_down_start(); g.press("sneak"); tc.run(g, 0.8)          # crouch is a toggle (Space)
        save_while([down], False, "crouch-walking down"); g.press("sneak"); tc.run(g, 0.8)
        checks["stairs: never seen as falling"] = not flagged
    finally:
        g.close()
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-60s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
