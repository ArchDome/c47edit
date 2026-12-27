"""Automated headless test: full save step 4 - world items survive a save / load (c47menu saves.rs, world items).

Real route into C1_2 (like test_saves), Easy, no sound. Before the save, with the engine's own item messages on
the game thread (scratch/item_msg_probe.py): 47 picks up the level's R93Tactical (it lies in the street) and drops
his Hardballer, then is moved 6 m away from it. F6 -> Enter -> Esc, then F6 -> Down -> Enter (load), the briefing
laptop's power button.
Expected after the load (the fresh level has the R93 lying there again and 47 the laptop loadout):
  - no R93Tactical in the world, one in 47's inventory (picked up before the save);
  - exactly one Hardballer in the world, none in 47's inventory (dropped before the save);
  - the plugin's world-item counters show it made or moved >= 1 and took >= 1.
  - the re-drop makes no drop sound (drop_spot.rs SILENT: its DropSound zeroed; playtest 020's phantom drop);
  - the Hardballer lies within 1 m of where it lay at the save (drop_spot.rs: the load's re-drop sets the saved
    world position in 47's drop at 0xfd9e5c9, before its rigid body wakes); before that it landed at 47's feet.
`--stock`: without the plugin (expected to FAIL).
"""
import glob, os, shutil, struct, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "scratch"))
import headless
import test_checkpoint as tc
import test_saves as ts
from world_items_probe import wrappers
from item_msg_probe import send, inv

RUN_ALONE = True      # real menu route + wall-clock plugin logic
# mutate.py: SV_SKIP 8 = the load leaves the world items out (saves.rs sv_place_living, c47menu_sv_skip) -> red at "R93
# not in the world" / "Hardballer at its spot"; saves off = no F6 screen -> red at "saved". (no_plugin would crash:
# Bin(ASI) + modules()["c47menu.asi"] for c47menu_ds)
MUTATE = [("const", "SV_SKIP", 8), ("feature_off", "saves")]
SV_SKIP = 0
ASI = tc.ASI

def world(g):
    """[(model, world position)] of items lying in the level (not ROOT / 47 / a character's)."""
    chars = set(tc.chars(g)); out = []
    for o, holder, model, pname, pos, ppos, mpos, mparn, ref in wrappers(g):
        if pname in ("ROOT", "Hero") or pname in chars: continue
        if struct.unpack("<I", g.p.read(o + 0x3c, 4))[0] & 0x400: continue   # hidden (flag 0x400: not drawn, no pickup offer, as the level's own hidden items)
        out.append((model, np.array(pos, float) + np.array(ppos, float)))
    return out

def main():
    stock = "--stock" in sys.argv
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[] if stock else [ASI])
    call = (lambda name, *a: 0) if stock else (lambda name, *a: g.plugin_call(ASI, name, a))
    checks = {}
    try:
        tc.to_mission(g)
        tc.wait_limo(g)                                      # C1_2's limo window: F5/F6 saves are refused until the passengers left the car
        call("c47menu_sv_set_difficulty", 0)
        ds_addr = None
        if not stock:
            from pe_util import Bin
            b = Bin(ASI); ds_addr = g.p.modules()["c47menu.asi"] - b.base + b.exports["c47menu_ds"]
        print("world at the start:", [(m, p.round()) for m, p in world(g)])
        print("inventory:", sorted(m for _, m in inv(g)))
        r93 = [w for w in wrappers(g) if w[2] == "R93Tactical" and w[3] not in ("ROOT", "Hero")]
        hb = [w for w, m in inv(g) if m == "Hardballer"]
        if not r93 or not hb: raise RuntimeError("expected the level's R93 and 47's Hardballer (%d, %d)" % (len(r93), len(hb)))
        send(g, "MSG_PICKUPITEM", r93[0][8]); tc.run(g, 1.0)
        send(g, "MSG_DROPITEM", g.p.u32(hb[0] - 4)); tc.run(g, 3.5)
        # 47 walks off 6 m (where the load puts him back)
        tc.move(g, g.hero(), np.array(g.hero_pos()) + np.array([0.0, 10.0, 600.0])); tc.run(g, 1.0)
        w0 = world(g); hb_at = [p for m, p in w0 if m == "Hardballer"]
        print("at the save: world", [(m, p.round()) for m, p in w0], "; inventory", sorted(m for _, m in inv(g)))
        g.press("f6"); tc.run(g, 1.2); g.press("enter"); tc.run(g, 0.8); g.press("esc"); tc.run(g, 0.8)
        checks["saved"] = len(glob.glob(os.path.join(ts.SAVES, "*.sav"))) >= 1
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        if SV_SKIP: call("c47menu_sv_skip", SV_SKIP)
        g.press("f6"); tc.run(g, 1.2); g.press("arrowdown"); tc.run(g, 0.4)
        g.take_log(); g.press("enter")
        seen = []
        for i in range(240):
            tc.run(g, 0.25); seen += [l for l in g.take_log() if "cene" in l]
            if any("Prescene push C1_HongKong" in l for l in seen) and any(l.rstrip().endswith("C1_2_Laptop") for l in seen[-3:]): break
        tc.power_briefing(g)
        end = time.time() + 60
        while not stock and time.time() < end:
            if ((call("c47menu_sv_dbg") >> 8) & 0xff) > loads0 and (call("c47menu_sv_state") >> 28) == 0: break
            tc.run(g, 0.25)
        tc.run(g, 4.0)                                       # a drop takes ~3 s to land
        g._hero = 0
        w1 = world(g); items = sorted(m for _, m in inv(g)); dbg = call("c47menu_sv_items")
        print("after the load: world", [(m, p.round()) for m, p in w1], "; inventory", items)
        r93 = [(hex(o), hex(struct.unpack("<I", g.p.read(o + 0x3c, 4))[0])) for o, _h, model, *_r in wrappers(g) if model == "R93Tactical"]
        print("R93 wrappers (address, flags; 0x400 = hidden):", r93)
        print("plugin world items %#x (kept %d, moved %d, made %d, taken %d)" % (dbg, dbg & 0xff, (dbg >> 8) & 0xff, (dbg >> 16) & 0xff, dbg >> 24))
        hb1 = [p for m, p in w1 if m == "Hardballer"]
        ds = struct.unpack("<6I", g.p.read(ds_addr, 24)) if ds_addr else None
        off = float(np.linalg.norm(hb1[0] - hb_at[0])) if hb1 and hb_at else None
        print("drop_spot (installed, drops seen, placed, registered, silenced, sound hook) %s; the Hardballer is %s cm from where it lay at the "
              "save (47 was 6 m away)" % (ds, None if off is None else round(off)))
        checks["Hardballer at its spot"] = off is not None and off < 100.0
        checks["R93 not in the world"] = not any(m == "R93Tactical" for m, _ in w1)
        checks["R93 in inventory"] = items.count("R93Tactical") == 1
        checks["Hardballer in the world"] = len(hb1) == 1 and "Hardballer" not in items
        # playtest 020: "after a load 47 seems to drop something - a drop sound, nothing visible": the load's re-drops
        # land without their DropSound (drop_spot.rs SILENT) - every drop placed at a saved spot was silenced
        checks["re-drop silent"] = bool(ds) and ds[5] == 1 and ds[4] >= 1 and ds[4] == ds[2]
        checks["plugin restored"] = ((dbg >> 8) & 0xff) + ((dbg >> 16) & 0xff) >= 1 and dbg >> 24 >= 1
    except (OSError, RuntimeError) as e:
        print("the test stopped early:", e)
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-24s %s" % (k, "ok" if v else "FAIL"))
    ok = len(checks) == 7 and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
