# ai-fix (branch ai-fix): fixes for the AI / detection / rating bug hunt (tasks/notes/bughunt-ai.md, swarm-notes)

Newest first.

## 2026-12-22: fixes (46fb19e) and what proves them
Pre-fix plugin for the `--stock` runs: J:\GameDev\C47-wt\ai-fix-prefix\c47menu.asi (built from main 3e3c4e1);
the new tests take it from C47_PREFIX_ASI.

| # | finding | real? | fix | test (fix / pre-fix / mutate) |
|---|---------|-------|-----|------|
| 1 | suspicion.rs sus_hero keeps a dead 47 | real in code, NOT reproduced: after F9 in C1_1 only one player object is left (the old dead 47 no longer lingers), pre-fix passes too | cache kept only while health > 0; a dead one re-looked up at most every 250 ms | test_suspicion_restart (C1_1, F5/F9, sight probe): PASS with fix and pre-fix = regression check only. A QuickRestart variant got no sights at all with either plugin (staging broken, dropped) |
| 2 | heard shots counted per listener, never reset | real: one Hardballer shot in C1_2 = 11 records, alert count 6, level 2 | once per shot (SHOT_HERO) in scene int RR_StShotsHeard; counted with Suspicion off too | test_alert_shots: PASS (heard 1, level 1) / FAIL (heard 6, level 2) / red under [Alert] Enabled=0 |
| 3 | rating objective / pending state not per mission; pendings vs. a load's clock; forced poll 1e6 s | real in code | reset at a new 47; objectives adopted in the load's quiet window (as the dead); expiry also when now < AT; clock put back after the forced poll | no failing-first test (needs an F9 within 1 s of a kill + an objective flip, or a menu load of a done-objective save then a new mission); regression: rating tests |
| 4 | Rating=0: target table never loaded | real: pre-fix Kovacs sedated with TargetPolicy=0 | rt_level_frame runs with Rating on or off; TGT cleared at a new 47 | test_syringe_target: PASS / FAIL (tag '', Kovacs sedated) / red under TargetPolicy=2 |
| 5 | radio units re-matched by start spot after a load | real in code; symptom NOT shown: pre-fix also found all 66 men after F5 / 120 s / F9 (its resolve may run before the replay moves them); swaps can't be seen without the new hash export | ordinals learned in a fresh copy (checkpoint::ordinal, read-only), loaded copy waits for the load's end and finds men by ordinal | test_radio_load: PASS (66 men, how 2, hash equal to the fresh copy's) / pre-fix FAIL only because it lacks the [14]/[15] exports |
| 6 | dead flag read as u32 | real in code | byte reads | covered by test_suspicion (regression) |
| 8 | [Notoriety] Max<0 panics = hang | real: pre-fix the end call never returns | Max / SusPerPoint clamped >= 0 | test_notoriety_bad_ini: PASS / FAIL (remote call timed out) |

New export slots: c47menu_radio[14] (hash of unit, man, ordinal), [15] (1 by start spots, 2 by ordinals, 0 = not yet).

Regression runs (fix): test_rating_saves, test_rating_targets, test_alert_levels, test_notoriety, test_noise_stance,
test_syringe PASS. Not run (time): test_rating_screen (stopped at 07:20), test_slowmo_meter, test_badass_rating,
test_jungle_radio. test_suspicion and test_rating_level_tag hit my
1500 s runner timeout while waiting for game slots (other sessions' games): not judged. Logs: J:\GameDev\C47-wt\ai-fix-logs.
