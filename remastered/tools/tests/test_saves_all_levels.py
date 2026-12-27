"""Automated headless test: save / load in every mission (playtest 008 follow-up: "a load must roll everything back",
in every level, not only C1_2 and C1_4).

For each of the 13 missions (C5_1 only when named: greyed out in the test profile) (level list rows 0..12 in the game's order: C0_1, C1_1..C1_4, C4_1..C4_3, C3_1, C2_1, C2_2, C5_1, C5_2), one
fresh game each, real route (menu -> level list -> the row -> laptop -> power), Easy:
  1. 10 s in, the two characters nearest 47 are killed (Die native on the game thread, as the plugin's replay does).
  2. F5 (quick save). The state is recorded: who is alive / dead, every character's script state and spot, 47's spot.
  3. 47 is moved 6 m and a third character is killed (both must be undone by the load).
  4. F9 through the restart (the plugin powers the fresh briefing laptop itself; the test presses only when it is
     still up after 25 s - that counts as a failure of the load).
  Checks per level: the game lives, the load finished, 47 within 1 m of the save, the two dead again, the third alive,
  >= 60 % of the living within 5 m of their saved spot, nobody left in a dialog / cut sequence state 8 s after the
  load that was not in one at the save ("no stuck dialog"). States that differ from the save are printed (the
  "following" scripts: C2_1 Ivan, C3_1 Frantz / the dentist, C4_2 Jaguar, C5 clones).
Options: --levels C2_1,C3_1 (default: all but C5_1); --row LEVEL=N; --shots (a screenshot every 10 s of the load); --keep-going is the default (one level's failure doesn't stop the rest).
Run with C47_CRASHLOG=1 (run_all does). About 3-4 min per level.
"""
import glob, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_alert as ta

RUN_ALONE = True
# mutate.py: saves off -> F5 / F9 take checkpoint.rs's old route (no *_99.sav, no saves.rs load counted) -> red at
# "saved" / "load done" in every level (slow: each level waits out its F5 retries and wait_load's 240 s)
MUTATE = [("feature_off", "saves")]
# run_all: one job (and row, and 900 s timeout) per level - all 12 take ~20-45 min and only ever hit the timeout as one job
RUN_ALL_SPLIT = [["--levels", "C0_1"], ["--levels", "C1_1"], ["--levels", "C1_2"], ["--levels", "C1_3"], ["--levels", "C1_4"], ["--levels", "C4_1"], ["--levels", "C4_2"], ["--levels", "C4_3"], ["--levels", "C3_1"], ["--levels", "C2_1"], ["--levels", "C2_2"], ["--levels", "C5_2"]]
ASI = tc.ASI
# the level list is in the game's mission order: Hong Kong, Colombia, Budapest, Rotterdam, the sanitarium
LEVELS = ["C0_1", "C1_1", "C1_2", "C1_3", "C1_4", "C4_1", "C4_2", "C4_3", "C3_1", "C2_1", "C2_2", "C5_1", "C5_2"]
# the test profile has C5_1 ("The Setup") greyed out: the keyboard skips it, so C5_2 is the 12th row; C5_1 runs only
# when named (--levels C5_1) with a profile that has it unlocked (--row C5_1=11)
ROW = {lv: i for i, lv in enumerate(LEVELS)}; ROW["C5_2"] = 11
DEFAULT = [lv for lv in LEVELS if lv != "C5_1"]
# inside a ship (C47_SHIP_RUN) only four levels run: all 12 take ~45 min and hit the 900 s test timeout twice on 2026-12-03;
# the full matrix runs on demand (python tests/test_saves_all_levels.py) and from account 2 / the saves session
if os.environ.get("C47_SHIP_RUN"): DEFAULT = ["C1_2", "C1_4", "C4_1", "C5_2"]
STUCK = ("dialog", "cutseq", "conversation", "talk")

def has_laptop(level):
    d = [x for x in os.listdir(headless.GAME) if x.startswith(level.split("_")[0] + "_")]
    return any(f.lower() == (level + "_laptop.zip").lower() for x in d for f in os.listdir(os.path.join(headless.GAME, x)))

