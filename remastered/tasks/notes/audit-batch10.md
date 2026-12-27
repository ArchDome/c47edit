# Test audit, batch 10: `test_run_background.py` .. `test_saves_ragdoll.py` (30 tests)

Claude, 2026-12-21, branch audit10, **game-free**: every row is checked against the plugin sources (lessons 1-34 of
`test-audit-antigravity.md`) and is "ready to prove" (`python tests/mutate.py <test>`), not proven. No game was run.
"new" = a module switch added so the sabotage can reach it; the normal run is unchanged (every new switch defaults to
what the test did before, and limits are untouched).

## The saves toolbox (read this first: 28 of the 30 are saves tests)

- `feature_off saves` = `[Saves] Enabled=0` (saves.rs:146): SV_ON stays 0, so sv_key / sv_tick / sv_swap return at once.
  F6 opens nothing. **F5 / F9 still work through checkpoint.rs's old route** (lesson 6), but that route writes no
  `*_99.sav` and never bumps the saves.rs load counter (`c47menu_sv_dbg >> 8`), so every test that waits with
  `al.wait_load` / `t14.wait_load` goes red at "load done" (slow: up to 240 s). The plugin stays loaded, so all
  `plugin_call`s work (no_plugin would crash in every one of these tests: they all call exports).
