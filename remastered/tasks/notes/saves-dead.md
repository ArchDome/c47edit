# saves-dead session notes (newest first; branch saves-dead, then saves-drag, then saves-fix020, saves-fix020b)

## 2026-12-08 (night) - branch saves-fix020b: the 020 ship re-run (main 1fce1cb)
- **Post-load ragdoll now OFF by default** (`LAY_RAGDOLL` 0; `c47menu_ck_lay_ragdoll(3000)` turns it on). In the ship
  re-run test_saves_uzis lost the game ~5 s after the F9 load (read error 299 = the process went away) while C1_4's
  roof body GuardQ16's ragdoll fell (y 800 -> 861 -> 783 -> 706 -> 542); 47's Uzi left his hand at +2 s, the moment
  the 8 ragdolls formed (ck_laid 0 -> 8; `ck_held 1` = the Uzi was already in hand at the restore, so held_restore
  didn't move it). My own runs: 1 crash in 5 with the ragdoll on (f020-uzis2), and once the hand empty from +1 s.
  So after a load bodies are back to the Die pose: 47 grabs them but can't move them (dragging after a load waits).
  Next step for the ragdoll: why BecomeRagDoll on a load's body takes a held item (a guard's Uzi that 47 holds?)
  and falls through C1_4's roof / basement floors.
