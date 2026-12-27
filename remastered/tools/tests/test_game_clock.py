"""STATUS 12-24 23:05 (a3-044): moved to C1_2's route, NOT RUN YET (no game slots during the full run); still in
QUARANTINE.txt until a run passes.

Automated headless test: can the engine's game clock (System.GetTime: the double at sysinterface + 0x37c5, seconds)
go BACK by more than 0.5 s inside one mission without a load or a restart? rating.rs rt_draw (RT_LAST_T), c47turn
hero_gen (HG_T) and npc_collide.rs (NC_MS) read such a drop as "a load / a new 47"; if normal play makes one, they
misfire. (npc_collide also resets on any step back at all and on a step forward of more than 1 s: both are counted.)

One game, C1_2 by the real route (menu -> level list -> briefing laptop -> power; test_checkpoint.to_mission's). C1_2
plays its opening cut sequence (CarArrival, MustFinish) about 26 s in; F5 waits for the limo window to end
(test_checkpoint.wait_limo). 12-24 C1_1 (the first route) left the run in the hub: there the first Esc POPPED the
intro's scene and every later Esc pushed OptionsScreen again (tasks/notes/a3-clock.md). `--c1-1`: that route still.
c47menu is a private copy with its own ini
([Menu] Rating=1 for the hub's rating block, [SecondWind] Enabled=1 Seconds=4 TimeScalePercent=25), "invisible 1",
Easy (unlimited quick saves). Lockstep: the clock is read after every frame through these phases:
  judged (a drop over DROP_S here = FAIL):
    the intro cut sequence watched to its end (c47menu_cutscene's frame counter grows, then stands); plain play;
    the C1_2 limo window (wait_limo); the Esc pause hub (Esc until the last scene loaded is OptionsScreen,
    c47menu_airport_last): NOT judged on the engine's clock (kind "engine": the clock is the top scene's - the hub reads its
    own time from 0 and closing it gives the mission's back where it stood, tools/scratch/clock_pause_probe.py); judged
    instead on c47menu's own clock (common/clock.rs, a3-clock): c47menu_clock_held 1 with the hub up and 0 after it,
    c47menu_rating_backs unchanged (no "new copy"); the hub drawn (rating_get(12) grows) and closed again (the clock back
    past where it stood, Esc pressed again up to 3 times: 12-24 a second Esc that did not close it left the whole rest
    of the run in a menu - no bullet time, fast forward, F9 or F11); bullet time (F, passed on as the
    engine's SlowMotion key; time scale 0.1) on and off; fast forward (middle mouse held, scale 4) and released; F5
    quick save and the seconds after it; the restarted mission's intro cut sequence skipped with Esc; Second Wind
    (a "gunshot" death: the plugin's slow-mo window, then the normal death); the death camera until the game-over
    screen.
  controls (MUST show a drop over DROP_S, else the detector itself is not proven = FAIL):
    F9 (the quick save loaded through the mission restart, sal.wait_load), F11 F11 (quick restart).
  allowed / info (printed, not judged): the mission start after the briefing laptop (twice), the game-over screen.
Coverage is checked too (a phase that did not really happen proves nothing): cut sequence frames counted, the hub
drawn, the time scale reached in bullet time / fast forward, the quick save written, F9's load done, the restart's
level push, Esc skipping a running sequence (not when it is MustFinish - C1_2's CarArrival is: printed NOT covered),
the hub up (OptionsScreen), the Second Wind window.
Printed: a table per phase (frames, game seconds, time scale range, steps back, biggest step back and forward) and
every drop with the scene log lines around it.
Not covered here (tasks/notes/a3-f9proof.md): the in-mission laptop (the harness cannot open it), elevators (C1_4 /
C5), other levels' scripted scene changes, the weapon wheel's slow-mo, the death screen's buttons, the steady-aim
slow-mo.
The intro watch starts as soon as the mission's clock runs (after the start's drop), not after the settle: 12-24 the
intro had ended during the settle (504 frames at the first look) and the watch saw nothing run.
MUTATE: env C47_GCLOCK_MUTATE=judge_loads (the controls judged like normal play: their drops must turn it red);
const DROP_S=1000 (the detector blind: the controls show no drop: red); ini QuickRestartKey=0 (no restart: red);
env C47MENU_CLOCK_RAW=1 (c47menu's clock raw, as before a3-clock: the hub restarts the rating: red).
RUN_ALONE: the saves folder and the plugin's wall-clock key presses (restart, death screen). About 5-7 min.
"""
import os, shutil, struct, sys, time, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc              # also binds F5 / F9 in headless.Game.KEYS
import test_saves as ts
import test_saves_all_levels as sal
from test_death_wait import kill          # health 0 + the hero's die slot, as a fatal hit ends him
from test_quick_restart import f10 as f11  # one press of the quick restart key (F11)

