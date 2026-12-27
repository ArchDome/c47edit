"""Automated headless test: saves in C1_4 (playtest 007: "loading a save after killing just Lei Ling crashed the game",
and "after a load Lei Ling stood with Madam again and the progress was lost").

Real route into C1_4 (level list row 4), Easy, no sound.
  1. rollback: Lei Ling (Concubine) leads 47 to her room (EscortHitmanToRoom -> WaitingInRoom), then the owner's save
     point is set (after the talk: iDialogState 2, iPositionState 1, EscortHitmanToLadderWait; the Madam's
     iHitmanDialog 3), F5, F9: Lei Ling in an EscortHitmanToLadder state where she stood, her ints and the Madam's back.
  2. crash: Lei Ling killed, F5, F9: the game lives, she is dead again (--no-kill: skip).
  --states: print every character's script state 20 s in (research). --trace: the load's timeline (scene pushes,
  plugin phases after the briefing laptop) + screenshots. --crash: a debugger names the object at an IK crash (slow).
  --skip N: c47menu_sv_skip(N) (bisect the restore steps). Run with C47_CRASHLOG=1 (run_all does).
"""
import glob, os, re, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_alert as ta

RUN_ALONE = True
# mutate.py: [Saves] Members=0 (saves.rs:152 SV_MEM_ON: no member block written back) -> red at "her iPositionState
# back" / the Madam's ints; saves off -> red at "saved" / "load done". The plugin copy is private (test-results), so
# the ini edit reaches it
MUTATE = [("ini", "c47menu", "Saves", "Members", "0"), ("feature_off", "saves")]
TL = []                                               # timeline of the load (--trace)
MANUAL = [0]                                          # briefing-laptop presses the test had to make
ASI = tc.ASI