- test_saves_drag turns the ragdoll on itself (3000 ms, `--lay MS` overrides) so the drag-after-load path stays proven.
- 47 kept alive in test_saves_drag / test_saves_uzis: test_checkpoint.keep_alive(g), a daemon thread topping a living
  47 up to 150 health 20x a second (top-ups between test steps missed: 150 -> -7 in the ship re-run; a top-up to
  30000 didn't help either - 47 still died, so the engine likely clamps it). With the ragdoll off and the old top-ups:
  test_saves_uzis PASS, PASS, FAIL (47 killed between F5 and F9 - no crash), test_saves_drag PASS, PASS.
  With keep_alive (final): test_saves_uzis PASS x3 (no crash, the Uzi stayed in hand), test_saves_drag PASS x2.

## 2026-12-08 (evening) - branch saves-fix020: the playtest 020 ship's 3 failed saves tests
- **test_saves_items (R93 "in inventory AND in the world"): the test, not a duplicate.** The level's R93 copy is still
  there after the load but carries item flag 0x400 (hidden: not drawn, no pickup offer - what witems_restore's step 3
  does, the flag the level's own hidden items use; printed flags 0x4080402). The test's world() listed hidden items
  too; it now skips them and prints the R93 wrappers' flags. PASS.
- **test_saves_drag (F5 refused 5 times, f5 code 24) and test_saves_uzis (F9 ignored, health -4 / 0): 47 was killed.**
  Code 24 = 47's health <= 0 (saves.rs: no F5 / F9 while dead - unchanged since before the load-speed lane; the
  death camera change didn't block anything new). C1_4's guards kill 47 through "god 1" (test_saves_uzis already
  noted it). Both tests now keep a living 47 at 150 health in short steps, test_saves_uzis also has "invisible 1".
  F9 while dead was never a load: the death screen's respawn loads the latest save instead.
- test_saves_drag also took a different guard once (AsianBodyguardLobby3 on a balcony: 47 landed falling, the drag
  met a wall): it now uses AsianBodyguardFLobbyPatrol (an open floor) when that one lives.
- **Plugin (checkpoint.rs lay_ragdolls):** C1_4's roof bodies (RedDragonMemberGuardQ16 / Q17, y 800) bounced while
  their ragdolls settled, and in one run fell to the ground (y 60) after the checks ended. The shift back stays at
  the first check only (shifting at every check woke them each time). New: a last check 4 s after the others - a
  body more than 1 m sideways off its spot gets the Die pose there (unless 47 dragged during the checks), and the
  drop check (> 1 m down = Die pose) runs then too.
- test_saves_uzis needs tools/test-results/ (its screenshots); a worktree has none until made.

## 2026-12-08 (later) - branch saves-drag: drag a dead body after a load (owner: "can I drag a dead guard body after a load?")
- **Before (main 7557542): 47 grabs the body but it doesn't move.** test_saves_drag with `--lay 0`: the drag starts
  (47's state bit 0x200000) but the body moves 0 cm. The load's bodies are Die-pose characters with no ragdoll, and the
  drag pulls a ragdoll. Before the save the same body (a ragdoll) drags 117-197 cm.
- **Fix (checkpoint.rs `lay_ragdolls`, default on):** 3 s after the load's body step (`c47menu_ck_lay_ragdoll(ms)`,
  0 = off = the Die pose only), each re-killed body gets its ragdoll: BecomeRagDoll at its spot, no push, then every
  particle's velocity set to zero (ragdoll_pose.rs `rg_still`). Then for 6 s, once a second, a check: a body that
  dropped more than 1 m under its spot (or went non-finite) gets the Die pose back (ResurrectFromRagDoll 0xfe00bf0,
  thiscall no args; placed at its spot; Die). `c47menu_ck_laid` = ragdolls | fallen back << 8 | states << 16.
  Timed by rg_tick -> `lay_tick` -> WM_CK 14 (`WM_CK_LAY`).
- **Known limit: C1_4's basement body (AsianBodyguard_sf_strg_HallRoomCorr4, y -540).** Its post-load ragdoll always
  falls through the floor (58-128 m within 5-10 s): made in the same frame as the placement, after 0.5 s, after 3 s,
  lifted 40 cm first (`c47menu_ck_lay_lift`), or with zero velocity (its particles start 7-8 cm ABOVE the body root,
  `c47menu_rg_still_dbg`). A ragdoll made there before the save lies fine. Cause open: the floor isn't there for
  that character's ragdoll after a load (a room / collision-cell membership the 0x5a0 placement doesn't update?).
  Next step would be reading how CRagDoll picks its collision (HitmanDlc 0xfe54ab0 CalcMats and the CPS collide step).
  With the check that body is back in the Die pose: it stays, lies still and dead, but can't be dragged.
- Lobby body: the ragdoll first formed 49-190 cm from the saved spot (it falls from the death pose; 1.9 m once made
  test_saves_dead fail). So at the first check a body more than 30 cm sideways from its spot is shifted back
  (ragdoll_pose.rs `rg_shift`: every particle moved, the CPS woken; counted in `c47menu_ck_laid` << 24). Now 7-20 cm
  from the save, dragged 192-253 cm, still afterwards (< 1.3 cm over 4 s), dead, Being.SleepForEver.
- Test timeouts: the "no load" runs (3 of 11) were F5 not writing a quicksave (F9 then had nothing to load).
  test_saves_drag now checks the .sav was written and retries F5 (prints `c47menu_sv_f5`, the stage F5 reached).
  Last run: F5 first try, PASS. If F5 refusals come back in the ship, the printed stage says why.
- Results (final build): test_saves_drag PASS (drag-shift3.log), test_saves_dead PASS (dead-shift.log).

## 2026-12-08 - playtest 019: dead guards alive after a load, the phantom Uzi, the load-diff walkers

### 1. Dead guards came back "living" (F12 002: the two dead lobby guards in C1_4_PatrolBodyGuard.Patrol / C1_4_BodyGuardGuard.Guard)
- Cause: the load re-killed each saved dead character with the scripts' Die native (0xfe009c0). It sets the dead
  flag (+0x76e) and plays a death clip, but makes no ragdoll and never touches the script. A real death runs
  being.sdl Killed -> CheckBecomeRagDoll -> Dead -> SleepForEver (the playtest's own session log shows
  "SlowApproachAiming > SleepForever" at each kill). After the load the script was still in the fresh level's
  Patrol / Guard state, which kept giving the body animations and walks.
  (ragdoll_pose.rs's BecomeRagDoll re-kill only runs with SavesRagdollPose=1, off by default.)
- Fix (checkpoint.rs `lay_dead`): the re-kill stays the Die native at the placed body spot (its clip ends lying),
  then the script's path is cleared and the script goes to Being.SleepForEver. `c47menu_ck_laid` = ragdolls |
  states << 16. `c47menu_sv_skip` bit 512 = the old re-kill (the test's --stock).
- Tried and left OFF (`c47menu_ck_lay_ragdoll(1)`, step 2's `lay_ragdolls`): a ragdoll after the load
  (BecomeRagDoll, no push). In the same frame as the placement the basement body (HallRoomCorr4, y -510) fell through
  the world (33 m, then 82 m off); 0.5 s later (step 2, death clip mid-play) it still fell (17 m / 64 m) and a lobby
  body slid 2.3 m. A real ragdoll after a load needs more work (ragdoll_pose.rs's saved poses are the way in).

### 2. Phantom Uzi in 47's hand after a load (F12 002: in_hand Uzi, not in the inventory; gone 10 s later)
- Cause: saves.rs witems_restore. Step 2 (a saved world item missing: "47 takes an unmatched one of its kind and
  drops it") and step 3 (a current world item nothing saved matches: "pick it up and take it out of the inventory")
  both sent MSG_PICKUPITEM and then acted on the inventory at once. A pickup lands a moment later, so the drop /
  removal found nothing, the gun landed in 47's HAND, and ck_items_trim (1.5 s later) then removed it from the
  inventory only. (Which Uzi it was in the owner's run is not known: the session log has no item lines.)
- Fix: those items are hidden instead (item flag 0x400, as the level's own hidden items; `wi_hide`), and step 2
  makes the saved item from its template (add + drop, as before for items with no match). witems_now skips hidden
  items, so they are never saved / matched (step 3's SuperBowl exception is covered by that).
- The held item was never saved. Now: tail.spare[5] = HELD_TAG ("HL" << 16) | index + 1 into the checkpoint items
  (HELD_TAG alone = empty hands, 0 = older save: hands left alone). After the load's inventory trim (WM_SV 10)
  `held_restore` takes it out with hero vfunc 0x5c8(item ref) (0xfda42e0, ret 4) - what MSG_USEITEM ends in (ZIK
  item handler 0xfda51c0, lItems[0], lItemType != 2). With the same item in hand 0x5c8 puts it away: that is how
  empty hands are restored. `c47menu_ck_held` = 1 as saved already, 2 put away, 3 taken out, 4 not found.

- Not reproduced in a test: the pickup race itself. test_saves_dead picks up one of C1_4's loose Uzis before the save,
  but those are not level-group world items (step 3 never saw them: kept 7, hidden 0 in every run), and the guards it
  kills keep their guns. The fix is from reading the code; the test proves the hand side (below).

### 3. load_diff_091522: 18 guards 5.5-9 m from their saved spot 8 s after the load
- Not a restore failure: all 18 are walkers (patrols "Ptrl" / C1_4_PatrolBodyGuard.Patrol, the chef on DoWork, Zun
  with Tzun). 5.5-9 m in 8 s = 0.7-1.1 m/s, a walk; no standing guard is listed, so placement worked and they walked
  on (the walker fix of 2026-12-03). The report's 5 m allowance was too tight; now 10 m.

### 3b. The held item at the save now comes back in the hand
- test_saves_dead with main's plugin (before): Uzi in hand at the save -> empty hand after the load (Uzi in the
  inventory: the known open issue). With this branch: the Uzi in hand from 2 s on (`c47menu_ck_held` 3).

### Tests (2026-12-08)
- `tools/tests/test_saves_dead.py` (new, RUN_ALONE, C1_4, ~4 min): PASS. `--stock` FAIL as expected (both dead
  guards in Guard.Guard after the load, bodies drifting 61-79 cm; with the fix 0-10 cm and Being.SleepForEver).
  `--asi <main's c47menu.asi>`: FAIL "the saved item in hand" (empty hand).
- test_signatures PASS (two lines added: BecomeRagDoll for lay_ragdolls, hero vfunc 0x5c8). lint_plugins clean.
- Not run here (coordinator's ship): the other saves tests. Worth a look there: test_saves_items, test_saves_uzis,
  test_saves_giveall_uzi, test_saves_poison_dinner (witems_restore steps 2/3 changed), test_saves_bodies,
  test_saves_ragdoll (the re-kill changed).