RUN_ALONE = True
MUTATE = [("env", "C47_GCLOCK_MUTATE", "judge_loads"), ("const", "DROP_S", 1000.0),
          ("ini", "c47menu", "Menu", "QuickRestartKey", "0"), ("env", "C47MENU_CLOCK_RAW", "1")]
DROP_S = 0.5                 # rating.rs / hero_gen: gt + 0.5 < last = "a new copy of the mission"
FWD_S = 1.0                  # npc_collide.rs: now - last > 1000 ms forgets everybody too
LEVEL, ROW = ("C1_1", 1) if "--c1-1" in sys.argv else ("C1_2", 2)   # level-list row (test_saves_all_levels.ROW)
INTRO_WAIT = 8.0 if LEVEL == "C1_1" else 40.0   # game s until the opening sequence runs (C1_2's CarArrival ~26 s in)
CLOCK, SCALE = 0x37c5, 0x398d   # sysinterface: game time (f64, s), time scale (f32: 0.1 bullet time, 4 fast forward)
PLUG = os.path.join(TOOLS, "test-results", "game_clock_plugin")
MUT = os.environ.get("C47_GCLOCK_MUTATE", "")
headless.Game.KEYS["f"] = (0x46, 0x21)          # c47menu BulletTimeKey (default F) -> the engine's SlowMotion
headless.Game.KEYS["scroll"] = (0x91, 0x46)     # the engine's own SlowMotion key (Scroll Lock)
u32 = headless.u32

def mmb(g, down):
    """Middle mouse button (c47menu fast forward while held; as test_fast_forward)."""
    u32.PostMessageW(g.hwnd, 0x0207 if down else 0x0208, 0x10 if down else 0, (300 << 16) | 400)

class Rec:
    """The clock after every frame, by phase. kind: judged / control / allowed / info."""
    def __init__(self, g):
        self.g = g; self.n = 0; self.last = None; self.phase = None; self.phases = []; self.drops = []
        self.lines = []; self.since_back = 0.0; self.t0 = time.time()

    def begin(self, name, kind, group):
        if MUT == "judge_loads" and kind == "control": kind = "judged"
        self.phase = dict(name=name, kind=kind, group=group, frames=0, first=None, end=None, adv=0.0, back=0,
                          most_back=0.0, fwd=0.0, fwd_big=0, smin=None, smax=None, wall0=time.time(), wall=0.0,
                          n0=self.n)
        self.phases.append(self.phase); self.since_back = 0.0
        print("  [%5.1f s] %s" % (time.time() - self.t0, name)); sys.stdout.flush()

    def sample(self):
        g = self.g; si = g.sysinterface()
        t = struct.unpack("<d", g.p.read(si + CLOCK, 8))[0]
        sc = struct.unpack("<f", g.p.read(si + SCALE, 4))[0]
        ph = self.phase; ph["frames"] += 1; ph["end"] = t; ph["wall"] = time.time() - ph["wall0"]
        if ph["first"] is None: ph["first"] = t
        ph["smin"] = sc if ph["smin"] is None else min(ph["smin"], sc)
        ph["smax"] = sc if ph["smax"] is None else max(ph["smax"], sc)
        if self.last is not None:
            d = t - self.last
            if d < 0:
                ph["back"] += 1; ph["most_back"] = max(ph["most_back"], -d); self.since_back = 0.0
            else:
                ph["adv"] += d; self.since_back += d
                ph["fwd"] = max(ph["fwd"], d)
                if d > FWD_S: ph["fwd_big"] += 1
            if d < -DROP_S:
                self.drops.append(dict(phase=ph["name"], kind=ph["kind"], group=ph["group"], n=self.n, before=self.last,
                                       after=t, scale=sc, wall=time.time() - self.t0))
        self.last = t; self.n += 1
        if self.n % 30 == 0 and not g.alive(): raise RuntimeError("game process has exited")
        return t

    def run(self, wall=None, game=None, frames=None, pace=0.02):
        """Frame by frame, a sample after each, until `wall` real s / `game` s of clock progress / `frames` frames
        (whichever comes first; a game-time run is capped at 6x its length in wall time - the clock may stand)."""
        w0 = time.time(); a0 = self.phase["adv"]; k = 0
        cap = wall if wall is not None else (max(6.0 * game, 10.0) if game is not None else None)
        while True:
            self.g.step(1); k += 1; self.sample()
            if pace: time.sleep(pace)
            if frames is not None and k >= frames: break
            if game is not None and self.phase["adv"] - a0 >= game: break
            if cap is not None and time.time() - w0 >= cap: break

    def scene_lines(self, n0, n1):
        return [l.split(")", 1)[-1].strip()[-90:] for n, l in self.lines if n0 <= n <= n1
                and any(k in l.lower() for k in ("cene", "push", "terminate", "load", "restart"))]

