# a3-f9proof: does the game clock go back inside one mission? (2026-12-24)

Newest first.

## 2026-12-24: test written, NOT RUN yet (no game runs today)

### The question
rating.rs `rt_draw` (`gt + 0.5 < RT_LAST_T`), c47turn `hero_gen` (`t + 0.5 < HG_T`) and npc_collide.rs (`now < last ||
now - last > 1000` ms) all read the engine's game clock (System.GetTime: the f64 at sysinterface + 0x37c5) and treat a
step back as "a load / a new 47". saves.rs (comment above `SV_TOFS`) says a fresh level starts that clock again, so a load
or a restart drops it. If anything in normal play also drops it, those three misfire: rating forgets LAST_HERO /
LEVEL_HERO, hero_gen bumps the generation (the steady-turn freeze and held feet drop themselves), npc_collide forgets
every held guard.

### What the test does
`tools/tests/test_game_clock.py` (one game, C1_1 by the real route, c47menu private copy with Rating=1 and
SecondWind on, lockstep). It reads the clock and the time scale (sysinterface + 0x398d) after every frame and keeps
every step back with its phase, size, time scale and the scene log lines around it.

| phase | kind | why it is tried |
|---|---|---|
| menu route + briefing laptop | info | baseline only |
| mission start (laptop powered) | allowed | a fresh level: a reset here is expected |
| intro cut sequence to its end | judged | C1_1's negotiators wait for its CutSequence_End: an intro cutscene at level start, and its end is a scripted camera / scene change |
| plain play | judged | baseline |
| Esc pause hub open / closed | judged | the hub is a menu state over the mission |
| bullet time on / off | judged | F (c47menu passes it as the engine's SlowMotion, scale 0.1); falls back to Scroll Lock, then to the plugin's slowmo test hook (same float) |
| fast forward held / released | judged | middle mouse, scale 4 |
| F5 quick save + 3 s | judged | a save with no load |
| F9 load | CONTROL | must drop: the restart starts the level clock again |
| F11 F11 quick restart (+ the start after it) | CONTROL | must drop |
| restarted intro, Esc pressed while it runs | judged | skipping a cutscene (only if the sequence is not MustFinish) |
| Second Wind window | judged | the plugin's slow-mo after a "gunshot" death (test hook c47menu_sw_test 1 + the death_wait kill) |
| death camera | judged | until the game-over screen is pushed |
| game-over screen | info | the mission is over (a drop sampled at or after the game-over scene line counts here) |

Coverage checks make sure each case really happened (sequence frames counted while watched, hub drawn, scale <= 0.15 /
>= 3.5, quick save written, F9 load finished, the level pushed again by the restart, the skip stopped a running
sequence with the clock running on, the Second Wind window opened). A coverage FAIL means "not tested", not "drops".

MUTATE proofs (`python tools/tests/mutate.py game_clock`, each one a full game run):
- env `C47_GCLOCK_MUTATE=judge_loads`: the controls are judged like normal play: their drops must turn it red.
- const `DROP_S=1000`: the detector is blind: the controls show no drop: red.
- ini `QuickRestartKey=0`: no restart: the F11 control shows no drop: red (this run waits out 150 s for the push).

### How to run it (in a slot)
The worktree has no build yet: `python tools/worktree_setup.py` first (or copy the one file into any checkout that has
its test install and plugins built; it only uses existing plugin exports). Then:

    cd J:\GameDev\C47-wt\a3-f9proof
    python tools/tests/run_all.py game_clock
    (or directly: python tools/tests/test_game_clock.py)

RUN_ALONE, 640x480, hidden desktop, muted (headless defaults). Expect about 5-7 min (the intro watch is capped at 90 s,
F5 retries at 60 s, the restart wait at 150 s). The last lines are the phase table, the drop list, the checks and
PASS / FAIL.

### What each outcome means
- **PASS** (no judged drop, both controls drop): the clock only goes back on a load / restart, in everything tried.
  rating.rs, hero_gen and npc_collide's clock rule are safe for these cases. Still printed: the number of tiny steps
  back and forward steps > 1 s in judged phases: npc_collide resets on ANY step back (ms) and on > 1 s forward, so a
  non-zero count there means npc_collide forgets held guards in that case (rating / hero_gen do not care below 0.5 s).
- **FAIL, a judged drop**: the table names the phase. That case makes rating.rs forget the hero (the objective
  baseline is read again), hero_gen start a new generation, npc_collide drop every hold. The fix would belong to
  their owners (not this branch): e.g. also require the hero pointer or the scene to change, or ignore drops while
  that phase's marker is up (cut sequence counter, hub, death).
- **FAIL, a control shows no drop**: the premise is wrong (the clock is NOT restarted by a load / restart, or saves.rs
  puts it back). Then the clock rule in all three never fires on a load and only the hero-pointer checks work: the
  "new 47 at the old address" case (a3-fix2) is not covered.
- **FAIL, coverage only**: that case was not exercised; the drop verdict says nothing about it. Read the info lines
  (e.g. C1_1's intro may be MustFinish: then the skip is printed as NOT covered and needs a level whose sequence can
  be skipped, e.g. C1_4's CIA agent with the skip_smith_cutscene test copy).

### Not covered (open)
- The in-mission laptop: the harness cannot open it (test_laptop_remember's docstring: posted keys do nothing, pushing
  the scene stops lockstep frames).
- Elevators (C1_4 basement / C5) and other levels' scripted scene changes: one level per run by the brief.
- The weapon wheel's slow-mo (controller only, default off) and any steady-aim slow-mo.
- The death screen's buttons (Enter = restart / load: those are loads anyway).
- Real (non-lockstep) frame timing: lockstep gives every frame the same dt; a hitch on a real PC is capped at 0.1 s per
  frame by the engine (virtual_clock's note), so it cannot make a step back, but this test does not show that.
