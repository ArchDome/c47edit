# rating session notes (newest first)

## 2026-12-02 (stage 3) - rating + statistics screen at the end of a mission

Spec: `tasks/SPEC_RATING.md` (ladder: Silent Assassin / Professional / Hitman / Butcher / Mass Murderer from penalty
points; first numbers, tune in `rt_rating`). Built as a plugin-drawn panel (GL + the overlay font; screenshot
`tools/test-results/rating_screen.png` after the test): the stock mission-status laptop page is fixed ZIK data, so a
later change could feed the same numbers there. Mechanism: death.rs `dh_terminate` already holds a FAILED end; a
mission ending WELL is now held too while `rt_screen_begin()` (rating.rs) freezes the stats; Enter / Space / E / click
(the existing dh_msg Accept) releases the stock end -> debriefing laptop. `ov_draw_pos` (overlay.rs) = ov_draw with
position, colour and size. Switch `RatingScreen=1` (c47menu.ini; needs WaitAfterDeath=1 since it rides the same hold).
Not shown in training (NoRating). Edits to shared files are small: death.rs (3 lines + a test helper), overlay.rs
(ov_draw split), lib.rs (ini read).
Test: `tests/test_rating_screen.py` PASS: a real mission can't be won headless in seconds, so the test calls the hook
with a fake LevelControl (state done) via `c47menu_rating_end_test`; the panel text/rating is judged from the
exported rating index + the screenshot. NOT yet seen in a real finished mission: playtest it (kill the target in C1_1).
Also fixed: an outfit change was counted on the first frames of a mission (no readable outfit yet).
test_death_wait passes when run directly (run_all's wrapper timed out twice with "game did not finish 120 frames" -
looks like machine load, not the change; recheck in the coordinator's ship).
Money / cleaner fees are NOT part of this stage (FIXES economy item).

## 2026-12-02 (later) - target table (commit after 0ed7ba0 + merge of main)

Data-driven: `tools/rating_targets.py` (TARGETS per level tag, NO_RATING) -> build_mod writes `[Rating] NoRating` and
`[RatingTargets] <tag>=<group-name prefixes>` into c47menu.ini; rating.rs finds the level tag from the level's own object
names (like playtest.rs) and matches each dead character's group name. Targets never cost SA and are counted separately
(k_target); everything else dead = civilians (script-classed) + guards. Custom missions / Steam need only an ini line.
Table (from the game's own objectives in Setup/locale.zip + character names from headless runs): C1_1 RedDragon_ChiefNegotiator;
C1_2 all BlueLotus* + LimoDriver ("Eliminate all Blue Lotus members"); C1_3 PoliceChief + RedDragonMember (the negotiator);
C1_4 TriadLeader (= Lee Hong); C2_2 Boris; C3_1 Frantz Fuchs; C4_3 Drug_Lord; C5_1 Scientist_Assistant (UNVERIFIED: no
character is named Kovacs). C0_1 = no rating (circle hidden). C2_1, C4_1, C4_2, C5_2: no kill objective, every kill counts.
Test: `tests/test_rating_targets.py` (target kill keeps SA, guard kill loses it, C0_1 has no circle) PASS; stats + saves tests re-run PASS.
Gotcha: tests that load the ASI from a copy need their own c47menu.ini next to it (the table lives in the ini).

## 2026-12-02 - stages 1 + 2: mission statistics + Silent Assassin circle (branch `rating`)

Switch `rating` (features.ini) / `[Menu] Rating=1`, `RatingCircle=1` (c47menu.ini). Code: `tools/rr_stats.py` (scripts),
`plugins/c47menu/src/rating.rs` (counters + circle). Tests: `tests/test_rating_stats.py`, `tests/test_rating_saves.py`
(both PASS; compile_check on all 13 levels OK).

**How the stats are kept.** Everything is a scene int `RR_St*`. saves.rs already saves/restores every scene value that
differs from the level's start, so F5/F9/autosave/respawn restore the stats with no save-format change (verified: F5,
kill, F9 -> count back).
- Scripts (rr_stats.py; Being.sdl + Guard.sdl, base scripts of every character, all 13 levels compile):
  - Being Dead state (next to the `KillPerson` send): `RR_StKCiv` (iDNACode 1), `RR_StKGrd` (2), `RR_StKTgt` (else).
  - Guard.ExamineBody: `RR_StBodies` (a guard examines a body; same body twice in a row counts once).
  - Guard.NewTarget(47) while the guard sees 47: `RR_StWit` (first time per guard = witness; member `bRRWit`),
    `RR_StSpot` (new "spotted" if no guard recognised 47 for 20 s).
  - Guard AttackTarget state entry: `RR_StAlarm` (once per 20 s).
- Plugin (rating.rs, every frame from ov_swap): `RR_StShots` (47's shots, shot.rs SHOT_HERO deltas), `RR_StDisg`
  (47's outfit changed), time = script time (`sus_now`). Deaths the script never sees (Die native / anything not through
  the Dead state) are found by polling the dead flag (+0x76e) of all track-link objects every 0.5 s, minus the dead at
  the mission copy's start, minus the script-counted kills; the remainder count as guard kills.

**Silent Assassin rule (exact):** held while ALL of: no guard / civilian / non-target killed (script kills + remainder),
no body found by a guard, no witness (no guard recognised 47), not spotted, no alarm. Shots, outfit changes and time do
not matter (silenced kills of targets are allowed). Derived from the counters on every read (not latched), so loading an
older save gives it back. Targets are NOT yet recognised - see open items.

**HUD circle:** bottom left (centre at height/14 from the corner, radius height/48), green (0.18,0.8,0.28) while SA is held,
red once lost, dark outline. It stays on screen with HUDMode=1 (auto-hide): it is tiny and tells the player something the
stock HUD never did. `RatingCircle=0` hides it (stats still count). Drawn from `ov_swap` (OpenGL, like the suspicion meter).

**Findings.**
- GSC: functions must come BEFORE the first `state` in a script (a function after `state Dead()` = parse error at that
  line and every derived script silently fails to compile -> NPCs without AI). Found with `gsc.py` compile in a game:
  `GSC(g.p).compile(name)` prints the parse errors (`compile_check.py --errors` crashed with CreateRemoteThread failed).
- The `Die` native (0xfe009c0) kills engine-side only: the script's Dead state (and so KillPerson) does not run.
- iDNACode: Man = 1 (civilian), Guard = 2, but levels set `DNA_Override` in the level data (invisible to the .sdl): the
  C1_2 door guard showed up as neither 1 nor 2 in a first run (landed in "target"). Mission targets cannot be told from
  DNA codes alone; objectives (`CreateObjective`) are data-driven in the engine.
- Headless shooting is not deterministic (the guard moves, 1-36 shots without a kill), so tests kill with Die.

**Open (next):** (a) recognise TARGETS (hero objective list / per-level name table) so target kills don't break SA and
are shown separately; (b) stage 3: post-mission rating + stats screen (spec first: tasks/SPEC_RATING.md); (c) a deterministic
test for "body found" / the F9 test of the other counters (only kills are tested through F9).

## 2026-12-02 objective-based target kills (from tasks/notes/re-objectives.md)
rating.rs `poll_objectives`: every 0.5 s poll reads the engine objective list (HitmanDlc 0x0fd23720, called twice: size, fill).
A status text differing from the first one seen = objective flipped (locale independent). A flip within ~1 s of a death =
target kill (scene int `RR_StTgt`, saved with the saves). `[RatingTargets]` is used only while the read fails (OBJ_OK false).
Fixes C5_1 and any custom mission with no table. Not yet tested headless (waiting for "ship done"). The post-mission screen
already hooks TerminateLevel and reads success (+0x144 >= 4) in death.rs `dh_terminate`. `re-objectives` not merged here:
a local modified mod/assets/dsoal/c47load.dll blocks the merge (notes read via git show).

## 2026-12-02 C5_1 / C5_2 (re-objectives sections 5-7)
- C5_1: target = the ProfAss.sdl character; table keeps `Scientist_Assistant` (name not read live; objective never completes there).
- C5_2: Scientist.sdl (Ort-Meyer) and Clone.sdl override Dead, so only the dead-flag poll sees them. New `[Rating] IgnoreKills=C5_2`
  (rating_targets.py IGNORE_KILLS): every death in that level counts as a target kill, so clones never cost SA. Owner may prefer NoRating.
- Other levels already match section 7 of re-objectives.md; C1_2 early bodyguards rely on the name list (no objective flip).
- Disguise hook 0x0fdd99d0 not adopted: the suit-hash count works and an unverified hook needs a game run. Compile only; untested headless.

## 2026-12-02 sedated, settings, weights (compile-only, nothing run in the game)
- nonlethal merged in (sedative.rs). rating.rs `rt_stats`: sedated non-target characters (`sd_each`) are taken off the guard
  kills first, then civilians, so a sedated guard is not a kill and does not break SA; a sedated target stays a target kill.
  Bodies found still counted by the guard scripts. Stats screen: new "Sedated" row (Stats.sedated). The sedated list lives
  in sedative.rs and resets with a new mission (not saved).
- Settings (options.rs, "More settings" page, column 2): "Rating stats screen" and "Silent Assassin circle", live
  (RT_SCREEN / RT_CIRCLE), written to c47menu.ini. Not seen on screen: check the page layout (16 items, 6 in column 2).
- Ladder weights / limits: c47menu.ini [Rating] keys (see SPEC_RATING.md section 3); `load_weights` in rating.rs.
- Merged main (its 129b7cc tag-scan fix kept in load_level).

### Tests to run (PC slots; RUN_ALONE; `python tools/tests/run_all.py <name>`; each also `--stock` must FAIL)
- Rating (new/changed): `rating_stats rating_saves rating_targets rating_screen`. rating_targets also covers the objective
  flip (C1_2 negotiator) and C0_1 no rating; check C5_2 IgnoreKills by hand (kill a clone: SA held, circle green).
- Touched shared code: `death_wait` (dh_terminate hold), `saves_respawn` + `saves` (scene ints), `syringe` (sedative.rs
  merge), any options-page test (new rows), `compile_check.py` (all 13 levels, rr_stats patch).
- By hand once: finish C1_1 (screen shows, Enter continues), sedate a guard with the syringe (Sedated 1, Guards 0, SA kept),
  C5_1 target check, Options -> More settings rows toggle the screen and circle.
