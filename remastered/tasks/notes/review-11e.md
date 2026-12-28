# Review of join-11e 564fc9dbf against join-11d (helper, 12-28)

Scope: join-11e's own changes. `git log --no-merges 872a2efd..join-11e ^join-11d` = 134 commits at the time of reading
(118 when the brief was written; join-11e then took in a2-epilogue-11d e4178b07, plus f274506aa and 564fc9dbf). The code
read is `git diff 96c283e77 join-11e` (96c283e77 = merge base with join-11d) for `plugins`, `tools/build_mod.py`,
`tools/rr_*.py`, `mod/features.ini`, `tools/installer`: 44 files, about 4,260 lines added. Read only: nothing was built or
edited, no game was run.
Verdicts: CONFIRMED = the code shows it; PLAUSIBLE = holds in the code, but the route is not fully traced.

What 11e brings: the one-life hotel job (one_life.rs, ol_pure.rs, ol_shuffle*.rs, rr_contract_cast.py,
rr_contract_shuffle.py; switch `one_life`, off), the quiet ending (epilogue_end*.rs, hideout_flow*.rs, rr_epilogue_case.py;
switch `epilogue`, off), bodies found once (bo_pure.rs, bodies_once.rs, rr_stats.py), Mom keeps the player's pick
(mom*.rs), the pistol whip's item-change gate (whip.rs), patrol_again (off), the script-parse fixes (heli hunt, quiet way,
laundry, accident cause, basement shift), and the installer's speech index path.

## Crashes, hangs, save damage, refused scripts

None found. Each route below was followed to its end.

### Refused scripts: checked by running the game's own parser
`tools/tests/test_script_parse_static.py` was run on this worktree (one process, `-j 1`) over all 14 levels:
- C1_1, C1_4, C3_1: 353 sets of switches, 7,211 scripts, 0 problems; all 13 planted faults found.
- The other 11 levels (C0_1, C0_1_Hideout, C1_2, C1_3, C2_1, C2_2, C4_1-3, C5_1, C5_2), with `--no-red`: 1,082 sets,
  10,914 scripts, 0 problems.

The "all on" set covers one_life (rr_contract_shuffle's patches, rr_contract_cast's three new scripts through
script_stack.py), patrol_again and the five cured scripts. rr_epilogue_case.py adds level objects only, no script.

## Wrong behaviour (no crash)

### R1. A load inside the shuffle's retry window moves the men again: PLAUSIBLE, low
- **Where:** ol_shuffle.rs:131-133 and osh_push (:68-78), commit 5b7195383.
- **Why:** OSH_PENDING (men not calm yet when the hotel was written) is kept for OSH_RETRY = 1,800 frames, which is 30 s at
  60 fps and less on a fast PC. It is tied to no level copy. After an F9 inside that window, the restored scene has
  RR_OlShReady = 1, so osh_push switches the calm men of the fresh copy into RROlApply again. That happens after
  sv_place_living has put them back: guards are set on their post, guests into their room, patrolmen start their round
  again from its first point. Nothing crashes: the values are the save's own. But the save's placement of those men is
  overridden.
- **How a player gets there:** one_life on, F5 in the first seconds of a job, F9 within about 30 s of the start.
- **Fix:** clear OSH_PENDING when a new 47 or level copy appears (hero(nv) != OSH_HERO, or am_level_seq changed), or skip
  osh_push while SV_LOADING / CK_PHASE / RS_STATE is set and for the copy a load made.

### R2. A main-menu load right after a hotel job is not counted as a load by the statistics: PLAUSIBLE, low
- **Where:** stats.rs:114 st_load asks ol_job_now() (commit a669bd9d3); one_life.rs:95-101 ol_job_here falls back to
  respawn.rs RP_ANY_MISSION (commit 3db61ef09).
