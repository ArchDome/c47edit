# Review for test build 10 (helper, 12-31)

Scope: `git diff 6f29f1c0f b73b87bc8` (the five branches named in the brief) and refs/a2in/a2-keep-split (94683f4b6, not merged yet).
Read only: no game, no build, no cargo, no statics. Line numbers of keep-split are those of 94683f4b6, all others b73b87bc8.
PROVEN = the code shows it. GUESS = one link was not seen.

## Findings, worst first

1. **keep-split: with more than 16 saved bodies the first ones still stand up after F9.** PROVEN by reading + a small model of
   refresh / take. Only with KeepMoved=0 (elevator_body_ride off; the playtest023 / 024 presets have it on).
   - ragdoll_pose.rs:153 rg_restore writes every saved body in ONE call. A save holds up to 64 (checkpoint.rs:17 MAX_DEAD).
     The ring c47menu_rg_kept holds 16 (ragdoll_pose.rs:189 RG_KEPT_N, keep_pure.rs:17 KEPT_N) and c47turn looks only at the next
     body update, so only the newest 16 names are left. Model: 20 bodies written, 16 kept.
   - The player: kills 17 or more, F5, F9: the bodies past the newest 16 stand or sit upright, frozen: the old fault.
   - Cure: RG_KEPT_N = KEPT_N = 64 (= MAX_DEAD), both files, and the two unit rows that count on 16 (…+24, +23).
2. **keep-split: names never taken fill the table; a new load then loses names even with few bodies.** Table rule PROVEN; how often
   it fills is a GUESS (body_stack.rs:113 says bodies out of sight are not updated; not measured here).
   - keep_pure.rs:36: a name leaves only by take(). With the table full, every new name goes into cps[0], so of a whole batch only
     the last survives. Nothing clears the table at a load. Model: 5 bodies in sight + 8 out of sight, F9 again and again:
     from the second load on one of the five is lost each time; 16 stale names lose all but one.
   - The player: the same upright bodies, only after several F9. KeepMoved=0 only.
   - Cure: 64 places as in 1, and when full drop the OLDEST name (a write index that goes round), not always place 0.
3. **A body saved while it still falls hangs in the air after F9.** PROVEN by reading that it goes to sleep after its first step;
   how it looks is a GUESS. Older than tonight: the same with KeepMoved=1. keep-split brings it to KeepMoved=0 too.
   - ragdoll_pose.rs:37 (used at :176) SETTLE_FRAMES = 30 is written into CRagDoll +0x44, but c47turn counts that field in 1/256 frames
     (lib.rs RD_K, the five 1000s made 256000). One step takes about 192 off: 0 at once, asleep. The meant one second of settling
     is one step. rg_capture saves bodies that still move (its own header says so).
   - The player: shoots a man on a stair or a roof edge, F5 at once, F9: he floats in the pose of that moment. A drag wakes him.
   - Cure: 30 * 256 when c47turn's hook is in (c47turn_ragdoll[0] == 1), else 30. It changes every loaded body, so not into build 10
     without A3's test_saves_drag and test_saves_dead.
4. **purse-book: a profile whose name holds & < > " or ' is marked seeded without Hitman.sav being read.** PROVEN by reading;
   whether the game lets a player type such a name is a GUESS.
   - campaign.rs:556-572 raw_name / engine_name answer 0 for such a name; cm_each_record (:958) then skips the file and leaves
     sav_ok = true; purse.rs pu_seed writes Seeded=1. The same for a profile_span error (:968 `else if let Ok(Some`), though
     check_document has already refused nearly every way to get one.
   - The player sees nothing today (Free Play does not read the book yet). Lost: the balances of missions already won, for good.
     Missions won from now on are booked (that road asks the engine, not the name).
   - Cure: nl == 0 -> sav_ok = false (the seed waits); Err of profile_span -> false too.
5. **The seed takes every number on disk, also one earned with cheats.** PROVEN: pu_seed asks only for the cheat profile; the won end
   asks st_counting. Small, and the note names a like case. No cure needed before build 10.

## Looked at and found clean

- keep-split, stale names: a freed body's name can only make another body at the same address keep ITS OWN present particles once.
  Nothing is written from the table and no address in it is read, so no crash and no foreign pose. Second load, other level: the same.
  Older c47menu without the export: RD_KEPT stays 0, looked for once in 120 updates, behaves as before. c47menu is never unloaded.
  Count wrap: fine. Particles over 32: both sides refuse. Merges into b73b87bc8 without a conflict (merge-tree).
  Drag after F9: the grab wakes the body by the engine's own 0xfe5... sites (now 256000), not touched here: by reading it stays
  draggable; test_saves_drag --keep 0 must show it.
- purse-book: written through IniTx only (.tmp, flush, rename; refused = the old file stays); with save_safe off it writes straight
  into the file, as times.ini does. Damaged Hitman.sav: decrypt, document, too large, empty all give "wait", nothing marked. merge
  never lowers. A newer Version is left alone. Buffers (SeedLog 290 < 298, 32 sources) hold. The shared SAV / ENC arrays are not in
  use across calls. Won end: one more small ini transaction; the seed's file reading once per profile. No long stall by reading; the
  retry waits only while another program holds the file.
- seams 6 (ICA box): the count is asked only while near, and only for a shut box; the text and the key follow the same answer. Within
  1.6 m he may face it from any side (60 degrees) or stand on it, so something offered on one side does not lock the box. The pad's
  Action comes as the same key and passes the same test. GUESS left: a body or gun lying ON the case may be offered from every side;
  then the player must take or drag it first. ica_box is not set in the playtest024 presets.
- seams 5 and 7: a held click is dropped, not sent late; the night's one-life line comes before any save is picked or the camera cut.
- home-death-free: "free" needs the hideout's own scene name, or the trip's state In; every push of a mission scene ends In (or is
  renamed to the hideout). mp_died and st_died have two callers, both guarded. MP_DEAD, once set by a mission death, still refuses.
  No road found where a mission death is free or a one-life run survives one. The nights keep their rules.
- died-briefcase: vertices bounded (quad() stops at MAXV / MAXR; at most 5 runs are used), division guarded, sort has no NaN trap, zero
  time = zero steps, at most 12 steps a frame. 4:3 and wide: places go by width, sizes by height, sheets off the page are left out. No
  c47brief.bin or a bad one: plain leather. No c47ortblood.bin: the case is still drawn on the white page.
- patrol flag: bContinuePathIdioticScheme is declared in Being.sdl of all 13 levels, so the guard script is not dropped. Both anchors are
  found once in Guard.sdl of all 13 clean levels and of playtest 045's built ones. NOTE: not everything behind it is off: playtest 045's
  Guard.sdl carries the secure-gun mark (throw_any or suspicion_stages builds it), so this patch does run in a playtest build.
- The merges: each merge commit was made again and compared (`git show --remerge-diff`): only run_statics.py, c47rr_labels.py,
  lint_tests_allow.txt and test_elevator_drag_inout.py had conflicts, all kept both sides; nothing lost or doubled. All six branch
  tips are ancestors of b73b87bc8.

## Not checked
- The older merges in the same range (sill-lift, wheel-model-2, shadow-clock, blood-trail-2) were only skimmed, not reviewed.
- Everything that only a game shows (see GUESS above).
