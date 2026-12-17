"""Whole-state snapshot / compare for the saves tests (lane 1, tasks/notes/saves-design-v2.md section 5).

snap(g) right before F5, snap(g) again after the load has settled (a few seconds), diff(a, b) -> [text] of every
difference beyond the tolerances. moving(g, secs) measures who walks (call it before the save and after the load;
walkers(before, after) lists who walked and then froze).

Covered:
- 47: spot, health, outfit, item in hand, inventory (model names);
- characters: alive / dead, spot (bodies too), script state;
- world items: count per model, and per model the hidden ones.
Not covered: doors, scene values (their own tests: test_saves_doors / test_saves_scene).
"""
import collections, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "scratch")); sys.path.insert(0, HERE)
import test_checkpoint as tc
import test_saves_alert as ta
import test_quick_items as Q

POS_TOL = 100.0          # cm: a living character / 47 "where he was"
BODY_TOL = 100.0         # cm: a body where it lay

def _pos(g, t):
    try:
        p = np.array(g.char_pos(t), dtype=float)
        return p if np.all(np.isfinite(p)) else None
    except Exception: return None

def _dead(g, t):
    try: return bool(g.p.read(t + 0x76e, 1)[0])
    except OSError: return None

def snap(g):
    from world_items_probe import wrappers
    g._hero = 0; h = g.hero()
    s = {"hero": {"pos": _pos(g, h) if h else None,
                  "hp": struct.unpack("<i", g.p.read(h + 0x3024, 4))[0] if h else None,
                  "dress": tc.dress(g), "hand": Q.in_hand(g, h) if h else None,
                  "inv": sorted(n for _, n, _ in tc.inventory(g))},
         "chars": {}, "items": collections.Counter(), "hidden": collections.Counter()}
    for nm, t in tc.chars(g).items():
        if t == h: continue
        try: st = ta.state(g, t)
        except Exception: st = None
        s["chars"][nm] = {"dead": _dead(g, t), "pos": _pos(g, t), "state": st}
    for o, holder, model, pname, *_ in wrappers(g):
        if not model or pname in ("ROOT", ""): continue
        s["items"][model] += 1
        try:
            if g.p.u32(o + 0x3c) & 0x400: s["hidden"][model] += 1
        except OSError: pass
    return s

def diff(a, b, states=True):
    out = []
    ha, hb = a["hero"], b["hero"]
    if ha["pos"] is not None and hb["pos"] is not None and np.linalg.norm(ha["pos"] - hb["pos"]) > POS_TOL:
        out.append("47 %.0f cm from his saved spot" % np.linalg.norm(ha["pos"] - hb["pos"]))
    for k in ("hp", "dress", "hand", "inv"):
        if ha[k] != hb[k]: out.append("47 %s: %s -> %s" % (k, ha[k], hb[k]))
    for nm, ca in a["chars"].items():
        cb = b["chars"].get(nm)
        if cb is None: out.append("%s missing after the load" % nm); continue
        if ca["dead"] != cb["dead"]: out.append("%s %s -> %s" % (nm, "dead" if ca["dead"] else "alive", "dead" if cb["dead"] else "alive"))
        if ca["pos"] is not None and cb["pos"] is not None:
            d = float(np.linalg.norm(ca["pos"] - cb["pos"]))
            if d > (BODY_TOL if ca["dead"] else POS_TOL):
                out.append("%s%s %.0f cm from its saved spot" % ("body of " if ca["dead"] else "", nm, d))
        elif ca["pos"] is not None:
            out.append("%s%s has no position after the load" % ("body of " if ca["dead"] else "", nm))
        if states and not ca["dead"] and ca["state"] != cb["state"]:
            out.append("%s state %s -> %s" % (nm, ca["state"], cb["state"]))
    for m in set(a["items"]) | set(b["items"]):
        if a["items"][m] != b["items"][m]: out.append("world %s: %d -> %d" % (m, a["items"][m], b["items"][m]))
        if a["hidden"][m] != b["hidden"][m]: out.append("world %s hidden: %d -> %d" % (m, a["hidden"][m], b["hidden"][m]))
    return out

def moving(g, secs):
    """{name: cm moved (x/z) in `secs` of game time} for the living characters."""
    def at():
        return {nm: p for nm, t in tc.chars(g).items() if not _dead(g, t) for p in [_pos(g, t)] if p is not None}
    a = at(); tc.run(g, secs); b = at()
    return {nm: float(np.linalg.norm((b[nm] - a[nm])[[0, 2]])) for nm in a if nm in b}

def walkers(before, after, walk=80.0, still=50.0):
    """Characters that walked (> walk cm) before the save and stand still (< still cm) after the load."""
    return sorted(nm for nm, d in before.items() if d > walk and after.get(nm, 0.0) < still)
