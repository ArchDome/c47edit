"""Automated headless test (owner playtest 016, C1_4: "after a load several Uzis were in 47's inventory although only one was picked up,
then 47 dropped them all"): C1_4, real route, Easy, god. Many guards killed (their weapons fall), 47 picks up ONE Uzi from the floor,
F5, F9. After the load: 47's inventory is as saved (one Uzi), the world items are as at the save, nothing in his hand for 10 s.
`--n N`: guards killed (default 8). RUN_ALONE."""
import struct, os, sys, collections, shutil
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
ASI = tc.ASI
MUTATE = [("feature_off", "saves")]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)
lvl = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "C1_4"
shutil.rmtree(ts.SAVES, ignore_errors=True)
g = headless.Game(None, cmds=["god 1", "invisible 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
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
hands = []; maxinv = 0
try:
    al.to_level(g, al.ROW[lvl], True); call("c47menu_sv_set_difficulty", 0)
    tc.keep_alive(g)        # a living 47 topped up 20x a second (the ship re-run: killed between top-ups)
    for i in range(6):
        if not (call("c47menu_sv_state") >> 1) & 1: break
        g.briefing_power(); tc.run(g, 5.0)
    tc.run(g, 2.0)
    if lvl == "C1_2": tc.wait_limo(g)                  # C1_2's limo window: F5 is refused until the passengers left the car
    for it in []:
        try: tc.give(g, it); tc.run(g, 0.3)
        except Exception as e: print("give", it, e)
    tc.run(g, 2.0)
    inv0 = sorted(m for _, m in inv(g)); print("inventory after giveall:", inv0)
    cs = tc.chars(g); hp = np.array(g.hero_pos())
    NK = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 8
    cand = [nm for nm in cs if nm != "Hero" and "Member" in nm]
    near = sorted(cand, key=lambda nm: np.linalg.norm(np.array(g.char_pos(cs[nm])) - hp))[:NK]
    for nm in near: al.kill(g, cs[nm])
    tc.run(g, 6.0)
    from item_msg_probe import send
    allu = [w for w in wrappers(g) if w[2] == "Uzi"]
    print("Uzi parents:", sorted((w[3], w[3] in cs, w[3] in near) for w in allu))
    uz = [w for w in allu if w[3] in near or w[3] not in cs and w[3] not in ("ROOT", "Hero", "")]
    print("Uzis of the killed guards:", len(uz), [w[3] for w in uz])
    ZERO = "--zero" in sys.argv            # save with NO Uzi in 47's inventory (the pick-up is skipped): a load must leave 0 (saves.rs witems_restore steps 2/3)
    if uz and not ZERO:
        up = np.array(uz[0][4], float) + np.array(uz[0][5], float); print("picking up the Uzi at", up.round()); tc.move(g, g.hero(), up + np.array([0.0, 0.0, 100.0])); tc.run(g, 1.0)
        send(g, "MSG_PICKUPITEM", uz[0][8]); tc.run(g, 3.0)
    inv0 = sorted(m for _, m in inv(g)); print("inventory after the pick-up:", inv0)
    def uzip(): return collections.Counter(w[3] for w in wrappers(g) if w[2] == "Uzi")
    up0 = uzip(); hand0 = Q.in_hand(g, g.hero()); print("in hand at the save:", hand0)
    w0 = world(); b0 = bodies(near)
    print("killed", near); [print("   body", k, v) for k, v in b0.items()]
    g.shot(os.path.join(TOOLS, "test-results", "uzis_before.png")); print("world before the save:", dict(w0))
    g.press("f5"); tc.run(g, 1.5)
    import glob
    print("after F5: saves %s, state %#x, msg %#x, err %d" % (glob.glob(os.path.join(ts.SAVES, "**", "*.sav"), recursive=True), call("c47menu_sv_state"), call("c47menu_sv_msg"), call("c47menu_sv_err")))
    if ZERO and uz:                           # --zero: the save has no Uzi in 47's inventory; he picks one up AFTER it, then loads: the load must take it out again
        up = np.array(uz[0][4], float) + np.array(uz[0][5], float); tc.move(g, g.hero(), up + np.array([0.0, 0.0, 100.0])); tc.run(g, 1.0)
        send(g, "MSG_PICKUPITEM", uz[0][8]); tc.run(g, 3.0)
        print("inventory before the load (Uzi picked up after the save):", sorted(m for _, m in inv(g)))
    def heal():        # "god 1" does not stop guards in C1_4 (health 90..114 of 150 seen; dead = F5 / F9 refused, f5 code 24): keep 47 up so the test judges the load, not his death
        try:
            h_ = g.hero()
            if 0 < g.p.u32(h_ + 0x3024) < 150: g.p.write(h_ + 0x3024, struct.pack("<I", 150))
        except Exception: pass
    for _ in range(10): heal(); tc.run(g, 0.25)   # (healed in short steps: the playtest 020 ship saw 47 killed inside one 2.5 s wait)
    heal()   # no walk (walking back 2 s / a teleport killed 47 here: dead = F9 refused, f5 code 24); the load moves him anyway
    print("before F9 state %#x" % call("c47menu_sv_state"))
    for _ in range(3):
        if (call("c47menu_sv_state") >> 1) & 1:
            g.press("esc")
            for _ in range(8): heal(); tc.run(g, 0.25)
    print("before F9 (after esc) state %#x, 47 health %d" % (call("c47menu_sv_state"), g.p.u32(g.hero() + 0x3024)))
    loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
    if "--lay" in sys.argv: call("c47menu_ck_lay_ragdoll", int(sys.argv[sys.argv.index("--lay") + 1]))   # 0 = the loaded bodies keep the Die pose (no ragdoll)
    g.take_log()
    for _try in range(4):                  # an F9 while 47 draws the picked-up weapon can be ignored (run 4)
        heal(); g.press("f9"); tc.run(g, 1.5)
        if call("c47menu_sv_msg") == 5 or (call("c47menu_sv_state") >> 29): break
        print("   F9 ignored (state %#x, msg %#x, f5 code %d, health %d), again" % (call("c47menu_sv_state"), call("c47menu_sv_msg"), call("c47menu_sv_f5"), g.p.u32(g.hero() + 0x3024))); tc.run(g, 2.0)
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
    ninv = 0
    for i in range(25):
        tc.run(g, 1.0); g._hero = 0; heal()      # the restarted level has no "god": the guards near the saved spot kill 47 within ~30 s
        if i in (0, 1, 3, 6, 10, 15, 24): ninv = sum(1 for _, m in inv(g) if m == "Uzi")      # the remote-thread inventory call only at a few moments (many of them crashed the game: c000001d, renderopengl)
        hands.append(Q.in_hand(g, g.hero())); maxinv = max(maxinv, ninv); d = call("c47menu_sv_items"); print("  +%d s: in hand %s, world Uzi %d, inventory Uzi %d, items kept %d moved %d made %d taken %d, ck_laid %#x, ck_held %d, Q16 %s" % (i + 1, hands[-1], world().get("Uzi", 0), ninv, d & 255, (d >> 8) & 255, (d >> 16) & 255, d >> 24, call("c47menu_ck_laid"), call("c47menu_ck_held"), (bodies(["RedDragonMemberGuardQ16"]).get("RedDragonMemberGuardQ16") or {}).get("pos")))
    w1 = world(); b1 = bodies(near)
    print("world after the load:", dict(w1)); print("diff:", {k: (w0.get(k, 0), w1.get(k, 0)) for k in set(w0) | set(w1) if w0.get(k, 0) != w1.get(k, 0)})
    [print("   body after", k, v) for k, v in b1.items()]
    g.shot(os.path.join(TOOLS, "test-results", "uzis_after.png"))
    print("inventory after the load:", sorted(m for _, m in inv(g)))
    inv1 = sorted(m for _, m in inv(g))
    # --cycles N (default 1): save, load, save, load ... (the owner's save grew to 5 Uzis over several loads): the inventory Uzi count
    # and the world Uzi count must stay as after the first load
    cyc = []
    for c in range(2, (int(sys.argv[sys.argv.index("--cycles") + 1]) if "--cycles" in sys.argv else 1) + 1):
        g._hero = 0; print("cycle %d: before F5: 47 health %d, hero pos %s" % (c, g.p.u32(g.hero() + 0x3024), np.round(g.hero_pos())))
        heal(); g.press("f5"); tc.run(g, 1.5); heal(); tc.move(g, g.hero(), hp); tc.run(g, 1.5); heal(); tc.run(g, 0.5)
        for _ in range(3):
            if (call("c47menu_sv_state") >> 1) & 1:
                g.press("esc")
                for _ in range(8): heal(); tc.run(g, 0.25)
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; g.take_log()
        for _try in range(4):
            heal(); g.press("f9"); tc.run(g, 1.5)
            if call("c47menu_sv_msg") == 5 or (call("c47menu_sv_state") >> 29): break
            print("   cycle %d: F9 ignored (state %#x, f5 code %d)" % (c, call("c47menu_sv_state"), call("c47menu_sv_f5"))); tc.run(g, 2.0)
        ld = al.wait_load(g, call, loads0, lvl, True, [0])
        for k in range(90):
            g._hero = 0
            try: g.hero(); break
            except RuntimeError:
                if k % 6 == 5: g.press("esc")
                tc.run(g, 1.0)
        for _ in range(8): tc.run(g, 1.0); g._hero = 0; heal()
        ni = sum(1 for _, m in inv(g) if m == "Uzi"); wu = world().get("Uzi", 0)
        print("cycle %d: load done %s, inventory Uzi %d, world Uzi %d" % (c, ld, ni, wu)); cyc.append((c, ld, ni, wu))
    up1 = uzip(); print("Uzi parents changed:", {k: (up0.get(k, 0), up1.get(k, 0)) for k in set(up0) | set(up1) if up0.get(k, 0) != up1.get(k, 0)})
    lazy = (set(cs) - set(near) - {"Hero"}) | {"ROOT"}      # a living guard draws a gun the engine makes on the draw (PullWeapon): not a floor / inventory duplicate
    checks = {**{"cycle %d: loaded, Uzis in inventory as saved (%d), world Uzis not growing" % (c, inv0.count("Uzi")): ld and ni == inv0.count("Uzi") and wu <= w0.get("Uzi", 0) + 3 for c, ld, ni, wu in cyc}, "load done": loaded, "inventory as saved": inv1 == inv0, "Uzis of the killed guards as at the save (living guards' lazily made / dropped guns aside)": {k: v for k, v in up1.items() if k in near} == {k: v for k, v in up0.items() if k in near}, "hand as at the save (no drop attempts)": all(h == hand0 for h in hands[2:]), "never more than one Uzi over the saved count (a pick-up lands, the trim takes it out again; the end state is checked above)": maxinv <= inv0.count("Uzi") + 1,
              "bodies dead again": all(isinstance(b1.get(n), dict) and b1[n]["dead"] for n in near),
              "bodies where they were": all(isinstance(b1.get(n), dict) and isinstance(b0.get(n), dict) and np.linalg.norm(np.array(b1[n]["pos"]) - np.array(b0[n]["pos"])) < 150 for n in near)}
    for k, v in checks.items(): print("%-32s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
finally:
    g.close()
    shutil.rmtree(ts.SAVES, ignore_errors=True)         # the shared test install's C47Saves (batch 11: was left full)