def to_level(g, row, laptop):
    g.capture_log()
    for s in g.MENU_TO_LEVEL_LIST.split(","):
        if s.startswith("w"): g.advance(float(s[1:]))
        else: g.press(s); g.advance(0.4)
    for k in ["arrowdown"] * (row + 1) + ["enter", "enter"]: g.press(k); g.advance(0.6)
    g.advance(4)
    if laptop: g.briefing_power()
    g.advance(10)

def kill(g, t):
    die = g.p.modules()["hitmandlc.dlc"] + (tc.DIE - 0x0fcc0000)
    code = bytes([0xb9]) + struct.pack("<I", t) + bytes([0xb8]) + struct.pack("<I", die) + bytes([0xff, 0xd0, 0xc2, 0x04, 0x00])
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)

def wpos(g, t):
    """A character's world position the way the plugin saves it (TLO vfunc 0x190(&matrix, &pos), game thread)."""
    buf = g.remote.alloc(bytes(52 + 16)); P = lambda v: struct.pack("<I", v)
    code = b"\x60\x68" + P(buf + 52) + b"\x68" + P(buf) + b"\xb9" + P(t) + b"\x8b\x01\xff\x90" + P(0x190) + b"\x61\xc2\x04\x00"
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)
    return np.array(struct.unpack("<3f", g.p.read(buf + 52, 12))).round().tolist()

def named(g, name):
    """Every character (not 47) whose group name is `name`; tc.chars keeps only one per name, and a level may share
    one name between many (C4_1: 23 "ColumbianSoldier_01", the vehicle crew)."""
    out = []
    for t in g.characters():
        try:
            if t != g.hero() and g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60) == name: out.append(t)
        except OSError: pass
    return out

def shared_names(g):
    """{group name: count} for the names more than one character of the level carries."""
    c = {}
    for t in g.characters():
        try:
            if t == g.hero(): continue
            nm = g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60); c[nm] = c.get(nm, 0) + 1
        except OSError: pass
    return {nm: k for nm, k in sorted(c.items()) if k > 1}

def dead(g, t):
    try: return bool(g.p.read(t + 0x76e, 1)[0])
    except OSError: return None

def pos(g, t):
    try:
        p = np.array(g.char_pos(t), dtype=float)
        return p if np.all(np.isfinite(p)) else None
    except Exception: return None

def skeleton(g, t):
    try: return g.p.u32(t + 0x1f6) != 0
    except OSError: return False

def wait_load(g, call, loads0, level, laptop, manual):
    """F9 was pressed: through the restart until the plugin reports the load done. No plugin calls before the fresh
    level's briefing is gone (a remote call needs the loader lock the level load holds)."""
    shots = set(); seen = []; t0 = time.time(); powered = 0; brief_at = 0; last_esc = 0; lv = level.lower()
    while time.time() - t0 < 240:
        tc.run(g, 0.25)
        if not g.alive(): return False
        new = g.take_log()
        if "--shots" in sys.argv and int(time.time() - t0) % 10 == 0 and int(time.time() - t0) not in shots:
            shots.add(int(time.time() - t0)); g.shot(os.path.join(TOOLS, "test-results", "saves_all_%s_load_%03d.png" % (level, int(time.time() - t0))))
        if "--trace" in sys.argv: [print("   log %5.1f %s" % (time.time() - t0, l.rstrip()[-100:])) for l in new]
        seen += [l.rstrip().lower() for l in new if "cene" in l]
        if "--track47" in sys.argv and powered:
            try: g._hero = 0; print("   +%5.1f s after the briefing: 47 at %s" % (time.time() - powered, np.array(g.hero_pos()).round()))
            except Exception as e: print("   47: %s" % e)
        if powered and time.time() - powered > 3:
            try:
                if ((call("c47menu_sv_dbg") >> 8) & 0xff) > loads0 and (call("c47menu_sv_state") >> 28) == 0: return True
            except TimeoutError: pass
        if laptop:
            brief = len(seen) >= 2 and seen[-1].endswith(lv + "_laptop") and any(l.endswith("\\" + lv) for l in seen[-3:-1])
            if brief and not brief_at: brief_at = time.time()
            if not brief and brief_at and not powered: powered = time.time()
            if brief and brief_at and time.time() - brief_at > 25 and time.time() - last_esc > 4:
                g.press("esc"); g.advance(1); last_esc = time.time(); powered = powered or time.time(); manual[0] += 1
        elif not powered and len(seen) >= 2 and seen[-1].endswith("\\" + lv) and time.time() - t0 > 10:
            powered = time.time()
        if not powered and time.time() - t0 > 70: powered = time.time()          # C1_1: an intro cutscene follows the laptop, the scene lines never look like a briefing
    print("  no load done in 240 s; last scene lines:", seen[-6:])
    return False