def being_shift():
    """Bytes the mod's being.sdl members add before a character's own members. The offsets below are the
    stock layout's; feature disarm (on in the 023 preset) declares int iRRDisarmed in being.sdl, so every
    subclass member (the Madam's iHitmanDialog, Lei Ling's iDialogState ...) sits 4 bytes further on
    (2026-12-11: the test wrote the wrong words and the Madam checks failed - madame_members_probe.py)."""
    import zipfile
    try: src = zipfile.ZipFile(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")).read("Scripts/AllLevels/Std/being.sdl")
    except Exception: return 0
    # every int / float member the mod declares (R&R names; playtest 030: "iRRDisarmed = 0;" broke the old match,
    # so the Madam checks read the wrong words)
    head = src.split(b"function", 1)[0]                # members only (the RR functions' locals come after)
    # ints / floats only: the stats' bool bRRWit moved nothing (Lei Ling's member dump, playtest 030 - bools pack)
    return 4 * len(re.findall(rb"(?m)^\s*(?:int|float)\s+[if]RR\w*\s*(?:=[^;]*)?;", head))
S = being_shift()
LEVEL = "C1_4"

def plugin_copy():
    """The plugin in a folder of its own with the test install's c47menu.ini + [Menu] LoadScreen=1 (default off) and a
    test tone as the loading track - c47menu reads the ini next to the .asi."""
    import math, wave
    d = os.path.join(TOOLS, "test-results", "saves_c1_4_plugin" + ("_2" if os.environ.get("C47_GAME") else "")); os.makedirs(d, exist_ok=True)
    shutil.copy2(tc.ASI, os.path.join(d, "c47menu.asi"))
    ini = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read()
    track = os.path.join(d, "track.wav")
    w = wave.open(track, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(11025)
    w.writeframes(b"".join(struct.pack("<h", int(2000 * math.sin(i / 11025 * 2 * math.pi * 196))) for i in range(5500))); w.close()
    ini = ini.replace("[Menu]\n", "[Menu]\nLoadScreen=1\nLoadScreenTrack=%s\n" % track, 1)
    open(os.path.join(d, "c47menu.ini"), "w", encoding="latin-1").write(ini)
    return os.path.join(d, "c47menu.asi")

def to_level(g, row=4):
    """The real route into a level of the list (test_checkpoint.to_mission goes to C1_2 with 3 Downs)."""
    g.capture_log()
    for s in g.MENU_TO_LEVEL_LIST.split(","):
        if s.startswith("w"): g.advance(float(s[1:]))
        else: g.press(s); g.advance(0.4)
    for k in ["arrowdown"] * (row + 1) + ["enter", "enter"]: g.press(k); g.advance(0.6)
    g.advance(4); g.briefing_power(); g.advance(10)

def moved(g, secs):
    """{character name: cm moved (x/z) over `secs` of game time}, living characters only."""
    def snap():
        out = {}
        for nm, t in tc.chars(g).items():
            try:
                if g.p.read(t + 0x76e, 1)[0]: continue
                out[nm] = np.array(g.char_pos(t), dtype=float)
            except Exception: pass
        return out
    a = snap(); tc.run(g, secs); b = snap()
    return {nm: float(np.linalg.norm((b[nm] - a[nm])[[0, 2]])) for nm in a if nm in b and np.all(np.isfinite(a[nm])) and np.all(np.isfinite(b[nm]))}

def states(g):
    return {nm: ta.state(g, t) for nm, t in tc.chars(g).items()}

def wait_load(g, call, loads0, tag):
    """F9 was pressed: through the restart (briefing laptop -> power) until the plugin reports the load done."""
    seen = []; t0 = time.time(); powered = False; shots = {}; last_esc = 0; last_ph = 0; n2 = [0]; brief_at = 0
    while time.time() - t0 < 240:
        tc.run(g, 0.25)
        if not g.alive(): return False
        new = [l for l in g.take_log() if "cene" in l]; seen += new
        TL.extend((round(time.time() - t0, 1), l.split(")")[-1].strip()) for l in new)
        if "--trace" in sys.argv and powered and time.time() - last_ph > 2:
            last_ph = time.time()
            try:
                rs = call("c47menu_rs")
                TL.append((round(last_ph - t0, 1), "phases: ck %d sv %d rs %#x death %#x repower %d" % (call("c47menu_checkpoint") >> 28,
                           call("c47menu_sv_state") >> 28, rs, call("c47menu_death"), call("c47menu_ck_repower"))))
                if rs & 0xff == 2:
                    n2[0] += 1
                    if n2[0] in (2, 5):
                        os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True)
                        g.shot(blank_ok=True).save(os.path.join(TOOLS, "test-results", "saves_c1_4_rs2_%d.png" % n2[0]))
            except TimeoutError: TL.append((round(last_ph - t0, 1), "(remote call timed out)"))
        # no plugin calls during the restart: a remote call is a new thread, which waits for the loader lock the level
        # load holds - the test (and so the lockstep game) then stood still for a minute per call
        done = False
        if powered and time.time() - powered > 3:
            try: done = ((call("c47menu_sv_dbg") >> 8) & 0xff) > loads0 and (call("c47menu_sv_state") >> 28) == 0
            except TimeoutError: pass
        if done: return True
        # the briefing laptop after the level's push: the load powers it itself ([Saves] AutoBriefing). The test only
        # presses when it is still the last scene up after 25 s - then "the load powered the briefing" fails
        brief = len(seen) >= 2 and seen[-1].rstrip().endswith(LEVEL + "_Laptop") and any(l.rstrip().endswith("\\" + LEVEL) for l in seen[-3:-1])
        if brief and not brief_at: brief_at = time.time()
        if not brief and brief_at and not powered: powered = time.time()            # it went away: powered by the load
        if brief and brief_at and time.time() - brief_at > 25 and time.time() - last_esc > 4:
            g.press("esc"); g.advance(1); last_esc = time.time(); powered = powered or time.time(); MANUAL[0] += 1
        if powered and "--trace" in sys.argv and int(time.time() - powered) in (5, 15, 30) and not shots.get(int(time.time() - powered)):
            k = int(time.time() - powered); shots[k] = 1
            try: print("  +%ds after power: checkpoint %#x saves state %#x" % (k, call("c47menu_checkpoint"), call("c47menu_sv_state")))
            except TimeoutError: print("  +%ds: remote call timed out" % k)
            g.shot().save(os.path.join(TOOLS, "test-results", "saves_c1_4_load_%d.png" % k))
    print("%s: no load done in 240 s; last scene lines:" % tag, seen[-6:])
    return False

def main():
    stock = "--stock" in sys.argv; research = "--states" in sys.argv
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    crashes = []
    import watch
    watch.catch_crash.__defaults__ = (7200.0, 400) + watch.catch_crash.__defaults__[2:]   # the debugger for the whole run
    T0 = [time.time()]
    def hook(pid, rec):
        d = (rec.get("modules") or {}).get("hitmandlc.dlc", 0)
        if rec.get("code") != 0xc0000005 or rec.get("addr", 0) - d != 0xf4b3e: return None
        from mem import Proc
        p = Proc(pid); r = rec.get("regs", {}); out = {"t": round(time.time() - T0[0], 1)}
        def nm(o):
            for f in (lambda: p.cstr(p.u32(p.u32(o + 0x44) + 0x34), 60), lambda: p.cstr(p.u32(o + 0x34), 60)):
                try:
                    v = f()
                    if v and v.isprintable(): return v
                except Exception: pass
            return None
        for k in ("Ecx", "Esi", "Edi", "Ebx", "Ebp"):
            v = r.get(k, 0); out[k] = (hex(v), nm(v))
        out["stack"] = [(hex(v), nm(v)) for v in rec.get("stack", [])[:12] if nm(v)]
        mods = sorted(((b, n) for n, b in (rec.get("modules") or {}).items()), reverse=True)
        out["code refs"] = []
        for v in rec.get("stack", []):
            for b, n in mods:
                if b <= v < b + 0x400000 and n.lower().endswith((".dlc", ".dll", ".asi", ".exe")):
                    out["code refs"].append("%s+%#x" % (n, v - b)); break
        return out
    crashes = []
    dbg = dict(crash=crashes, crash_hook=hook) if "--crash" in sys.argv else {}   # the debugger slows the game a lot
    asi = ASI if stock or "--no-curtain" in sys.argv else plugin_copy()
    ta.ASI = asi                                      # test_saves_alert.set_state calls through this path
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[] if stock else [asi], **dbg)
    call = (lambda name, *a: 0) if stock else (lambda name, *a: g.plugin_call(asi, name, a))
    checks = {}
    try:
        to_level(g)
        call("c47menu_sv_set_difficulty", 0)
        if "--skip" in sys.argv: print("restore steps left out:", hex(int(sys.argv[sys.argv.index("--skip") + 1], 0))); call("c47menu_sv_skip", int(sys.argv[sys.argv.index("--skip") + 1], 0))
        tc.run(g, 5.0)
        cs = tc.chars(g)
        print("%d characters:" % len(cs), sorted(cs))
        if "Concubine" not in cs: raise RuntimeError("no Lei Ling (Concubine) in this level (wrong row?)")
        try: print("47 wears:", tc.dress(g))
        except Exception as e: print("dress:", e)
        if research:
            tc.run(g, 15.0)
            for nm, s in sorted(states(g).items()): print("  %-40s %s" % (nm, s))
        def save_load(tag):
            """F5, F9 through the restart; the checks of the load itself. -> (characters, states) after it"""
            g.press("f5"); tc.run(g, 1.5)
            checks[tag + ": saved"] = len(ts.quick_saves()) >= 1
            save_pos = np.array(g.hero_pos())
            loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
            g.take_log(); g.press("f9"); T0[0] = time.time()
            m0 = MANUAL[0]
            checks[tag + ": load done"] = wait_load(g, call, loads0, tag)
            checks[tag + ": game alive"] = g.alive()
            tc.run(g, 2.0); g._hero = 0
            checks[tag + ": the load powered the briefing"] = MANUAL[0] == m0 and call("c47menu_ck_briefs") > 0
            if "--no-curtain" not in sys.argv:
                ls = call("c47menu_ls")
                print("%s: curtain %s, %d frames drawn, shown %d times, muted %d, track %d" % (tag, "up" if ls & 1 else "down", (ls >> 8) & 0xffff, ls >> 24, (ls >> 22) & 1, (ls >> 23) & 1))
                checks[tag + ": curtain drawn, then down"] = ls & 1 == 0 and (ls >> 8) & 0xffff > 30
                g.shot(os.path.join(TOOLS, "test-results", "saves_c1_4_%s_after.png" % tag))
            checks[tag + ": 47 where he was"] = float(np.linalg.norm(np.array(g.hero_pos()) - save_pos)) < 100
            return tc.chars(g), states(g)
        # 1. rollback (playtest 007: "Lei Ling stood with Madam again"): Lei Ling leads 47 to her room
        #    (EscortHitmanToRoom -> WaitingInRoom, her int member iPositionState = 2 at +0x2ec), F5, F9
        lei = cs["Concubine"]
        if "--kill-only" in sys.argv:
            die = g.p.modules()["hitmandlc.dlc"] + (tc.DIE - 0x0fcc0000)
            code = bytes([0xb9]) + struct.pack("<I", lei) + bytes([0xb8]) + struct.pack("<I", die) + bytes([0xff, 0xd0, 0xc2, 0x04, 0x00])
            g.game_thread_call(g.remote.alloc(code), 0); g.step(1); g.advance(4)
            checks["Lei Ling dead"] = bool(g.p.read(lei + 0x76e, 1)[0])
            cs3, _ = save_load("kill")
            t3 = cs3.get("Concubine")
            checks["Lei Ling dead again"] = bool(t3 and g.p.read(t3 + 0x76e, 1)[0])
            raise StopIteration
        ta.set_state(g, lei, "C1_4_Lei.EscortHitmanToRoom")
        path = []
        for i in range(90):
            lp = np.array(g.char_pos(lei)); hp = np.array(g.hero_pos()); d = lp - hp; dist = np.linalg.norm(d[[0, 2]])
            if dist > 250: tc.move(g, g.hero(), lp - d / max(dist, 1) * 200)
            tc.run(g, 0.5); st = ta.state(g, lei)
            if not path or path[-1] != st: path.append(st)
            if st and st.endswith("WaitingInRoom"): tc.run(g, 2.0); break
        print("Lei Ling's states:", path)
        checks["Lei Ling in her room"] = bool(path and path[-1].endswith("WaitingInRoom"))
        # the owner's save (playtest 007 log): after the talk in her room, Lei Ling on her way to the ladder -
        # iDialogState 2, iPositionState 1, bOverrideNeutralStuff 1, state EscortHitmanToLadderWait; the Madam done
        # with her three welcomes (iHitmanDialog 3, right after Neutral's block). Member offsets from the scripts'
        # declaration order + tools/scratch/int_members_probe.py.
        vm = g.p.u32(lei + 0xa43); b = g.p.u32(vm + 0xe0)
        mad = cs["BrothelMadame"]; mb = g.p.u32(g.p.u32(mad + 0xa43) + 0xe0)
        print("member blocks (being.sdl shift %d): Lei Ling %d bytes, the Madam %d bytes" % (S, g.p.u32(vm + 0xe4) - b, g.p.u32(g.p.u32(mad + 0xa43) + 0xe4) - mb))
        g.p.write(b + 0x2e8 + S, struct.pack("<3I", 2, 1, g.p.u32(b + 0x2f0 + S))); g.p.write(b + 0x2f8 + S, struct.pack("<I", 1))
        print("the Madam's rDialog (+0x80, her Talk action) at the start: %#x" % g.p.u32(mb + 0x80 + S))
        # her own members (tools/scratch/madame_members_probe.py): iHitmanDialog +0x29c, bDialogMode +0x2a0
        g.p.write(mb + 0x29c + S, struct.pack("<2I", 3, 0))           # three welcomes done, her Talk off
        ta.set_state(g, lei, "C1_4_Lei.EscortHitmanToLadderWait"); tc.run(g, 1.5)
        print("set: the Madam's iHitmanDialog %d, bDialogMode %d, rDialog %#x" % (g.p.u32(mb + 0x29c + S), g.p.u32(mb + 0x2a0 + S), g.p.u32(mb + 0x80 + S)))
        pos_room = np.array(g.char_pos(lei))
        mem = g.p.u32(b + 0x2ec + S)
        words = lambda base: " ".join("%x" % g.p.u32(base + o) for o in range(0x2d8, 0x30c, 4))
        print("Lei Ling's words +0x2d8..: %s" % words(b))
        before = states(g)
        print("before the save: Lei Ling %s, iPositionState %d, Madame %s" % (before.get("Concubine"), mem, before.get("BrothelMadame")))
        moving0 = moved(g, 4.0)
        walkers = sorted(nm for nm, d in moving0.items() if d > 80)
        print("walking before the save (> 80 cm in 4 s): %s" % walkers)
        if os.environ.get("C1_4_REF"):          # would the post-load sweep kick legit waiters? (+0x7db set, no path, observer, not in a dialog; same spot 8 s on)
            def waits_now():
                out = {}
                for nm, tl in tc.chars(g).items():
                    try:
                        if g.p.read(tl + 0x76e, 1)[0] or not g.p.u32(tl + 0x1f6) or g.p.read(tl + 0x7db, 1)[0] != 1 or g.p.u32(tl + 0x8c5) or not g.p.u32(tl + 0xa43) or not g.p.u32(tl + 0x941): continue
                        vm = g.p.u32(tl + 0xa43); s = g.p.cstr(g.p.u32(vm + 0xb9), 96)
                        if any(w in s for w in ("Dialog", "CutSeq", "Cutscene", "CutScene")): continue
                        out[nm] = (np.array(g.char_pos(tl)), s)
                        if os.environ.get('C1_4_WORDS'): print('   waiter %-42s %-36s %s' % (nm, s, [hex(g.p.u32(tl + 0x7d0 + 4 * k)) for k in range(10)]))
                    except OSError: pass
                return out
            for rnd in range(3):
                w0 = waits_now(); tc.run(g, 8.0); w1 = waits_now()
                still = {n: w1[n][1] for n in w0 if n in w1 and np.linalg.norm(w0[n][0] - w1[n][0]) < 30}
                print("REF waiters (round %d): flagged %d, still waiting and under 30 cm after 8 s: %d %s" % (rnd, len(w0), len(still), still))
                tc.run(g, 20.0)
        pos_room = np.array(g.char_pos(lei))          # again: she may have set off in the seconds since (laptop 12-26: 628 cm, no fault of the load)
        cs2, after = (tc.chars(g), states(g)) if os.environ.get("C1_4_REF") else save_load("rollback")      # C1_4_REF=1: no save / load (reference: who idles that long anyway?)
        lei_now = np.array(g.char_pos(cs2.get("Concubine"))) if cs2.get("Concubine") else None   # before she walks on
        mb1 = g.p.u32(g.p.u32(cs2["BrothelMadame"] + 0xa43) + 0xe0)
        print("right after the load: the Madam's iHitmanDialog %d, bDialogMode %d, rDialog %#x" % (g.p.u32(mb1 + 0x29c + S), g.p.u32(mb1 + 0x2a0 + S), g.p.u32(mb1 + 0x80 + S)))
        moving1 = moved(g, 15.0)
        frozen = [nm for nm in walkers if moving1.get(nm, 0.0) < 50]
        print("walker restart (sv_pw: saved paths | walks | handlers | skipped): %#x" % call("c47menu_sv_pw"))
        print("walkers waiting for a walk result with none going, kicked after 8 s: %d" % (call("c47menu_sv_pw_sweep") or 0))
        print("after the load (15 s): %s; frozen: %s" % ({nm: round(moving1.get(nm, -1)) for nm in walkers}, frozen))
        for nm in (["AsianBartender"] if os.environ.get("C1_4_REF") else frozen)[:2]:      # what a stuck walker's script / VM looks like (compare a C1_4_REF=1 run: the same walker walking)
            try:
                tl = cs2[nm]; vm = g.p.u32(tl + 0xa43)
                print("   dump %s: tlo+0x7d8 %s; path %#x; vm %#x state %s" % (nm, [hex(g.p.u32(tl + 0x7d8 + 4 * k)) for k in range(8)], g.p.u32(tl + 0x8c5), vm, g.p.cstr(g.p.u32(vm + 0xb9), 80) if vm else None))
                if vm: print("   vm words 0x80..0x110: %s" % [hex(g.p.u32(vm + 0x80 + 4 * k)) for k in range(36)])
            except Exception as e: print("   dump failed:", e)
        if frozen:      # idle at 0-15 s may be a walker that arrived and waits (soldiers for their officer, waiters between jobs): look again 40 s on
            for nm in frozen: print("   idle at 0-15 s %s: state before the save %s, after the load %s" % (nm, before.get(nm), states(g).get(nm)))
            for nm in walkers:                       # pw_fresh's why (1 no skeleton flag, 2 no path, 3 no observer, 4 bad, 5 taken) / pw_restore's verdict (1 dead, 2 path, 3 no observer, 4 walk, 5 handler)
                try:
                    w = call("c47menu_sv_pw_why", cs2[nm])
                    print("   %s %s: slot %#x why %d verdict %d" % ("FROZEN" if nm in frozen else "walks ", nm, w & 0xff, (w >> 8) & 0xff, (w >> 16) & 0xff))
                    if (w >> 8) & 0xff == 6: print("      unreadable end (x, y, z bits, point count): %s" % [hex(call("c47menu_sv_pw_raw", w & 0xff, k)) for k in range(16)])
                except Exception as e: print("   why:", e)
            tc.run(g, 40.0); late = moved(g, 20.0)
            still = [nm for nm in frozen if late.get(nm, 0.0) < 50]
            print("still idle 55-75 s after the load: %s" % still)
            if still:      # waiters / the herbalist idle at their work for minutes (IdleWorking, DoWork): one more look 40 s on
                tc.run(g, 40.0); late2 = moved(g, 20.0)
                still = [nm for nm in still if late2.get(nm, 0.0) < 50]
                print("still idle 115-135 s after the load: %s" % still)
            frozen = still
        for nm in frozen: print("   frozen %s: state before the save %s, after the load %s" % (nm, before.get(nm), states(g).get(nm)))
        checks["walkers walk on after the load (owner: the Madam and a patrol guard froze)"] = not frozen
        t = cs2.get("Concubine")
        vm2 = g.p.u32(t + 0xa43); mem2 = g.p.u32(g.p.u32(vm2 + 0xe0) + 0x2ec + S)
        print("Lei Ling's words +0x2d8.. after the load: %s" % words(g.p.u32(vm2 + 0xe0)))
        d = float(np.linalg.norm((lei_now if lei_now is not None else np.array(g.char_pos(t))) - pos_room))
        print("after the load: Lei Ling %s, %.0f cm from where she was, iPositionState %d, Madame %s" % (after.get("Concubine"), d, mem2, after.get("BrothelMadame")))
        mb2 = g.p.u32(g.p.u32(cs2["BrothelMadame"] + 0xa43) + 0xe0)
        print("the Madam's iHitmanDialog %d, bDialogMode %d; members not restored %d, states restored %d" % (g.p.u32(mb2 + 0x29c + S), g.p.u32(mb2 + 0x2a0 + S), call("c47menu_sv_mem_fail"), call("c47menu_sv_states")))
        checks["Lei Ling on her way to the ladder"] = bool(after.get("Concubine", "").startswith("C1_4_Lei.EscortHitmanToLadder")) and d < 300
        checks["her iPositionState back"] = mem2 == mem == 1
        checks["the Madam's iHitmanDialog / bDialogMode back"] = g.p.u32(mb2 + 0x29c + S) == 3 and g.p.u32(mb2 + 0x2a0 + S) == 0
        print("the Madam's rDialog after the load: %#x (0 = no Talk offer)" % g.p.u32(mb2 + 0x80 + S))
        checks["the Madam offers no Talk"] = g.p.u32(mb2 + 0x80 + S) == 0     # rDialog (+0x80, madame_idle_probe.py) (being.sdl: the Talk action)
        checks["Madame idles"] = (after.get("BrothelMadame") or "").startswith("C1_4_Madame.Idle")
        diff = {nm: (before.get(nm), after.get(nm)) for nm in before if before.get(nm) != after.get(nm)}
        print("states changed by the load (%d of %d):" % (len(diff), len(before)))
        for nm, (a, b2) in sorted(diff.items()): print("  %-40s %s -> %s" % (nm, a, b2))
        # 2. the crash (playtest 007: "loading a save after killing just Lei Ling crashed the game")
        if "--no-kill" not in sys.argv:
            # on the game thread, as the plugin's replay does (a remote-thread call of the Die native while the game
            # ran ended the game once in a batch: HitmanDlc 0xfdf6da0 under 0xfe009c0)
            die = g.p.modules()["hitmandlc.dlc"] + (tc.DIE - 0x0fcc0000)
            code = bytes([0xb9]) + struct.pack("<I", t) + bytes([0xb8]) + struct.pack("<I", die) + bytes([0xff, 0xd0, 0xc2, 0x04, 0x00])
            g.game_thread_call(g.remote.alloc(code), 0); g.step(1); g.advance(4)
            checks["Lei Ling dead"] = bool(g.p.read(t + 0x76e, 1)[0])
            cs3, _ = save_load("kill")
            t3 = cs3.get("Concubine")
            checks["Lei Ling dead again"] = bool(t3 and g.p.read(t3 + 0x76e, 1)[0])
        print("load error %d, steps put off %#x, characters without a skeleton left alone %d, laptop power re-pressed %d,"
              " scene refs left alone %d, states found by name only %d"
              % (call("c47menu_sv_err"), call("c47menu_ck_defer"), call("c47menu_sv_noskel"), call("c47menu_ck_repower"),
                 call("c47menu_sv_scene_refs"), call("c47menu_sv_state_suffix")))
    except StopIteration: pass
    except (OSError, RuntimeError, TimeoutError) as e:
        import traceback; traceback.print_exc()
        print("the test stopped early:", e, "- game alive:", g.alive()); checks["ran to the end"] = False
    finally:
        ex = [r for r in crashes if "code" in r]          # every exception, handled ones too: show the last ones
        died = any(r.get("exit") for r in crashes)
        for rec in ex[-3:] if died else []:
            mods = rec.get("modules") or {}
            a = rec.get("addr", 0); m = max(((n, b) for n, b in mods.items() if b <= a), key=lambda nb: nb[1], default=("?", 0))
            print("exception %#x at %s+%#x" % (rec["code"], m[0], a - m[1]), "regs", {k: hex(v) for k, v in rec.get("regs", {}).items() if isinstance(v, int)})
            print("   stack", [hex(v) for v in rec.get("stack", [])[:16]])
        if TL and (died or "--trace" in sys.argv):
            print("load timeline:"); prev = None
            for t, l in TL:
                if l != prev: print("  %6.1f  %s" % (t, l)); prev = l
        if ex: print("%d exceptions in all (handled ones included); game exited: %s" % (len(ex), died))
        for rec in ex:
            mods = rec.get("modules") or {}; d = mods.get("hitmandlc.dlc", 0)
            if rec.get("extra") and rec.get("addr", 0) - d == 0xf4b3e: print("crash site object:", rec["extra"]); break
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-22s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