class Tee(list):
    """g.log that also keeps every engine log line with the sample index it came at (take_log() still drains g.log:
    sal.wait_load reads it)."""
    def __init__(self, rec): super().__init__(); self.rec = rec
    def append(self, line):
        super().append(line); self.rec.lines.append((self.rec.n, line))

def mission_up(g):
    """47 alive in the level (memory only: no remote call while a level may still be loading)."""
    try:
        g._hero = 0; h = g.hero()
        return struct.unpack("<i", g.p.read(h + 0x3024, 4))[0] > 0
    except Exception: return False

def settle(rec, g, cap=60.0):
    """After a level start: sample until 47 lives and the clock ran 1 s with no step back (and >= 3 s of wall time)."""
    w0 = time.time()
    while time.time() - w0 < cap:
        rec.run(frames=15)
        if time.time() - w0 >= 3.0 and rec.since_back >= 1.0 and mission_up(g): return True
    print("   mission not steady after %.0f s" % cap); return False

def main():
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nRating=1\n[SecondWind]\nEnabled=1\nSeconds=4\nHeadshots=3\nTimeScalePercent=25\nReviveHealth=25\n")
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["invisible 1"], lock=True, timeout=240, own_profile=True,
                      plugins=[os.path.join(PLUG, "c47menu.asi")])
    menu = next(p for p in g.plugins if "c47menu" in os.path.basename(str(p)).lower())
    call = lambda name, *a: g.plugin_call(menu, name, a)
    rec = Rec(g); g.log = Tee(rec)
    tc.run = lambda g_, secs: rec.run(wall=secs)        # sal.wait_load's frames are sampled too
    checks = {}; info = {}; ran = False
    scale = lambda: struct.unpack("<f", g.p.read(g.sysinterface() + SCALE, 4))[0]
    try:
        # ---- to the mission
        rec.begin("menu route + briefing laptop", "info", "menu")
        g.capture_log()
        for s in g.MENU_TO_LEVEL_LIST.split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s); g.advance(0.4)
        for k in ["arrowdown"] * (ROW + 1) + ["enter", "enter"]: g.press(k); g.advance(0.6)
        rec.run(wall=4.0)
        rec.begin("mission start (laptop powered)", "allowed", "start1")
        g.briefing_power(); w0 = time.time(); nd = len(rec.drops)
        while time.time() - w0 < 60 and not (len(rec.drops) > nd and rec.since_back >= 0.3): rec.run(frames=3)
        cs = lambda: call("c47menu_cutscene") & 0xffff
        # ---- the intro cut sequence, watched to its end (from the first 0.3 s of the mission's clock)
        rec.begin("intro cut sequence playing (to its end)", "judged", "cutscene")
        c_start = c0 = cs(); grew = False; stood = 0; w0 = time.time()
        while time.time() - w0 < 90:
            rec.run(wall=0.5, pace=0.01)
            c = cs()
            if c > c0: grew = True; stood = 0
            elif grew: stood += 1
            elif rec.phase["adv"] > INTRO_WAIT: break            # nothing ran in INTRO_WAIT s: no sequence (now)
            if stood >= 2: break
            c0 = c
        info["intro: sequence frames at the first look / at the end"] = (c_start, cs())
        info["intro: seen running in the judged watch, game s watched"] = (grew, round(rec.phase["adv"], 1))
        checks["coverage: a cut sequence ran in the judged watch"] = grew
        rec.begin("mission settles", "judged", "play"); settle(rec, g)
        call("c47menu_sv_set_difficulty", 0)
        if LEVEL == "C1_2":
            rec.begin("C1_2 limo window (F5 refused in it)", "judged", "play"); tc.wait_limo(g)
        # ---- plain play
        rec.begin("plain play", "judged", "play"); rec.run(game=2.0)
        # ---- the Esc pause hub
        rec.begin("Esc pause hub open", "engine", "hub")
        scene = lambda: g.p.read(call("c47menu_airport_last"), 64).split(b"\0")[0].decode("latin-1")
        h0 = call("c47menu_rating_get", 12); b0 = call("c47menu_rating_backs"); t_in = rec.last
        g.press("esc"); rec.run(wall=1.0); opens = 1
        while scene().lower() != "optionsscreen" and opens < 3:     # (C1_1: the first Esc popped the intro's scene)
            g.press("esc"); opens += 1; rec.run(wall=1.0)
        rec.run(wall=2.0)
        h1 = call("c47menu_rating_get", 12); held_up = call("c47menu_clock_held"); h_scene = scene()
        info["hub: Esc presses to open it, last scene loaded"] = (opens, h_scene)
        checks["coverage: the hub is up (last scene loaded OptionsScreen)"] = h_scene.lower() == "optionsscreen"
        info["hub: rating block frames drawn while open, game s while open"] = (h1 - h0, round(rec.phase["adv"], 2))
        checks["coverage: the pause hub was drawn"] = h1 > h0
        rec.begin("pause hub closed", "engine", "hub"); tries = 0
        while tries < 3:
            g.press("esc"); tries += 1; rec.run(wall=1.0)
            if rec.last is not None and t_in is not None and rec.last > t_in: break
        rec.run(wall=1.0)
        held_after = call("c47menu_clock_held"); b1 = call("c47menu_rating_backs")
        info["hub: Esc presses to close it, c47menu clock held up / after, rating restarts"] = (tries, held_up, held_after, b1 - b0)
        checks["coverage: the hub closed (the mission's clock back past where it stood)"] = rec.last > t_in
        checks["hub: c47menu's clock held while it was up, running after it"] = held_up == 1 and held_after == 0
        checks["hub: no rating restart (c47menu_rating_backs)"] = b1 == b0
        # ---- bullet time
        rec.begin("bullet time on", "judged", "bullet")
        how = None
        for key in ("f", "scroll"):
            g.press(key); rec.run(frames=10)
            if scale() < 0.5: how = key; break
        if how is None:                                           # keys did nothing: the same float the key toggles
            call("c47menu_slowmo_test", 3, 100); rec.run(frames=5); how = "test hook"
        rec.run(wall=3.0)
        info["bullet time: started by"] = how
        checks["coverage: bullet time (time scale <= 0.15)"] = rec.phase["smin"] is not None and rec.phase["smin"] <= 0.15
        rec.begin("bullet time off", "judged", "bullet")
        if scale() < 0.5:
            if how in ("f", "scroll"): g.press(how); rec.run(frames=10)
            if scale() < 0.5: call("c47menu_slowmo_test", 3, 1000)
        rec.run(wall=1.5)
        # ---- fast forward
        rec.begin("fast forward (middle mouse held)", "judged", "ffwd")
        mmb(g, True); rec.run(frames=90, pace=0.01); mmb(g, False)
        checks["coverage: fast forward (time scale >= 3.5)"] = rec.phase["smax"] is not None and rec.phase["smax"] >= 3.5
        rec.begin("fast forward released", "judged", "ffwd"); rec.run(frames=30)
        # ---- F5 without a load
        rec.begin("F5 quick save + 3 s", "judged", "f5")
        sv = lambda: max([os.path.getmtime(p) for p in ts.quick_saves()] or [0])
        m0 = sv(); w0 = time.time(); tries = 0
        while time.time() - w0 < 60:                              # a dialog / sequence refuses a save by design: retry
            g.press("f5"); tries += 1; rec.run(wall=1.5)
            if sv() > m0: break
            rec.run(wall=0.5)
        saved = sv() > m0
        rec.run(game=3.0)
        info["F5: presses until saved"] = tries
        checks["coverage: the quick save was written"] = saved
        # ---- control 1: F9
        rec.begin("F9 load (control)", "control", "f9")
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9"); rec.run(wall=0.3)
        manual = [0]
        done = sal.wait_load(g, call, loads0, LEVEL, sal.has_laptop(LEVEL), manual)
        rec.run(wall=2.0); g._hero = 0
        info["F9: briefing laptop powered by the test"] = manual[0]
        checks["control F9: the load finished"] = bool(done)
        # ---- control 2: F11 F11
        rec.begin("F11 F11 quick restart (control)", "control", "restart")
        # the lines are looked for from BEFORE the first F11: the restart can load whole inside the second press's frames
        # (12-26 trial lane: pushed and laptop up at 101 s, but both lines came before the old start -> a false FAIL)
        i0 = len(rec.lines)
        f11(g); rec.run(wall=1.0); f11(g)
        w0 = time.time(); laptop = False
        while time.time() - w0 < 150:                              # the plugin presses through on the wall clock
            rec.run(wall=0.5)
            new = [l.lower().rstrip() for _, l in rec.lines[i0:]]
            pushed = any("prescene push" in l and LEVEL.lower() in l for l in new)
            laptop = pushed and any(l.endswith(LEVEL.lower() + "_laptop") for l in new)
            if laptop: break
        checks["control F11 F11: the level was pushed again (laptop up)"] = laptop
        if laptop:
            rec.run(wall=4.0)
            rec.begin("mission start after the restart (laptop powered)", "allowed", "start2")
            g.press("esc"); settle(rec, g)
            # ---- the intro again, skipped with Esc
            rec.begin("restarted mission: intro cut sequence, Esc", "judged", "skip")
            c0 = cs(); w0 = time.time(); a0 = rec.phase["adv"]
            while time.time() - w0 < 90 and rec.phase["adv"] - a0 < INTRO_WAIT:   # (C1_2: ~26 s in)
                rec.run(wall=0.5, pace=0.01)
                if cs() > c0: break
            must = call("c47menu_cutscene_must"); c0 = cs(); rec.run(wall=1.5, pace=0.01); c1 = cs()
            info["skip: sequence running, MustFinish"] = (c1 > c0, must)
            if c1 > c0 and not must:
                g.press("esc"); rec.run(wall=1.0); c2 = cs(); a2 = rec.phase["adv"]; rec.run(wall=1.0); c3 = cs()
                ran_on = rec.phase["adv"] - a2                     # the clock ran on (not the hub paused it)
                info["skip: sequence frames 1 s / 2 s after Esc, game s in that second"] = (c2, c3, round(ran_on, 2))
                checks["coverage: Esc skipped a running cut sequence"] = c3 == c2 and ran_on > 0.3
                if ran_on <= 0.3: print("   the clock stood after Esc: the hub opened? closing it"); g.press("esc")
            elif must:
                print("   %s's opening sequence is MustFinish: Esc does not skip it - the skip case is NOT covered" % LEVEL)
                rec.run(wall=1.0)
                while cs() > c0 and time.time() - w0 < 120: c0 = cs(); rec.run(wall=1.0)   # to its end (no Esc)
            else:
                checks["coverage: Esc skipped a running cut sequence"] = False     # it was not running any more
            rec.run(game=3.0)
        # ---- Second Wind, then the death camera
        rec.begin("Second Wind slow-mo window", "judged", "sw")
        g._hero = 0; call("c47menu_sw_test", 1); kill(g); rec.run(frames=10)
        opened = (call("c47menu_sw") & 0xff) == 1; w0 = time.time()
        while opened and time.time() - w0 < 20 and (call("c47menu_sw") & 0xff) == 1: rec.run(wall=0.5)
        info["Second Wind: window opened, time scale low"] = (opened, rec.phase["smin"])
        checks["coverage: the Second Wind window opened"] = opened
        rec.begin("death camera", "judged", "death")
        i0 = len(rec.lines); n_death = rec.n; w0 = time.time(); over = False
        OVER = ("terminatelevel", "_laptop", "gameover")
        while time.time() - w0 < 12:
            rec.run(wall=0.5)
            if not over and any(k in l.lower() for _, l in rec.lines[i0:] for k in OVER):
                over = True; rec.begin("game-over screen (the mission is over)", "info", "over")
        # the game logs a scene change synchronously (WM_COPYDATA) in the frame it happens: a drop sampled at or after
        # such a line belongs to the game-over screen, even inside the half second before the phase switched
        for d in rec.drops:
            if d["group"] == "death" and any(n_death <= n <= d["n"] and any(k in l.lower() for k in OVER) for n, l in rec.lines):
                d["kind"] = "info"; d["phase"] += " (game-over push)"
        try: hp = struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
        except Exception: hp = None
        info["death: 47's health at the end, game-over screen reached"] = (hp, over)
        ran = True
    except Exception:
        traceback.print_exc()
    finally:
        g.close()

    # ---- report
    print()
    print("%-48s %-8s %6s %9s %9s %7s %11s %5s %7s %7s %4s" % ("phase", "kind", "frames", "clock in", "clock out",
          "game s", "scale", "backs", "most bk", "max fwd", ">1s"))
    for p in rec.phases:
        if not p["frames"]: continue
        print("%-48s %-8s %6d %9.2f %9.2f %7.2f %5.2f-%-5.2f %5d %7.3f %7.3f %4d" % (p["name"][:48], p["kind"], p["frames"],
              p["first"], p["end"], p["adv"], p["smin"], p["smax"], p["back"], p["most_back"], p["fwd"], p["fwd_big"]))
    print()
    if rec.drops:
        print("clock drops of more than %.1f s:" % DROP_S)
        for d in rec.drops:
            print("  %-8s %-44s frame %6d  %.3f -> %.3f (back %.3f s), time scale %.2f, %.0f s into the run" % (
                d["kind"], d["phase"][:44], d["n"], d["before"], d["after"], d["before"] - d["after"], d["scale"], d["wall"]))
            for l in rec.scene_lines(d["n"] - 90, d["n"] + 10)[-6:]: print("           log: %s" % l)
    else:
        print("no clock drop of more than %.1f s in any phase" % DROP_S)
    judged = [p for p in rec.phases if p["kind"] == "judged" and p["frames"]]
    info["npc_collide resets in judged phases: steps back / steps forward > 1 s"] = (
        sum(p["back"] for p in judged), sum(p["fwd_big"] for p in judged))
    for k, v in info.items(): print("%-72s %s" % (k, v))
    print()
    checks["ran to the end"] = ran
    checks["normal play: no drop > 0.5 s (judged phases)"] = not [d for d in rec.drops if d["kind"] == "judged"]
    checks["control F9: a drop > 0.5 s"] = any(d["group"] == "f9" for d in rec.drops)
    checks["control F11 F11: a drop > 0.5 s"] = any(d["group"] in ("restart", "start2") for d in rec.drops)
    for k, v in checks.items(): print("%-72s %s" % (k, "ok" if v else "FAIL"))
    print("run took %.0f s" % (time.time() - rec.t0))
    ok = all(checks.values()) and len(checks) >= 13
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
