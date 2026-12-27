"""C1_3 (Q19) trace: plays the given steps of walks/C1_3.ini as play_c1_3 does and, from the kill on, logs every
second of game time 47 (pos, hp, dragging) and every guard / police character within 40 m (pos, distance, state;
state changes of all of them). One game, reads memory only; real input only (walklib).

  python trace_c1_3.py STEP [STEP ...] [--name NAME]

STEPs are walks/C1_3.ini step names in play order (start red suit hide amulet enter chief amulet_drop exit); the
run stops at the first step that fails. Log: test-results/playthrough/C1_3_<stamp>_<NAME or trace>.log. Hide
pictures: set C47_HIDE_SHOTS to a folder (not C47_WALK_SHOTS: its loadout picture moves the whole run)."""
import os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import walklib

args = sys.argv[1:]
name = "trace"
if "--name" in args:
    i = args.index("--name"); name = args[i + 1]; del args[i:i + 2]
want = args
if not want or any(a.startswith("-") for a in want):
    raise SystemExit(__doc__)
OUT = os.path.join(walklib.C47, "tools", "test-results", "playthrough")
os.makedirs(OUT, exist_ok=True)
logf = open(os.path.join(OUT, "C1_3_%s_%s.log" % (time.strftime("%Y-%m-%d_%H%M"), name)), "w", encoding="utf-8")


def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); logf.write(s + "\n"); logf.flush()


walklib.S["teleport_legs"] = 0
lv = walklib.Level("C1_3")
bad = [s for s in want if s not in lv.steps]
if bad: raise SystemExit("no such step: %s (steps: %s)" % (bad, " ".join(lv.steps)))
lv.steps = [s for s in lv.steps if s in want]
g, call = walklib.start_game(lv.name)
w = walklib.Walk(g, call, lv.zip, log=log); w.lv = lv

last = [-1.0]; seen = {}; tracing = [False]


def trace():
    try: t = w.t()
    except Exception: return
    if t - last[0] < 1.0: return
    last[0] = t
    try: p = w.pos(); hp = w.hp(); dr = w.dragging()
    except Exception as e: log("   T%.1f 47: %s" % (t, e)); return
    rows = []
    for n, c in w.chars().items():
        if not any(k in n for k in ("Guard", "Police", "Cop")): continue
        try:
            q = np.array(g.char_pos(c)); d = float(np.linalg.norm((q - p)[[0, 2]]))
            st = w.state(n)
            if seen.get(n) != st: log("   T%.1f STATE %s -> %s at %s (%.0f m from 47)" % (t, n, st, np.round(q), d / 100)); seen[n] = st
            if d < 4000: rows.append("%s %.0fm %s" % (n, d / 100, st.split(".")[-1]))
        except Exception: pass
    log("   T%.1f 47 %s hp %s drag %s | %s" % (t, np.round(p), hp, dr, "; ".join(rows)))


orig_tick = walklib.Walk.tick


def tick(self, frames, stop=None):
    for k in range(frames):
        orig_tick(self, 1, stop=stop)
        if tracing[0]: trace()
        if stop is not None and stop(): return


walklib.Walk.tick = tick
orig_step = g.step


def step(frames=1, timeout=60):
    for k in range(frames):
        orig_step(1, timeout)
        if tracing[0]: trace()


g.step = step
try:
    for st in lv.steps:
        if st == "red": tracing[0] = True
        try: walklib.play(w, lv, st)
        except Exception as e:
            log("   step %s: %r" % (st, e)); break
        res = walklib.checks(w, lv, st)
        log("   checks after %s: %s" % (st, ", ".join("%s %s" % (k, "ok" if v else "FAIL") for k, v in res.items())))
    for k in range(10): g.advance(1.0); trace()
finally:
    try: g.close()
    except Exception: pass
