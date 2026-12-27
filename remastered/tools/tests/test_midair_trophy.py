"""Automated headless test: trophy "Midair Grab" (feature `midair_trophy`, c47menu trophy_air.rs, [Trophies] MidairGrab=1).

Real route into C1_2, ini [Trophies] MidairGrab=1 MidairMs=900. The plugin watches the Item wrappers held by characters:
  1. a guard holding a weapon is killed (the scripts' Die native); the moment the weapon wrapper leaves his hand (parent =
     a level group) 47 picks it up with the engine's own message (MSG_PICKUPITEM, as scratch/item_msg_probe.py): the weapon
     was released a moment ago -> the trophy is awarded (export c47menu_air bit 0, AIR_THIS).
  2. in a FRESH mission (another game): the guard is killed, the weapon lands (3 s pass), then 47 picks it up -> NO trophy.
Prints the weapon's displacement after its release (does the wrapper's position move while it falls?) and how long the
release took. `--stock`: no plugin -> expected FAIL.
"""
import os, sys, shutil, struct, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "scratch"))
import headless
import test_checkpoint as tc
from world_items_probe import wrappers
from item_msg_probe import send

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Trophies", "MidairGrab", "0")]   # trophy_air.rs:149 (no_plugin would crash in plugin_call; batch 7 notes)
PLUG = os.path.join(TOOLS, "test-results", "midair_plugin")
os.makedirs(PLUG, exist_ok=True); shutil.copy2(tc.ASI, os.path.join(PLUG, "c47menu.asi"))
with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
    f.write("[Menu]\nWaitAfterDeath=1\n[Trophies]\nMidairGrab=1\nMidairMs=900\n")
ASI = os.path.join(PLUG, "c47menu.asi")

def held(g):
    cs = tc.chars(g)
    for w in wrappers(g):
        if w[3] in cs: return w, cs[w[3]]
    return None, None

def parent_name(g, o):
    par = g.p.u32(o + 0x44)
    return g.p.cstr(g.p.u32(par + 0x34), 40) if par else ""

def kill_and(g, victim, w, grab, wait_land=0.0):
    """kill `victim`; when his weapon `w` leaves his hand: grab at once (grab=True) or after wait_land s."""
    die = g.p.modules()["hitmandlc.dlc"] + (tc.DIE - 0x0fcc0000)
    cs = set(tc.chars(g)); g.remote.call(die, (), this=victim)
    t0 = time.time(); rel = None
    while time.time() - t0 < 6:
        tc.run(g, 0.03)
        if parent_name(g, w[0]) not in cs: rel = time.time() - t0; break
    print("  weapon %s left the hand after %s s (parent now %r)" % (w[2], None if rel is None else round(rel, 2), parent_name(g, w[0]) if rel else None))
    if rel is None: return False
    if wait_land: tc.run(g, wait_land)
    send(g, "MSG_PICKUPITEM", w[8]); tc.run(g, 1.0)
    return True

def one(stock, grab):
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[] if stock else [ASI])
    call = (lambda name, *a: 0) if stock else (lambda name, *a: g.plugin_call(ASI, name, a))
    try:
        tc.to_mission(g); tc.run(g, 3.5)                 # (the plugin scans for held weapons once a second)
        w, victim = held(g)
        print("held weapon:", w and (w[2], w[3]))
        if w is None: return None
        print("hooks: %#x" % call("c47menu_air"))
        ok = kill_and(g, victim, w, grab, 0.0 if grab else 3.0)
        st = call("c47menu_air")
        print("after the pickup: air %#x awarded %d released %d, max move %d cm, parent %r" % (st, st & 1, (st >> 8) & 0xff, call("c47menu_air_test", 1), parent_name(g, w[0])))
        return ok, st & 1, (st >> 8) & 0xff
    finally:
        g.close()

def main():
    stock = "--stock" in sys.argv
    checks = {}
    r = one(stock, True)
    checks["midair pickup: trophy"] = bool(r) and r[0] and r[1] == 1
    r = one(stock, False)
    checks["pickup after landing: no trophy"] = bool(r) and r[0] and r[1] == 0 and (r[2] >= 1 or stock)
    for k, v in checks.items(): print("%-40s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