- **Why:** RP_ANY_MISSION is never cleared when a level goes. On the main menu (no 47) it still names the hotel's
  LevelControl. `ok()` + the vtable compare can still pass on that freed memory, so ol_job_here says "a job". sv_load_from
  (saves.rs:973) then skips st_load, and the loaded copy is booked as a fresh start.
- **Other effects of the stale pointer:** sv_here would salt the print in the first frames of the next mission, before
  rp_frame finds the new LevelControl. Saves are already refused there (ol_save_too_early: the new 47 is not OL_HERO), so
  no save goes under the wrong print. The pointer is only compared, never called.
- **Fix:** in ol_job_here, take the RP_ANY_MISSION fallback only when 47 is there (hero != 0), or clear RP_ANY_MISSION
  where the level copy ends.

## Checked and clean

### One-life job and its saves
- **Job saves apart:** sv_here XORs the print with OL_SAVE_SALT 0x4a4f4221. sv_pure::prints(salted) is {p^S, p^S^X} and
  never meets the campaign's {p, p^X}. So death_prepare's archive of a dead job's saves (saves.rs, fix 2) lists, and moves
  to archive\, job saves of the current difficulty only. No campaign save is touched.
- **New level objects:** all are named RR*: RROlUnder1-4, RROlAmulet, RROlJade, RROlPlace*, and the markers under
  EnemyPoses\3rdFloor\RROL. level_print skips them, so with the switch on, C3_1's print and its old saves stay as they were.
- **Scene values a save holds:** a job adds about 95 scene ints, well under MAX_SCENE 512.
- **Restored scene values:** RR_OlCode alone can sit in the object-number range. engine_ref then drops it on a load once in
  a few thousand codes (a live object with that number). Only the shown code changes: job_ok does not use the code's bits.
- **Panics:** ROWS / POSTS / ROOMS indices come from draw() or are range-checked first: read_job uses job_ok; osh_frame
  checks STARTS and GUESTS. The shuffle takes any u32 seed. text_now's buffer is capped at 479. The pending mask is 33 bits.
- **Engine calls:** ol_exit has the slot's `ret 4`. wh_changing calls hero vfunc 0x7cc, which test_signatures already
  lists. ol_job_here / event() call hero vfunc 0x23c only after hero_ids_ok. Every caller of sv_here is on the game thread
  (sv_swap, the window proc, WM_SV).

### Quiet ending
- **Saves and loads in the night hideout:** both refused (ep_saves_ok / ep_loads_ok) only while EP_IN is set. EP_IN is
  cleared on any push that leaves Phase::EndIn: a quit's "Intro" (not ours), any level of another folder, or retiring by
  the stair. Restarts and deaths keep it set, so it cannot stick into later missions.
- **Death:** a respawn's refused load falls back to the plain end (sv_respawn false), not a held screen.
- **The film's end:** the film's end check (ep_frame) sits after the same guards as the old stair film, so the level end
  after the film is reached.
- **Engine and file calls:** carries_case uses the same find (vf 0x3fc) and inventory as coin.rs / checkpoint.rs.
  fl_epi_start's SECTION write matches fl_stair_use's. The installer already backs up Sounds/Speech/English.idx
  (c47rr_install.py:726), so speech_index(FRESH) works on a player's install.

### Bodies found once
- **New save bit:** the FOUND bit shares byte 47 with STRIPPED. Every old `== 1` test was changed to the bit test. The
  ordinal sits in bytes 45-46, untouched.
- **RR_Fnd ints:** never saved (save_tier None), so they cost no save space.
- **After a load:** bo_after_load walks CK_BODY up to min(ck_dead_n, DEAD_ALL). Step 1 of the same load filled CK_BODY.
  Each body passes ok(t, 0x900) and the TLO vtable test before ref_of / set_si.

### Mom, whip, rating, statistics
- Logic only, no new engine calls besides 0x7cc.
- mom_load_head(inside = how < 2) matches sv_load_from's `how`: 0 F9 / F6, 1 respawn, 2+ main menu.