- `const SV_SKIP N` (new in most tests, as test_saves_c5_1_load already had): `c47menu_sv_skip(N)` before the load, so
  one restore step is left out. Bits read in saves.rs sv_place_living and checkpoint.rs:
  1 place the living, 2 states + members, 4 doors, 8 world items, 16 scene values (RR_St* stats), 64 checkpoint step 2
  (ck_ammo + body correction), 128 47's items (ck_items), 256 47's placement, 512 the old re-kill (no SleepForEver).
  **Bit 32 does NOT skip the re-kills**: the doc comment (saves.rs:582-584) says "47 place + kills + items", but in
  checkpoint.rs the kill loop runs after the `sk & 32 == 0` block (only 47's place / dress / items are skipped).
  lc_restore (saves.rs:663), held_restore (saves.rs:1010) and the pending-walk restore (pw_*) have no bit.
- Finer ini keys read in sv_init (saves.rs:145-159): Members, TimeRebase, ExactStates, IntMembers, InputLock,
  SavesRagdollPose, QuitLevelRestart. A test that calls `c47menu_rg_set` / `c47menu_lk_set` itself beats the ini key
  (lesson 11).
- `ASI = tc.ASI` is `mod/assets/plugins/c47menu.asi` (shared): headless copies it to `headless_runs/mut_*` for an ini
  sabotage. The plugin_copy() tests (c1_4, load_hush, load_theme, sa_circle) are private: edited in place.

## Table

| Test | Verdict judges | MUTATE now | Result |
|---|---|---|---|
| run_background | frames/s while unfocused 12..40, focus count 0 | ini c47gfx [Window] RunInBackground=0; no_plugin c47gfx | ready (new). focus.rs:306 read before install_system patches the wait; no_plugin times out in step(3) and returns before any plugin_call |
| sa_circle | circle draw counter grows at start / 9.5 s / after SA lost / 8 s later | ini [Menu] RatingCircle=0 | **partial** (new): lib.rs:481 / rating.rs:326, red at "1 drawn". The fix (auto-hide removed) has no switch. Its --stock copies MAIN's plugin, which has the fix now: --stock proves nothing |
| saves | F6 screen, save file + thumbnail, load restores, limits | feature_off saves | ready (new): F6 opens nothing |
| saves_alert | A / B alert states back, >= 2 states restored, calm stay calm | const SV_SKIP=2 (new); feature_off saves | ready (new) |
| saves_all_levels | per level: saved, load done, 47 / dead / living as saved, no stuck dialog | feature_off saves | ready (new), slow (all 12 levels, each waits out the F5 retries + 240 s). mutate.py can't pass --levels |
| saves_ammo | every gun's reserve as saved, fires after the load | const SV_SKIP=64 (new) | ready (new): step 2 returns before ck_ammo; the saves.rs load still completes |
| saves_bodies | 2 loads: bodies dead, finite, within 1 m | feature_off saves | **partial / setup only** (new): the fix (body placed before the re-kill) has no switch and no SV_SKIP bit removes the re-kills. **Leak fixed**: left its quicksave in the shared C47Saves |
| saves_c1_4 | Lei Ling's rollback (state, ints, Madam's ints), kill + load lives | ini [Saves] Members=0; feature_off saves | ready (new). plugin_copy() is private, the ini edit reaches it |
| saves_c1_4_flags | LevelControl flags put back, PoisonFood enabled | feature_off saves | **partial / setup only** (new): lc_restore has no switch / bit |
| saves_c1_4_staff | staff keep away from the door after a load | feature_off saves | **partial / setup only** (new): pw restore has no switch; "keeps away" also passes when they walked there without a load (by design) |
| saves_c5_1_load | C5_1 started, 47 at the save after F9 + respawn | (existing) const LEVEL="C1_1"; const SV_SKIP=256 | ok. LEVEL only proves the "C5_1 started" guard bites (set-up, lesson 12); SV_SKIP 256 is the real feature-off |
| saves_dead | dead: flag, SleepForEver, within 1 m, not animating; hand as saved | const STOCK=True (module STOCK existed, no MUTATE) | ready (dead part): STOCK = sv_skip 512, no SleepForEver. The hand part has no switch |
| saves_doors | door 1 open, door 2 locked, door 0 as it was, plugin counters | const SV_SKIP=4 (new); feature_off saves | ready (new) |
| saves_drag | bodies draggable after the load, still, dead + asleep | const RAGDOLL_POSE=0 (new); const SV_SKIP=512 (new) | ready (new). The test calls `c47menu_rg_set(1)` itself, so ini SavesRagdollPose=0 is beaten (lesson 11); RAGDOLL_POSE is that call's argument. 0 = Die pose: 47 grabs, the body does not move |
| saves_f9_dying | 47 back at the saved spot when he dies with F9 | ini [Menu] CheckpointLoadKey=0 | **partial / setup only** (new): the death-route fix (CK_QL_DEATH) has no switch; feature_off saves would stay green (checkpoint.rs F5/F9 on the same restart route, lesson 6). **Leak fixed**: not RUN_ALONE and its quicksave stayed in the shared C47Saves: now RUN_ALONE + cleared before / after each case |
| saves_f9_early | MSG_LOAD_NOT_YET at the menu / laptop / pause, F9 then loads | feature_off saves | ready (new): the messages are saves.rs only |
| saves_falling | falling flag, F5 refused mid-air, stairs never "falling" | feature_off saves | ready (new): sv_fall_tick never runs. The refusal has no switch of its own |
| saves_giveall_uzi | inventory / world items as saved, hand empty, bodies back | const SV_SKIP=8; const SV_SKIP=128 (new) | ready (new). Module-level script (no main). **Leak fixed**: left its quicksave in the shared C47Saves |
| saves_held | the saved item in hand at +3 / +8 s, 3 rounds | feature_off saves | **partial / setup only** (new): held_restore has no switch / bit |
| saves_input_lock | lock on within 3 s, input swallowed, Alt passes, W re-sent, F5 after | ini [Saves] InputLock=0 | ready (new): saves.rs:158 -> LK_ON (the test calls lk_set only under --lock-off) |
| saves_item_menu | menu lists the same items as fresh, click takes the Hardballer | feature_off saves | **partial / setup only** (new). It compares with the FRESH loadout, so a load that gives no items back (SV_SKIP 128) still passes: a harness (bar_row) check more than a saves one |
| saves_items | R93 / Hardballer where they were, silent re-drop, counters | const SV_SKIP=8 (new); feature_off saves | ready (new). no_plugin would crash (Bin(ASI) + modules()["c47menu.asi"]) |
| saves_load_hush | DirectSound hook in, buffers muted under the curtain, unmuted after | ini [Menu] LoadScreen=0 | ready (new): dsmute.rs:137/:234 need LS_ON. sound=True, but the private c47menu shadows the install's (shadowed_scripts), so the ini reaches it. **Leak fixed**: not RUN_ALONE, quicksave left in the shared C47Saves |
| saves_load_theme | curtain, muted gain, theme stream + fade, art, turntable, red bar | ini [Menu] LoadScreen=0 | ready (new), **3 verdicts vacuous**: the game starts without sound=True (no OpenAL, gain 0xffff), so "muted", "sound back" and "fade in" pass by their `gain0 == 0xffff or` branch though the docstring says sound on. Left for the owner (changing it changes the normal run). **Leak fixed** as load_hush |
| saves_many_items | 26 items given back, nothing missing / doubled, knife in hand | const SV_SKIP=128 (new) | ready (new). Module-level script. **Leak fixed**: quicksave left in the shared C47Saves |
| saves_members | markers back, members restored, script time rebased, calm stay calm | ini [Saves] Members=0; TimeRebase=0 | ready (new): saves.rs:152 / :153 |
| saves_menu_stats | save over the pause menu holds the stats, the load brings them back | const SV_SKIP=16 (new); feature_off saves | **partial** (new): scene values skipped -> "brings the stats back" red; the fix itself (mission db over the menu, sv_db_used) has no switch. **Leak fixed**: its save stayed in the shared C47Saves |
| saves_no_dialog_save | F5 refused in a dialog / cut sequence, saves after | feature_off saves | **partial** (new): scene_busy (saves.rs:424) has no switch. **Leak fixed**: quicksaves left in the shared C47Saves |
| saves_poison_dinner | whole-gamestate: 47, suit, soup, states, places, then the poison cut | const SV_SKIP=2 (new); feature_off saves | ready (new). Shared write known: the soup copy over the TEST install's C1_4.zip, put back in finally, RUN_ALONE (as laptop_mercers: left as is; --keep-copy leaves it there) |
| saves_ragdoll | ragdoll pose kept through F5 / F9 (case basic by default) | const STOCK=True (new module STOCK) | ready (new): STOCK = rg_set(0). ini SavesRagdollPose=0 is beaten by the test's own rg_set(1) |