def one(level, row):
    print("== %s (row %d)" % (level, row)); sys.stdout.flush()
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    laptop = has_laptop(level)
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])   # god: the guards the bodies alert must not end 47 before F9
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    checks = {}; manual = [0]
    try:
        to_level(g, row, laptop)
        call("c47menu_sv_set_difficulty", 0)
        sc = [l.rstrip().lower() for l in g.take_log() if "push scene" in l.lower()]
        checks["the right level"] = any(l.endswith("\\" + level.lower()) for l in sc)
        if not checks["the right level"]: raise RuntimeError("not %s; scenes pushed: %s" % (level, [l[-30:] for l in sc[-3:]]))
        for i in range(6):                                # the briefing laptop still up (a menu pointer): power it
            if not (call("c47menu_sv_state") >> 1) & 1: break
            print("  a menu is still up %d s in: Esc" % (i * 5)); g.briefing_power(); tc.run(g, 5.0)
        checks["in the mission (no menu up)"] = not (call("c47menu_sv_state") >> 1) & 1
        tc.run(g, 10.0)
        sh = shared_names(g)
        print("  shared group names: %s" % (sh or "none"))
        if "--names" in sys.argv: return None
        for i in range(60 if level == "C4_3" else 0):        # (only C4_3: an extra early save shifted C4_1's timeline and moved its bodies / walkers 2026-12-05) a level that opens with a long cut sequence / dialog refuses saves for a minute (C4_3): kill nobody before F5 works
            g.press("f5"); tc.run(g, 1.5)
            if ts.quick_saves(): break
            if i % 5 == 0: print("  F5 refused %d s in (message %d)" % (10 + i * 2, call("c47menu_sv_msg") & 0xff))
            tc.run(g, 0.5)
        if level == "C4_3" and not ts.quick_saves():
            # known since 2026-12-04 (tasks/notes/saves-handoff.md "C4_3 explained"): the opening refuses saves as busy
            # (cut sequence / dialog, the owner's rule) for 2+ minutes and 47, standing still, is shot dead meanwhile
            # (keeping his health up does not help: still "Cannot save now" at 140 s) - nothing to load in a headless run
            print("  C4_3: SKIP - no save possible in the opening (message %d); known headless limit" % (call("c47menu_sv_msg") & 0xff))
            return None
        cs = {nm: t for nm, t in tc.chars(g).items() if skeleton(g, t) and dead(g, t) is False}
        print("  %d living characters" % len(cs))
        hp = np.array(g.hero_pos())
        near = sorted((nm for nm in cs if pos(g, cs[nm]) is not None and "Heli" not in nm), key=lambda nm: np.linalg.norm(pos(g, cs[nm]) - hp))
        # not a character riding something (his group's spot is not his world spot): C4_1's ColumbianSoldier_01 rides a
        # moving vehicle at the start - his body went 62 m in the 4 s before the save and lay ~17 m off after the load
        # (2026-12-11, coordinator's alone run: a late Esc made him one of the two nearest)
        riding = [nm for nm in near[:8] if np.linalg.norm(np.array(wpos(g, cs[nm])) - pos(g, cs[nm])) > 100]
        if riding: print("  riding something, not picked: %s" % riding)
        near = [nm for nm in near if nm not in riding]
        # the training has one character: then nobody is killed before the save and he is the one killed after it
        before = near[:2] if len(near) >= 3 else []
        if os.environ.get("SAVES_KILL"):                  # repeat a run's victims: SAVES_KILL=name1,name2 (they must be alive)
            before = [nm for nm in os.environ["SAVES_KILL"].split(",") if nm in cs]; near = before + [nm for nm in near if nm not in before]
        k3 = near[len(before)] if len(near) > len(before) else None
        if os.environ.get("SAVES_KILL"): print("  victims before the kill (parent, parent-local, world): %s" % {nm: (hex(g.p.u32(cs[nm] + 0x44)), np.array(g.char_pos(cs[nm])).round().tolist(), wpos(g, cs[nm])) for nm in before})
        ride_v = {nm: np.linalg.norm(np.array(wpos(g, cs[nm])) - pos(g, cs[nm])) > 100 for nm in before}
        dead0 = {nm: sum(1 for t in named(g, nm) if dead(g, t)) for nm in before}
        for nm in before: kill(g, cs[nm])
        tc.run(g, 4.0)
        checks["killed before the save"] = all(dead(g, cs[nm]) for nm in before)
        print("  killed %s; after the save: %s" % (before, k3))
        # the save
        if "--shots" in sys.argv: g.shot(os.path.join(TOOLS, "test-results", "saves_all_%s_at_save.png" % level))
        sv_files = lambda: ts.quick_saves()
        sv_mt0 = max([os.path.getmtime(p) for p in sv_files()] or [0])   # the F5 before the kills already wrote _99.sav: wait for a NEWER file (this one holds the kills)
        for i in range(45):                               # a cut sequence / dialog refuses a save by design (C4_3 starts with one): retry
            g.press("f5"); tc.run(g, 1.5)
            if max([os.path.getmtime(p) for p in sv_files()] or [0]) > sv_mt0: break
            if i % 5 == 0: print("  F5 refused %d s in (message %d): trying again" % (i * 2, call("c47menu_sv_msg") & 0xff))
            tc.run(g, 0.5)
        checks["saved"] = len(ts.quick_saves()) >= 1
        save_pos = np.array(g.hero_pos())
        cs = tc.chars(g)
        at = {nm: (dead(g, t), ta.state(g, t), pos(g, t)) for nm, t in cs.items() if skeleton(g, t)}
        bodyinfo = lambda t: (hex(g.p.u32(t + 0x44)), np.array(g.char_pos(t)).round().tolist(), wpos(g, t))
        b_at = {nm: bodyinfo(cs[nm]) for nm in before if nm in cs}
        w_at = {nm: np.array(wpos(g, cs[nm])) for nm in before if nm in cs}
        dead_at = {nm: sum(1 for t in named(g, nm) if dead(g, t)) for nm in before}
        # undo-able changes
        hp_ = lambda: struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
        print("  47's health at the save %d" % hp_())
        if k3: kill(g, cs[k3])
        tc.run(g, 2.0)
        # 47 walks off (a teleport put him off a ledge in C4_2 and the fall ended him before the load)
        # short steps (2026-12-20: C2_2's start is a quay edge - one 2.5 s walk took 47 22 m off into the sea, dead,
        # and the F9 that followed waited 240 s for a load that never came; in the 12-level run that hit the 900 s timeout)
        moved = lambda: np.linalg.norm(np.array(g.hero_pos()) - save_pos)
        for k in ("forward", "back", "left", "right"):          # (a wall in front: another way)
            for _ in range(4):
                p0 = np.array(g.hero_pos()); g.hold(k, 0.6); tc.run(g, 0.3)
                if moved() > 100 or np.linalg.norm(np.array(g.hero_pos()) - p0) < 20: break
            if moved() > 100: break
        print("  47's health after the move %d, %.0f cm from the save" % (hp_(), moved()))
        if hp_() <= 0: raise RuntimeError("47 died before the F9 (nothing to load into): fail now, not after 240 s")
        if "--shots" in sys.argv: call("c47menu_ck_no_curtain", 1)          # see the restart route
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        hr = g.hero()
        print("  before F9: 47's health %d, checkpoint %#x, saves state %#x, restart %#x, message %#x" % (
            struct.unpack("<i", g.p.read(hr + 0x3024, 4))[0], call("c47menu_checkpoint"), call("c47menu_sv_state"), call("c47menu_rs"), call("c47menu_sv_msg")))
        g.take_log(); g.press("f9"); tc.run(g, 0.3)
        print("  after F9: saves state %#x, message %#x, load error %d" % (call("c47menu_sv_state"), call("c47menu_sv_msg"), call("c47menu_sv_err")))
        checks["load done"] = wait_load(g, call, loads0, level, laptop, manual)
        checks["game alive"] = g.alive()
        if not checks["game alive"]: raise RuntimeError("the game died during the load")
        checks["the load powered the briefing"] = manual[0] == 0
        tc.run(g, 1.0); g._hero = 0
        cs2 = tc.chars(g)                            # the characters are read 1 s after the load: waiting for 47 below (C4_1: ~30 s) lets patrols walk off and bodies settle, which says nothing about the load
        now = {nm: (dead(g, t), ta.state(g, t), pos(g, t)) for nm, t in cs2.items() if skeleton(g, t)}
        for _ in range(120):                         # 47's new object reads (0, 0, 0) until the level's intro is over (C4_1: ~30 s)
            if np.linalg.norm(np.array(g.hero_pos())) > 1: break
            tc.run(g, 0.5); g._hero = 0
        if "--track47" in sys.argv:
            print("   saved at %s" % save_pos.round())
            for i in range(10): tc.run(g, 1.0); g._hero = 0; print("   +%d s after the load: 47 at %s" % (i + 1, np.array(g.hero_pos()).round()))
        d47 = float(np.linalg.norm(np.array(g.hero_pos()) - save_pos))
        print("  47 %.0f cm from his saved spot" % d47)
        checks["47 where he was"] = d47 < 100
        checks["killed before the save: dead again"] = all(now.get(nm, (0,))[0] or any(dead(g, t) for t in named(g, nm)) for nm in before)
        # owner, playtest 009: "bodies the player killed are GONE after a load" - the alive flag alone is not enough:
        # each body must still be there, within 1 m of where it lay at the save
        bd = {nm: (float(np.linalg.norm(now[nm][2] - at[nm][2])) if nm in now and now[nm][2] is not None and at.get(nm, (0, 0, None))[2] is not None else None) for nm in before}
        if "--shots" in sys.argv: g.shot(os.path.join(TOOLS, "test-results", "saves_all_%s_after_load.png" % level))
        print("  bodies after the load: %s" % {nm: (None if d is None else round(d)) for nm, d in bd.items()})
        for nm, d in bd.items():
            if (d is None or d >= 100) and nm in cs2: print("    %s: parent, parent-local, world at the save %s; after the load %s" % (nm, b_at.get(nm), bodyinfo(cs2[nm])))
        # a shared name: tc.chars' one character of it is any of them - judge the dead one nearest the saved spot (world)
        for nm in before:
            if len(named(g, nm)) > 1 and nm in w_at:
                ds = [float(np.linalg.norm(np.array(wpos(g, t)) - w_at[nm])) for t in named(g, nm) if dead(g, t)]
                bd[nm] = min(ds) if ds else None
                print("    %s (name shared by %d): nearest dead of the name %s cm from the saved spot" % (nm, len(named(g, nm)), None if bd[nm] is None else round(bd[nm])))
        # a body in a moving vehicle (C4_1's crew) is saved where the vehicle carried it: not judged here (known)
        checks["bodies there, within 1 m of the save"] = all(ride_v.get(nm) or (d is not None and d < 100) for nm, d in bd.items())
        # 2026-12-11: a load killed EVERY character of a body's name (C4_1: one crewman shot -> 23 dead, stacked)
        dead_now = {nm: sum(1 for t in named(g, nm) if dead(g, t)) for nm in before}
        print("  dead of each victim's name: before the kill %s, at the save %s, after the load %s; plugin ck_shared %#x" % (dead0, dead_at, dead_now, call("c47menu_ck_shared")))
        checks["no extra dead of a shared name"] = all(dead_now[nm] == dead_at[nm] for nm in before)
        soft = level == "C0_1"      # C0_1 loads SOFT (no restart): characters killed after the save stay dead
        checks["killed after the save: alive again"] = soft or not k3 or now.get(k3, (True,))[0] is False
        alive_dead = [nm for nm in at if nm in now and at[nm][0] != now[nm][0]]
        checks["alive / dead as saved"] = soft or not alive_dead
        if alive_dead: print("  alive / dead differs:", alive_dead)
        living = [nm for nm in at if at[nm][0] is False and nm in now and at[nm][2] is not None and now[nm][2] is not None]
        near_n = sum(np.linalg.norm(now[nm][2] - at[nm][2]) < 500 for nm in living)
        print("  living within 5 m of their saved spot: %d of %d" % (near_n, len(living)))
        checks["the living near their saved spot"] = not living or near_n >= 0.6 * len(living)
        diff = {nm: (at[nm][1], now[nm][1]) for nm in at if nm in now and at[nm][1] != now[nm][1] and at[nm][0] is False}
        print("  states that differ from the save right after the load (%d of %d):" % (len(diff), len(at)))
        for nm, (a, b) in sorted(diff.items()): print("    %-40s %s -> %s" % (nm, a, b))
        tc.run(g, 8.0)
        cs3 = tc.chars(g)
        stuck = []
        for nm, t in cs3.items():
            s = (ta.state(g, t) or "").lower(); s0 = (at.get(nm, (0, "", 0))[1] or "").lower()
            if any(w in s for w in STUCK) and not s.endswith("dialogend") and not any(w in s0 for w in STUCK):
                stuck.append((nm, ta.state(g, t)))
        if stuck:                                          # a paired guard waits for his partner: stuck only if still there 20 s later
            print("  in a dialog / cut sequence 8 s after the load:", stuck)
            tc.run(g, 20.0); cs4 = tc.chars(g)
            stuck = [(nm, s) for nm, s in stuck if nm in cs4 and ta.state(g, cs4[nm]) == s]
            print("  still there 20 s later:", stuck)
        checks["no stuck dialog"] = not stuck
        checks["game alive at the end"] = g.alive()
        mr = call("c47menu_ck_menu_route")
        if mr & 0xff: print("  the load went back in through the menus: %d clicks (row %d)" % ((mr >> 8) & 0xff, (mr >> 16) - 1))
        print("  load error %d, members not restored %d, states restored %d, by name only %d, no skeleton %d, scene refs %d"
              % (call("c47menu_sv_err"), call("c47menu_sv_mem_fail"), call("c47menu_sv_states"), call("c47menu_sv_state_suffix"),
                 call("c47menu_sv_noskel"), call("c47menu_sv_scene_refs")))
    except (OSError, RuntimeError, TimeoutError, IndexError) as e:
        import traceback; traceback.print_exc()
        print("  stopped early:", e, "- game alive:", g.alive()); checks["ran to the end"] = False
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("    %-34s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("  %s: %s" % (level, "PASS" if ok else "FAIL")); sys.stdout.flush()
    return ok

def main():
    want = DEFAULT
    if "--levels" in sys.argv:
        want = sys.argv[sys.argv.index("--levels") + 1].split(",")
        if os.environ.get("C47_SHIP_RUN"):             # a ship keeps its four levels: the split's other parts pass at once
            skip = [lv for lv in want if lv not in DEFAULT]; want = [lv for lv in want if lv in DEFAULT]
            if skip: print("ship run: %s not in the ship's levels %s - SKIP" % (",".join(skip), ",".join(DEFAULT)))
    if "--row" in sys.argv:
        lv, r = sys.argv[sys.argv.index("--row") + 1].split("="); ROW[lv] = int(r)
    print("C5_1 is left out (greyed out in the test profile's level list)" if "C5_1" not in want else "")
    res = {lv: one(lv, ROW[lv]) for lv in want}
    print("summary:", " ".join("%s %s" % (lv, "SKIP" if ok is None else "ok" if ok else "FAIL") for lv, ok in res.items()))
    ok = all(v is not False for v in res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
