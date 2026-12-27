# a3-huntcheck: no level-script patch dropped silently (2026-12-24)

## What was found
- **No anchor misses today.** On the 13 clean levels (J:/GameDev/C47's FRESH, read only), every script patcher
  build_mod calls changes every script it is meant to change: with every script feature on, and again with this
  checkout's mod/features.ini. That includes rr_hunt_ai's 8 pathfinder anchors in all 13 Guard.sdl and its 4 extra C4_1
  scripts (C4_1_ColumbianGuard + the 3 order scripts).
- Levels where a patcher is called and changes nothing are all because the file is not there or has nothing to patch,
  checked one by one:
  - rr_witness_report: only C1_1 C1_2 C1_3 C1_4 C2_1 C3_1 C5_1 have a Neutral.sdl (anchor found once in each).
  - rr_small_talk / rr_enforcers_all / rr_alert_levels: not C0_1 (no guard voice set for C0).
  - rr_dog_lines: GuardDog.sdl is only in C2_1 and C2_2.
  - rr_disarm: C5_2's personel01.sdl has no PullWeapon of its own (C0_1's has one, and gets the gate).
  - the level-specific ones (C1_4, C4_1, C5_1, ...) all apply on their level.
- Patchers that can drop silently (return None / {} / the same text on a missing anchor): rr_hunt_ai, rr_recognize,
  rr_jungle_hostile, rr_close_hunt, rr_jungle_radio, rr_pair_death, rr_dodge, rr_witness_report, rr_voice,
  rr_hear_bark (returns the text unchanged), rr_free_speech (no DialogRun = 0 changes), rr_small_talk (no voice),
  rr_guard_chat / rr_poison_cut.patch_guards / rr_enforcers_all / rr_alert_levels (no small talk hooks). The others
  assert or raise (loud already) - now covered the same way anyway.

## What changed
- `7edf8f2b` tools/build_mod.py (call sites only, no patcher edited): every script patcher's result in patch_level goes
  through `got(out, key, label, want=None)`: swap.update as before; its note only when a script really changed; on a
  level it is meant for, a script left as it was gives the note `NOT APPLIED <key> (<files>)` and a build log line
  `<level>: script patch <key> changed nothing in <files> - an anchor not found?`. The table `SCRIPT_PATCHES`
  (patcher -> level -> files) sits above patch_level, measured on the clean levels. rr_free_speech uses its own TARGETS
  (want=, so the size-limit and tzun_warnings cases stay right). `SCRIPT_CHANGED` records what changed (for the test).
- `edc2336d` tools/tests/test_patch_anchors.py: static, ~30 s. Runs build_mod.patch_level itself (real call sites,
  order, gates, stacking) on the 13 clean levels, non-script steps off or stubbed, two passes (all script features on;
  features.ini). FAIL on any NOT APPLIED note, a listed patcher not called (pass 1), a changed file not in the table, or
  an rr_* import in the script part that does not go through got(). `--stock` / MUTATE const STOCK: C0_1's Guard.sdl
  copy with one hunt AI pathfinder anchor broken -> `NOT APPLIED rr_hunt_ai (guard.sdl)` -> FAIL.
  `C47_DATA_ROOT=J:/GameDev/C47` for a worktree without game data. `--table` prints what each patcher changed.
- Results: normal PASS (13 levels x 2 passes); --stock FAIL (exit 1, the hunt AI drop in both passes); py_compile OK;
  lint_tests.py: 1 ok, 0 findings.

## Not covered / open
- **rr_enforcers** (disguise_enforcers, C1_4): left out entirely (not read, call site in build_mod untouched, switch
  off in the test). So: its own anchors are not checked, and the C1_4 stack the test builds lacks its edits - if it
  changes a line a later C1_4 patcher anchors on, only a real build's log would show it (as NOT APPLIED for that later
  patcher). Worth adding its row to SCRIPT_PATCHES + a got() call once its owner is done.
- rr_talk_anims has no expectation (no anchors; it rewrites the RRSAY lines the others added).
- Non-script level patches (models, sounds, armory, water, lv-object edits) are not part of this; they were switched off.
- The hand-made-level path (from_handmade=True: restored fresh sources) is not exercised; build_mod.main builds every
  mission from FRESH, so it is not used today.
- Whether the patched scripts compile and behave is for the headless tests (the game compiles them at level load).
- A Steam / other game version: its scripts may differ; then the player's install log now shows NOT APPLIED lines
  instead of nothing (no failure). Not tried.
- Not run: a full build_mod.py build, run_all, mutate.py (no game runs today). run_all does not know the new test yet.
