# a3-fix2 - the certain items from account 3's open lists (2026-12-24)

Branch a3-fix2 from swarm-next 1de3c24a. Items from the coordinator's list 9 (a3-hunt, a3-ini and a3-levels notes).
**No game was run.** build_plugins.py rc 0, lint_plugins clean, test_features_help PASS (167 switches).

## Changed

| Commit | Item | What changed | Test |
|---|---|---|---|
| 68df7b44 | gate_lines and no_swat_radio had no features.ini line (always on, the installer could not show them) | Lines added (= yes, what the build does today: build_mod on() reads a missing switch as on) with notes, plus installer labels | test_features_help PASS |
| 585aa438 | pad LB / RB without the QI_SLOT check (pad_game.rs) | LB / RB item steps wait while a quick key's pick is under way, as the mouse wheel does (window.rs) | not run yet: test_pad_mission with a quick key held (new case) |
| 812b1c53 | badass KILL_MS wall clock | The 3 s hit-to-kill window runs on game time (the clock sus_now / jump.rs read). Slow-mo no longer shortens it; a clock that goes back (a load) drops the record. **Unproven:** whether that clock stands still in the Esc menu / laptop. If it runs on there, the pause case is as before (no worse) | not run yet: test_badass_rating with a hit, Esc 4 s, then the death (new case) |
| c486f5d6 | c47turn F4: steady-turn FROZEN across loads | New `hero_gen(hero)`: bumps on a different player object or the game clock going back > 0.5 s (a load / restart, also when the new 47 is at the old address). head_fix (every frame, player only, before the stub reads FROZEN) clears FROZEN when it changes, so the stub takes the new 47's own feet-box centre | not run yet: test_steady_turn, F9 load while standing |
| 981bfdb9 | c47turn F3: FootStance state across loads (FootStance off by default) | stance() forgets HOLD / STEPS / STILL_T on a new hero_gen, and when a held foot is more than 80 cm (horizontal) from his position | not run yet: test_foot_stance, F9 load while standing |
| f8605b8a | Rating at the same address after a load (a3-hunt rating #1) | rt_draw re-runs its new-47 path when the game clock goes back by more than 0.5 s (a load / restart starts the new copy's clock again), so a new 47 at the old address is seen too. Not load_running(): that is also true during checkpoint restore phases and for a pending save load while the OLD 47 is still there, and a reset on its falling edge would read the objective baseline after the checkpoint's replayed kills. A clock reading of 0 (unreadable) is ignored, here and in c47turn's hero_gen. **Unproven:** that the clock starts again on every load (if it does not, nothing changes) | not run yet: test_rating_load_rider with two loads of the same level; test_checkpoint* for the baseline |

## Checked, not changed
- **C1_2 LimoDriver stays a rating target.** The mission data counts him: the engine's bodyguard counter starts at 8
  and drops on the death of BlueLotusMember#bg0/#bg1, BlueLotusMemberCarGuard, **LimoDriver** and
  BlueLotusMember#SE1..#SE4; the exit box needs the negotiator plus all 8 (re-objectives.md:130, rating.md:138). So the
  game itself requires his death and he is a target. The owner's "sedate the driver (not a target)" (FIXES:3049) reads
  like a way to get his clothes, not a rating rule. Question for the owner: should a sedated (not dead) driver still
  let the mission end? Today it cannot (counter).