**Counts: 21 ready, 9 partial (set-up only or core without a switch), 0 no switch. 8 leaks fixed. 0 judge nothing;
1 test with vacuous verdicts (load_theme's 3 gain checks), 1 that can't see its feature fail (item_menu).**

Ready: run_background, saves, alert, all_levels, ammo, c1_4, c5_1_load, dead, doors, drag, f9_early, falling,
giveall_uzi, input_lock, items, load_hush, load_theme, many_items, members, poison_dinner, ragdoll (21; c5_1_load
already had its MUTATE, the other 20 are newly declared).
Partial: sa_circle, bodies, c1_4_flags, c1_4_staff, f9_dying, held, item_menu, menu_stats, no_dialog_save (9; plus
dead's hand part).

Leaks fixed (all: save files in the shared TEST install's C47Saves): giveall_uzi, many_items, bodies, menu_stats,
no_dialog_save (no clean-up after the run); f9_dying, load_hush, load_theme (not RUN_ALONE either: they wrote the shared
folder while other saves tests could run; now RUN_ALONE + cleared before and after). Every saves test still empties
the shared C47Saves (lesson 7: never two at once, RUN_ALONE).

## Proving notes

- RUN_ALONE all of them, one at a time (shared C47Saves). The feature_off-saves runs each take the full wait_load
  timeout (~4 min) before going red; all_levels under feature_off runs all 12 levels (~1 h).
- **Sabotage-only shared write**: with saves off, checkpoint.rs's F5 writes `<game>\c47_checkpoint.bin` (ck_path: next
  to Hitman.exe, i.e. the shared TEST install) and nothing removes it. Harmless to other tests that use saves.rs, but
  delete it after a feature_off saves mutate run.

## Lessons (batch 10)

(35) For the saves tests, `c47menu_sv_skip(N)` is the precise feature-off: one restore step left out. Lift it to a
module `SV_SKIP = 0` + `if SV_SKIP: call("c47menu_sv_skip", SV_SKIP)` before the load (test_saves_c5_1_load's pattern).
Check the bit in the code, not the doc comment (bit 32 does not skip the re-kills).
(36) `feature_off saves` on an F5 / F9 test only proves the set-up: checkpoint.rs answers the keys, and the test goes red
at "load done" because it counts saves.rs loads. Where it would count a checkpoint load as done (f9_dying: "47 back"),
it stays green: use CheckpointLoadKey=0 there.
(37) A test that compares the state after a load with the FRESH level (item_menu) can't see the load failing to restore
it. Ask "what would a load that restores nothing look like?" before agreeing a check judges the load.
(38) A gain / sound check with an "or no device" escape (`gain0 == 0xffff or ...`) passes by that branch when the game
starts without sound=True: read the Game(...) call, not the docstring.
(39) Tests that write the shared C47Saves must be RUN_ALONE AND clear it in `finally` - a missing clean-up was the
most common leak here (5 tests), and 3 more were not RUN_ALONE at all.

## Possible plugin bugs

None in game behaviour. One doc mismatch: saves.rs:582-584 says SV_SKIP bit 32 leaves out "the replay's 47 place +
kills + items"; checkpoint.rs (~line 1156-1170) skips only 47's place / dress / items with it, the re-kill loop always
runs. Not touched (saves.rs is being changed on another branch).
