"""Automated headless test (owner playtest 009: "after a load 47 keeps trying to drop an Uzi (giveall used earlier)", "bodies gone"):
C1_2, real route, Easy, god, giveall (2 Uzi, Deagle, MP5). Two characters killed (weapons fall), F5, walk off, Esc if a pointer is up
(a shown menu pointer makes F9 do nothing, by design), F9. After the load: 47's inventory is as saved, nothing in his hand for 10 s
(no drop attempts), the world items are as at the save, the bodies are back where they were. RUN_ALONE; scratch/witems_giveall_probe.py
is the print-everything version."""
import os, sys, collections, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "scratch"))
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
import test_quick_items as Q
from world_items_probe import wrappers
from item_msg_probe import inv
RUN_ALONE = True
# mutate.py: SV_SKIP 8 = the load leaves the world items out (saves.rs sv_place_living, c47menu_sv_skip) -> red at
# "world items as at the save"; 128 = not 47's items (checkpoint.rs ck_items) -> red at "inventory as saved"
MUTATE = [("const", "SV_SKIP", 8), ("const", "SV_SKIP", 128)]
SV_SKIP = 0
ASI = tc.ASI
lvl = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "C1_2"
shutil.rmtree(ts.SAVES, ignore_errors=True)
g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
call = lambda name, *a: g.plugin_call(ASI, name, a)
def world():
    return collections.Counter(m for o, holder, m, pname, *_ in wrappers(g) if pname not in ("ROOT", "") and m)
def bodies(names):
    import numpy as _np, struct as _s
    raw = _np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    objs = [int(x) for x in raw[(raw != 0) & (raw != 0xffffffff)]]
    out = {}
    for nm, t in tc.chars(g).items():
        if nm in names:
            try:
                grp = g.p.u32(t + 0x44)
                kids = []
                for o in objs:
                    try:
                        if g.p.u32(o + 0x44) == grp:
                            kids.append((g.p.cstr(g.p.u32(o + 0x34), 20), hex(g.p.u32(o + 0x3c)), tuple(round(v) for v in _s.unpack("<3f", g.p.read(o + 8, 12)))))
                    except OSError: pass
                out[nm] = dict(dead=bool(g.p.read(t + 0x76e, 1)[0]), pos=tuple(round(v) for v in g.char_pos(t)), grpflags=hex(g.p.u32(grp + 0x3c)), skel=hex(g.p.u32(t + 0x1f6)), kids=kids)
            except Exception as e: out[nm] = str(e)
    return out
hands = []
try:
    al.to_level(g, al.ROW[lvl], True); call("c47menu_sv_set_difficulty", 0)
    for i in range(6):
        if not (call("c47menu_sv_state") >> 1) & 1: break
        g.briefing_power(); tc.run(g, 5.0)
    tc.run(g, 2.0)
    if lvl == "C1_2": tc.wait_limo(g)                  # C1_2's limo window: F5 is refused until the passengers left the car
    for it in ([] if "--nogive" in sys.argv else ("SubUzi", "SubUzi", "GunDeserteagle", "SubHKMP5")):
        try: tc.give(g, it); tc.run(g, 0.3)
        except Exception as e: print("give", it, e)
    tc.run(g, 2.0)
    inv0 = sorted(m for _, m in inv(g)); print("inventory after giveall:", inv0)
    cs = tc.chars(g); hp = np.array(g.hero_pos())
    near = sorted((nm for nm in cs if nm != "Hero"), key=lambda nm: np.linalg.norm(np.array(g.char_pos(cs[nm])) - hp))[:2]
    for nm in near: al.kill(g, cs[nm])
    tc.run(g, 6.0)
    w0 = world(); b0 = bodies(near)
    print("killed", near); [print("   body", k, v) for k, v in b0.items()]
    g.shot(os.path.join(TOOLS, "test-results", "giveall_before.png")); print("world before the save:", dict(w0))
    g.press("f5"); tc.run(g, 1.5)
    import glob
    print("after F5: saves %s, state %#x, msg %#x, err %d" % (glob.glob(os.path.join(ts.SAVES, "**", "*.sav"), recursive=True), call("c47menu_sv_state"), call("c47menu_sv_msg"), call("c47menu_sv_err")))
    g.hold("back", 2.0); tc.run(g, 0.5)
    print("before F9 state %#x" % call("c47menu_sv_state"))
    for _ in range(3):
        if (call("c47menu_sv_state") >> 1) & 1: g.press("esc"); tc.run(g, 2.0)
    print("before F9 (after esc) state %#x" % call("c47menu_sv_state"))
    if SV_SKIP: call("c47menu_sv_skip", SV_SKIP)
    loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
    g.take_log(); g.press("f9"); tc.run(g, 1.0)
    print("after F9: state %#x, msg %#x, err %d, rs %#x" % (call("c47menu_sv_state"), call("c47menu_sv_msg"), call("c47menu_sv_err"), call("c47menu_rs")))
    loaded = al.wait_load(g, call, loads0, lvl, True, [0]); print("load done:", loaded)
    for k in range(90):                      # the restarted level shows its briefing laptop and has no 47 yet: Esc powers it (al.wait_load can return before it is up);
        g._hero = 0                          # then the intro runs without 47's object for a while
        try: g.hero(); break
        except RuntimeError:
            if k % 10 == 9:
                buf = g.remote.alloc(bytes(1024)); nb = call("c47menu_shown_buttons", buf, 1024)
                print("   waiting for 47: rs %#x, buttons %s %s" % (call("c47menu_rs"), nb, g.p.read(buf, 1024).split(bytes([0]))[0].decode("latin-1")[:200]))
            if k % 6 == 5: g.press("esc")
            tc.run(g, 1.0)
    for i in range(10):
        tc.run(g, 1.0); g._hero = 0
        hands.append(Q.in_hand(g, g.hero())); print("  +%d s: in hand %s, world Uzi %d" % (i + 1, hands[-1], world().get("Uzi", 0)))
    w1 = world(); b1 = bodies(near)
    print("world after the load:", dict(w1)); print("diff:", {k: (w0.get(k, 0), w1.get(k, 0)) for k in set(w0) | set(w1) if w0.get(k, 0) != w1.get(k, 0)})
    [print("   body after", k, v) for k, v in b1.items()]
    g.shot(os.path.join(TOOLS, "test-results", "giveall_after.png"))
    print("inventory after the load:", sorted(m for _, m in inv(g)))
    inv1 = sorted(m for _, m in inv(g))
    checks = {"load done": loaded, "inventory as saved": inv1 == inv0, "world items as at the save": w1 == w0, "no drop attempts (hand empty for 10 s)": all(h in (None, "-", "", 0) for h in hands),
              "bodies dead again": all(isinstance(b1.get(n), dict) and b1[n]["dead"] for n in near),
              "bodies where they were": all(isinstance(b1.get(n), dict) and isinstance(b0.get(n), dict) and np.linalg.norm(np.array(b1[n]["pos"]) - np.array(b0[n]["pos"])) < 150 for n in near)}
    for k, v in checks.items(): print("%-32s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
finally:
    g.close()
    shutil.rmtree(ts.SAVES, ignore_errors=True)        # the quicksave in the shared test install's C47Saves (was left behind)
