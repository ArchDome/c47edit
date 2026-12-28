# Review of join-11d ab4d8195 against 11c 508624cc (A3, 12-28 05:40)

Scope: `git diff 508624cc...ab4d8195 -- plugins tools/build_mod.py`. Read only: nothing was built, run or edited.
Three readers, one per part:
1. A2's rule 9 work (24b652a2, merged in 66a169a22);
2. the join clashes;
3. a crash hunt in the newer pages.

Every finding was then checked against the code by a second reader who did not find it. The route for C1 was found by
that second reader, so A3 checked it a third time against the code.
Verdicts: CONFIRMED = the code shows it; PLAUSIBLE = holds in the code, but the route is not fully traced; REFUTED = not real.

## Crashes and save damage

### C1. Economy reads credits on an empty campaign record: PLAUSIBLE crash
- **Where:** economy.rs:95-100 `record()` always calls the profile record's vf 8 (credits). campaign.rs:590-609
  `record_full` calls vf 8 only when vf 0xc (level) is non-zero, because "on an empty list vf 8 goes through
  vf 0x18 -> vf 0x24 = the list's node + 4 with no check". economy.rs has no such guard.
- **Route (the second reader's, checked by A3):** rating.rs:34 `TAG` is written only at :120, after the first tag scan.
  rt_level_frame (:131-137) resets TAG_TRY, TAG_SCANS, NORATE and TGT for a new 47, but not TAG. The scan waits
  until game time is over 0.5 s (:106). Until then rt_draw passes the previous mission's TAG to ec_frame (rating.rs:378).
  In ec_frame (economy.rs:563-567), row_of(old tag) matches, `NOW.0 != hero`, and record(nv, 0) runs vf 8 on the
  new record.
- **How a player gets there:** turn on [Economy] and Rating, then play a mission (e.g. C1_1). Back to the title, then
  a new campaign on the campaign page (or a stock New Game). The training's first frames run vf 8 on a record with no
  level list.
- **How sure:** the crash rests on the engine note at campaign.rs:592-593, which nobody has disassembled again.
  The crash hunt's first route was safe: a fresh record goes to C0_1, which is not in TAGS, and a level entry is
  written before C1_1.
- **Side effect, possible, untested:** the same stale TAG can start NOW for the wrong mission. If the record's
  id != IDS[i], NOW.1 stays -1, and since NOW.0 == hero no later frame starts it again, so that mission would have no
  bill. stats.rs st_frame also gets the old TAG in those 0.5 s.
- **Fix:** copy record_full's level-count guard into record(), and clear TAG when the hero changes (rt_level_frame).

No save damage found. A save made while the news is passing from man to man stores who has heard and who knows,
correctly; nothing half-saved or stale comes back.

## Wrong behaviour (no crash)

### R1. A second W has no walk-away gate: CONFIRMED (manhunt path)
- **Where:** the walk-away state `off` is reset only by the Wary and Fetch orders (stages.rs:455, :457) or when the
  whole row is cleared (:208, :649, :653, :679-680).
- **Why:** in a W -> 3 -> 4 -> 5 -> W chain nothing resets it. Stage 3/4 sights stop at st_hold; stage 5 sights stop
  at suspicion.rs:487/:493. The second W comes from tick (stg_pure.rs:356) with no order. A gun drawn in the first W
  leaves the second W with no gate, which is the very case rule 9 item 3 was meant to cure.
- **Other routes, PLAUSIBLE, not fully traced:** trespass 3/4/5 -> W (stg_pure.rs:573) and escort_after_load (:596).
- **How a player gets there:** a manhunt with 47 in the suit; a guard goes W; 47 draws, the guard challenges and fires;
  47 hides for 45 s, then walks away in that guard's sight and is challenged at once.
- **Fix:** reset `off` wherever the stage turns into W (after_step sees it), not only in order().
- **Test:** this is the case for the 11d walk_off setup; add "fight, then W again" to it.

### R2. Each F5/F9 moves the news one hop with no wait: CONFIRMED, documented choice
- **Where:** news_after_load sets every man who has heard to `now - pass` (manhunt.rs:496/498, stg_pure.rs:456). The
  news step runs in the same tick as the reload (manhunt.rs:142, :502).
- **Effect:** after F9 everyone who has heard tells his neighbours at once, 8/5/3 s early per hop. Easy and Mom have
  unlimited saves. This goes against rule 8 if the hop wait is meant to hold over loads.

### R3. After F9 the target's body can no longer spread the news: CONFIRMED, old code that rule 9 makes matter more
- **Where:** the body is set only in the before-manhunt branch (manhunt.rs:447) and from RR_StBodyLast after a load
  (:499-500). rr_stats.py:55-56 overwrites RR_StBodyLast whenever another body is examined.
- **Effect:** after F9 in that level copy, nobody can learn the news from the target's body again.

### R4. The "saves on another difficulty" hint is lost on the failed-mission laptop: CONFIRMED, narrow
- **Where:** saves.rs:606 say_no_save uses level_print(nv). On the failed-mission laptop the mission has been popped
  (comment at :938), so F9 (death_keys.rs:24) lists the laptop's print. A dead 47 still over the mission is fine,
  because saves.rs:2063 stores level_print as SV_DEATH_LEVEL.
- **How a player gets there:** saves on Normal only, play on Easy, die, reach the laptop page, press F9. He sees the
  plain "No save to load".

### R5. Footstep-turn slots from the last level are never swept: PLAUSIBLE, low odds, no crash
- **Where:** footstep_turn.rs:246-258. moved() frees a slot as soon as anyone at that address runs a frame (:337-346),
  so only a few stale slots remain.
- **Effect:** filling all 16 needs about 16 turners within 4-5 s; then a hop or a footstep turn is missing.

## Checked and clean

### Join clashes
- **Merges:** all 22 first-parent merges, by `git show --remerge-diff`. 19 equal git's automatic merge.
- **Hand-resolved merges, every part read, correct:**
  - 2df97c249 saves.rs sv_list: old-print-fix's loop is kept, plus r12-follow's `other` mask;
  - 5175b6065 window.rs: input-path numbers renumbered, fg_msg at sp(42), no number used twice;
  - 73721b670 checkpoint.rs: the axe side's old template_of header dropped, which is right; witems_restore adapted;
    both [Axe] and rr_shadow kept in build_mod.py.
- **Files touched by two or more parts (12), all fine:** build_mod.py (6 parts), saves.rs (4), lib.rs (4),
  overlay.rs (3), checkpoint.rs (3), and window, sv_pure, paper_record, economy, death, courses and bomb_save (2 each).
- **Registration:** every module declared once and every init called once, in order. No hook or vtable slot is
  installed twice, and no export, fn or static is duplicated.
- **Switches:** every new one is in features.ini as `no`. The only missing key, `load_theme`, was already missing at
  the base.
- **Reset lists:** they hold both sides' new state (rl_reset, the new-playthrough list, sv_menu_undo), and every
  restart start has rs_mark.
- **Other:** no branch still books the live difficulty after sv_book_difficulty; the save-header flag bits 16-22 don't
  collide; rule9-fix's renames left no old callers.

### Rule 9
- **Level change, restart, death and respawn:** each makes a new level copy, which clears the manhunt state and the
  stage rows.
- **Pointers:** old addresses are only compared, never used, before they are cleared.
- **Difficulty:** Mom plays as Easy (8 s), and nothing is unset on any difficulty.
- **Old saves:** without the news data only the men on the errand have heard, and stale alert numbers go back to 0.
- **Escort F9:** a missing record makes the guard go W at 0.5 s, which is the safe side.

### Crash hunt (wall_six class: a raw call relying on another page's set-up)
- **Pages read:** paper_gdi after 11e43608, paper, paper_record, press_photo, hideout_wall, chal_page, chal_rest,
  payout, campaign, mode_page, title_draw, stats_page, saves, saves_menu, sv_pure, and the checkpoint.rs main-menu route.
- **Cases covered:** entry from the main menu with no profile, a menu load, alt-tab, and a second load. Every lazy GDI
  and GL table is filled or checked on the path that uses it.
- **hideout_flow.rs:127-136 clear_override: REFUTED.** st is the session-long global store (msg mgr vf 0x2c), msg_mgr
  is checked (checkpoint.rs:554), and it is called only from am_load on the game thread. Checking the vtable there
  would be hardening only.
