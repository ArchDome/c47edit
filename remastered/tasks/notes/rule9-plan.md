# Rule 9 plan: keep stage 1/2, the bar, the gesture pick and the manhunt news across F9

Design only. Nothing was built, compiled or run. Read with `git show` from: a2-join-trial-10b c54faff8, a2-gestures-4 1818106c,
a2-target-manhunt-7 6dd48466, and a2-join-trial-11 216fabf0. Join 11 matters because the job runs on top of it, and join 11 already
moved the pick history. SUSPICION.md (C:/GameDev/C47-comms, locked) rule 9: "Loading a save keeps his stage and his warnings."

## 0. Facts (read from the code)
- Stages 1 and 2 have no row. They are read from the bar: stg_pure `stage_of(row, full, s)`, then `bar_stage` (0.05 gives 1,
  0.30 gives 2). `Guard::bar_full` never makes a row at 2 or below. A stages row exists only at 3-6, W, or a leftover calm row.
- The bar lives in suspicion.rs `WATCH: [Watch; 48]`, one entry per guard: `s`, `full`, `reason`, `last_rise`, `last_seen`, `pos`,
  `ours`, `recog`, `armed_t` and more. Nothing of it is saved. suspicion.rs writes only RR_Recognized.
- On F9, stages.rs sees a new copy (mission_key_pure Copies), so `WIPE = true`. The next `sus_decay` calls `st_take_wipe()`, which
  gives Some(true), and every Watch becomes EMPTY. So today a guard at 1 or 2 is calm after F9, and his gesture stops.
- Who writes the bar: `bar_rise` is the one raising writer (test_bar_one_writer_static.py: the only `bar_pure::rise(`, no other
  `w.s +=`). Other writes through suspicion.rs's own API: `sus_forget` (stages lowers it to W's floor), `sus_decay` (decay and wipe),
  `sus_heard` (noise adds, an older second riser) and `sus_attack_fill` / `lift`.
- The gesture pick: gestures.rs `G.pick` is the pose shown now (it lives in a slot and is lost on a load). `HIST[]` holds
  (tlo, script, hist, at). `hist_of` clears entries whose `at` is in the future, so a load empties it, and it falls back to
  `stages::st_pose_hist(t)` = `Row.gpose`. `st_keep_pose_hist` stores it only if he has a row. So the history of a guard at stage 2
  (no row) is never saved. hist = bit 0 his last pose, bits 1-2 how many times in a row (0-3). After F9, `choose()` makes a NEW
  pick: the pose changes.
- Manhunt (manhunt.rs): `HEARD[96]` and `KNOWS[96]` are indexed like `GUARDS[]`, the living Men from a `for_objects` scan.
  `forget()` sets `RESEED`. On the first tick after that, HEARD is GUESSED: heard if 60 s or more have passed since the find, or if
  his script state ends in `.RRManhunt`. KNOWS is zeroed ("not in the save"). The RESEED tick has no load gate, so it can run during
  the replay, before scene_restore.

## 1. Bit map of the saved scene ints involved

### RR_StK0..7 (stages.rs; one per saved guard)
| bits | today (10b / join 11) | after this plan |
|---|---|---|
| 0-3 | nth: his number among the living men of that name (chars_list order) | same |
| 4-26 | name_hash, 23 bits (djb2 & 0x7fffff) | same |
| 27-29 | always 0 (free) | **bar code, bits 0-2** |
| 30 | SAVE_MARK (job 242; save_word / load_word) | same |
| 31 | always 0 (free) | **bar code, bit 3** |
Free after the plan: none.

### RR_StV0..7 (stages.rs)
| bits | row at 3-6 / W (`pack`) | bar-only entry (new; stage nibble = 0) |
|---|---|---|
| 0-3 | stage | 0 (CALM) |
| 4-7 | why (stg_pure reason) | 4-6: suspicion.rs reason (R_ZONE..R_DETONATOR, 0-7); 7 free |
| 8-9 | warned (stage-4 warnings beyond the first) | free |
| 10 | fetch | free |
| 11-18 | t in 0.1 s | free |
| 19-27 | wary_left in s | free |
| 28-29 | pick history bits 0-1 (join 11 `with_pose`) | same |
| 30 | SAVE_MARK | same |
| 31 | pick history bit 2 (join 11) | same |
A row has no free bits left (join 11's own map test says "none free"). A bar-only entry has bits 7-27 free (21 bits), kept spare.
gestures-4 had the history in bits 28-30, which clashed with SAVE_MARK. Join 11's `with_pose` / `pose_of` moved bit 2 to bit 31.
This plan keeps that.

### New: RR_StMhN and RR_StMh0..6 (manhunt.rs news; see 4d)
- RR_StMhN: bits 0-6 = n, how many men are in the roll. Bits 7-29 = a 23-bit hash of the roll's names in order. Bit 30 = mark.
  Never 0.
- RR_StMh{j}: man i = 15*j + k uses bits 2k (heard) and 2k+1 (knows), k = 0..14 (bits 0-29). Bit 30 = mark. Bit 31 unused.
  7 ints x 15 = 105 men, enough for MAXG 96.

### Other ints the logic reads (whole values, unchanged)
- RR_ManhuntPhase / At / Until / Known / RushOver: small numbers and game seconds, never in the ref range.
- RR_StBodyLast: a ref, in scene_ref's object list, never written back. RR_StBodySeen: a counter.
- RR_TrespassWarnings: the escort's warning count, a script int that the save keeps. RR_Recognized, RR_HostileZone.

## 2. How the scene-int save works (saves.rs, scene_ref.rs, scene_tail.rs)
- Capture (`scene_capture`, 4 passes by `scene_ref::save_tier`): pass 0 = every `RR_St*` int, always, changed or not. Then the
  game's own changed values, our other RR_ values, and the blood and footprint marks last. Object-ref names are never kept.
- Room: `MAX_SCENE = 512` (scene_tail.rs). That is the file's old 128-entry block plus up to 384 behind the doors. Mission state
  (MS_MAX 32) comes first. test_scene_budget_static.py RATCHET = 213: the worst case of "everything but the marks", on C1_4,
  join 11. So about 512 - 213 = 299 entries are free in the worst case. But RATCHET is a tripwire: every NEW name fails the test
  until RATCHET is raised with a reason line. Free bits in existing ints cost nothing.
- Restore (`scene_restore`, from `sv_place_living` after the replay):
  (a) RR_St* ints the save lacks go back to their level-start value (at most 24 such names per load: a fixed array).
  (b) An int is skipped if `engine_ref`: its name is in scene_ref's not_loaded list, or its value is in 0x4_0000..0x0400_0000 and
      names a live object of the fresh level. Bit 30 (SAVE_MARK) keeps every word of ours out of that range. A negative word
      (bit 31) is out of range too.
  (c) REWRITTEN names are skipped.
  Then `crate::stages::st_loaded()` runs. That is the LoadGate signal.
- LoadGate (stg_pure): a new copy arms it, and `st_loaded` arms it again. While `sv_loading_now()` it answers Wait: nothing is read,
  ticked or saved. On the first played frame after that it answers Restore once (`restore_rows`), then Run. Rows are saved every
  0.5 s of the stages clock (`save_rows`), only while [Stages] Enabled.

## 3. Where each thing lives per guard, and the key across a load
| what | lives in | saved today |
|---|---|---|
| stage 3-6 / W, why, warned, t, wary_left, fetch | stages.rs ROWS[16] (`Row.g`) | yes, RR_StV (`pack`) |
| stage 1 / 2 | suspicion.rs WATCH[48].s through `bar_stage` | **no** |
| bar s, full, reason | WATCH | **no** |
| pick history | gestures HIST[48], and stages Row.gpose if he has a row | rows only (join 11 `with_pose`) |
| pick shown now | gestures GS[48].pick | no (it equals hist bit 0 while he is at 2) |
| manhunt heard / knows | manhunt HEARD[96] / KNOWS[96], by GUARDS index | **no** (guessed / zeroed) |
Key: `key_of(t)` = (name_hash(group_name) << 4) | nth, where nth = his place among the men of that name in `chars_list` order. The
escort job uses the same key. restore_rows takes the first living character with the same key. The manhunt roll uses the same
chars_list order (4d).

## 4. Design

### 4a. What gets saved, and where
For every saved guard (at most NSAVE = 8):
- **K** = save_word(key | with_bar(code)). `code` is his bar, 4 bits (4b), in K bits 27-29 and 31.
- **V** for a row at 3-6 / W: as join 11, `save_word(with_pose(pack(g), hist))`.
- **V** for a bar-only entry (no row, or only a calm row; stage 1 or 2 from the bar, or a W-less full bar):
  `save_word(with_pose(reason << 4, hist))`. The stage nibble stays 0.
Who gets a slot: first the rows that are not calm (as today, the higher stages first). Then the WATCH entries with code >= 1 that
are alive, have a key and no slot yet, the highest code first. What does not fit is counted (new c47menu_stages [37] "guards not
saved: table full"). Nothing new in RR_StK / RR_StV, so the stages part costs 0 scene names and 0 RATCHET.
Bar and reason are read through a new read-only `suspicion::sus_bar(tlo) -> Option<(f32 s, bool full, u8 reason)>`.
History for a guard with no row: `st_keep_pose_hist` also stores into a small stages side table `POSE: [(tlo, hist); 16]` when he
has no row. It is cleared with ROWS on a new copy. save_rows reads `Row.gpose`, else POSE. gestures.rs is unchanged here.

### 4b. The bar in 4 bits (stg_pure, pure)
- `bar_code(s, full) -> u8`:
  - 15 = full (the `full` flag).
  - 0 = s < BAR_NOTICE (0.05).
  - 1-4 = stage 1: [0.05, 0.30) in bins of 0.0625.
  - 5-14 = stage 2: [0.30, 1.0) in bins of 0.07. s = 1.0 with full = false (after the full hold) is 14.
- `bar_of(code) -> (s, full)` gives the bin's LOW edge (15 gives (1.0, true)). No bin straddles 0.05 or 0.30, so the stage is
  always kept. A restored bar is never higher than the saved one, and at most 0.07 lower.
- The reason of a row's bar is not stored: V has no room. It comes from the row: `sus_reason_of(row.why)`, a pure table.
  R_TRESPASS gives R_ZONE, R_DETONATOR gives R_DETONATOR, R_MANHUNT gives R_SUIT, R_GUN gives R_WEAPON, R_SEEN_BLOW gives R_ACTION,
  W / none gives R_NONE. It matters only for a full bar: sus_seen_in's full path branches on R_DISGUISE / R_DETONATOR / R_ZONE /
  R_SUIT.

### 4c. Loading through LoadGate, and "one writer"
In `restore_rows` (Gate::Restore, after scene_restore, once):
1. `WIPE = false; crate::suspicion::sus_load_begin();`. This empties every Watch: the replay's leftovers, and a WIPE the bars have
   not eaten yet. So no wipe can come after the restore. (Today WIPE is eaten by whichever `sus_decay` comes first. Do not count
   on the order.)
2. For each k: `kw = load_word(K)`, `key = key_only(kw)` (mask 0x07ff_ffff), `code = bar_code_of(kw)`, `v = load_word(V)`.
   - **Required change:** match guards on `key_of(t) == key`, never on the whole word. Otherwise any bar bits break the match.
   - stage nibble != 0: a row, as today (`unpack`, the order sent again, gpose = pose_of(v)). Then, if code >= 1,
     `sus_restore(t, bar_of(code), sus_reason_of(g.why))`.
   - stage nibble == 0 and code >= 1: a bar entry. `sus_restore(t, bar_of(code), reason = v >> 4 & 7)`, POSE[t] = pose_of(v), and
     if `bar_stage(s) == 2`, `RESUME[t] = true` (4e).
   - stage nibble == 0 and code == 0: skip. This is an old save's calm row (harmless today, skipped now) or an empty slot.
3. `suspicion::sus_restore(tlo, s, full, reason)` lives in suspicion.rs next to `sus_forget`. It is a SET on an emptied table:
   - x.s = s; x.full = full; x.reason = reason.
   - last_rise = last_seen = last_sample = now, so decay waits its usual `decay_after`, and a full bar is held its usual
     `full_hold` again.
   - pos = world_spot(t); ours / recog / armed_t = false / 0.
   - No `+=`, no `bar_pure::rise(`, and it does not run the blend hook.
Why this fits "one writer" (to put into the doc comment and the static test): bar_rise is the one function that RAISES a bar from
grounds (a sight, a told guard, a zone fill). A restore gives no grounds and raises nothing. It puts back, never higher (4b), the
value bar_rise had made before the save, on a table it has just emptied, once per load, only from Gate::Restore. In that it is like
`sus_forget` (a set through the bar's own API, called by stages.rs) and like rule 10's "a start, not a rise" (mh_at_2). After it,
every change goes through the usual paths: decay lowers it, bar_rise raises it, sus_forget drops it to W.
test_bar_one_writer_static.py row 2 stays true. Add a row: `sus_restore` has no `+=`, no `rise(`, its only caller is
stages.rs restore_rows, and it is reached only after Gate::Restore.

### 4d. Manhunt news (memo rule 5; today a guess)
- The roll: walk `chars_list(nv)`, the order key_of uses. Every character whose group name starts with [Manhunt_<lv>] Men and not
  Stay, alive or dead (so a death does not shift the index), up to 105. Map GUARDS[i] to its roll index once per list_guards.
- Save: in mh_frame, when HEARD or KNOWS changed or once a second, only while phase >= 1. Write RR_StMhN (n | roll-hash << 7) and
  RR_StMh0..6 (2 bits per man), all through save_word. The names start with RR_St, so they are tier 0: always kept, and reset to 0
  when an older save lacks them.
- Load: add a gate like stages. `sv_place_living` calls a new `crate::manhunt::mh_loaded()` right after `st_loaded()`. It sets
  `RESEED = true` again. mh_frame skips RESEED while `sv_loading_now()`. Then RESEED reads RR_StMhN:
  - if it is not 0 and n and the roll hash match the fresh level's roll: HEARD / KNOWS come from the bits;
  - else (an old save, the roll changed): today's guess, unchanged.
  KNOWS still only counts while RR_ManhuntKnown > t (`news()` zeroes it otherwise).
- Cost: 8 new names, all RR_St*, so RATCHET 213 -> 221 (C1_4) with a reason line. Option to save 2 names: pack 2 bits x 96 into
  7 ints at 31 bits each and fold n into the hash int. Not worth the complexity.
- Alternative with no RATCHET cost: the saves.rs Extra block (alert.rs / sedative.rs keep lists by name there). It needs a file
  layout flag and a write path outside scene ints. Kept as plan B.

### 4e. The gesture pick across a load
- stages gains `st_take_resume(t) -> Option<u8>`. It gives Some(hist & 1) once, if RESUME[t] is set and the stage clock is less than
  RESUME_S = 3 s after the restore. RESUME is cleared as soon as st_stage reads him below 2.
- gestures.rs `choose()`, first line: `if let Some(p) = crate::stages::st_take_resume(t) { keep_hist(t, h, now); return p; }`.
  The history is NOT advanced: it is the same entry into stage 2, not a new one. A later fresh entry into 2 uses `pick` with the
  same history, so "never three times in a row" holds across the load.
- Pure helper in gs_pure: `resume_pick(hist, resume) -> Option<u8>`: Some(hist & 1) iff resume and the run (hist >> 1 & 3) > 0.

### 4f. Old saves, and switches
- A save before job 242 or from 10b: K has no bar bits, so code 0. Rows restore as today. No bar, so bars are empty as today.
  No RR_StMhN, so the manhunt guess as today. A join 11 save: the same, plus the pick history of rows.
- A gestures-4-only save (history in bit 30): load_word drops bit 30, so the history may be off by one run once. Harmless.
- Switch and label (coordinator rule): [Stages] KeepBars=1, default on with [Stages] Enabled. Off gives today's behaviour: K
  without a code, no bar entries, no resume, manhunt masks not written. The plain label goes in features_help ("A load keeps how
  suspicious each guard was (stages 1 and 2) and his gesture"). Manhunt: [Manhunt] KeepNews=1 with its own label.
- Without [Stages] Enabled nothing is saved, the same as today's rows: rule 9 lives with the ladder. Say so in the label.

## 5. Tests to write
Unit tests (stg_pure / gs_pure / bar_pure; test_plugin_units.py):
1. `bar_code_keeps_the_stage`: for s from 0 to 1 in steps of 0.001, with full false and true: bar_stage(bar_of(code).s) ==
   bar_stage(s); decoded <= s; s - decoded < 0.0701; code 15 iff full; code 0 iff s < 0.05.
2. `k_word_map`: for random hashes, every nth 0-15 and every code 0-15: key_only(load_word(save_word(with_bar(key, c)))) == key and
   bar_code_of gives back c. The word is never in ref_range. An old K (no code) gives code 0 and the same key. A bit map assert
   (nth 0xf, hash 0x7fffff << 4, bar 7 << 27 | 1 << 31, mark 1 << 30) is disjoint and covers 32 bits.
3. `v_entry_kinds`: a pure `entry_kind(k, v)` gives Row(g) for a packed 3/4/W row with any code, Bar(code, reason, hist) for stage
   nibble 0 with code >= 1, and Skip for an old calm row with code 0. with_pose history survives in all three.
4. `save_at_2_load_still_2_and_down_again`: s = 0.45 is code 7, which decodes to 0.44, stage 2. Run the decay twin (move the
   arithmetic into `bar_pure::decay(s, step, rate)` so it is testable). It is 2 until about 1.5 s + (0.44 - 0.30) / 0.15. Then it is
   1, then 0. The same from s = 0.12 (stage 1). With full = true: full for the hold, then it decays.
5. `restore_is_not_a_rise`: for every code, bar_of(code).s <= the lowest s that maps to it, and the restore leaves `last_rise` at
   now (the twin).
6. `load_order`: a LoadGate plus a WIPE flag: copy, then loading (Wait), then st_loaded, then Restore. The wipe is done before the
   restore, and no wipe comes after it (a pure `Reload` sequencing struct, or a test on restore_rows' step list).
7. gs_pure `resume_same_pick`: hist = hist_after(hist_after(0, RUB), RUB), then the load: resume_pick gives RUB and the history is
   unchanged. The next fresh entry: pick(...) gives CHIN (run 2). resume false or hist 0 gives None.
8. Manhunt `news_roll_round_trip`: n in {0, 1, 15, 16, 96}, random heard / knows. Pack, then unpack: the same. A roll hash or n
   mismatch gives None (the guess). Every word is out of ref_range, and the N word is never 0.
9. `news_kept`: heard = {2, 5} at 20 s after the find, round trip, then one news_step. 2 and 5 are still heard, their neighbours
   within NEWS_CM now heard, nobody else. Today's guess would give only the .RRManhunt men.
Static tests (new test_rule9_keep_static.py, plus updates):
- restore_rows compares `key_only`, not the raw word. `sus_load_begin` comes before the first `sus_restore`. WIPE is cleared there.
- sus_restore has no `+=` and no `rise(`; it is in suspicion.rs and called only from stages.rs restore_rows. One-writer test: the
  new row.
- st_take_resume is used in gestures choose() and does not call hist_after.
- sv_place_living calls st_loaded, then mh_loaded. mh_frame's RESEED waits on sv_loading_now.
- test_scene_budget_static: RATCHET 221 with its line. KEYS / VALS unchanged. RR_StMh* found by the name-table scan.
- The KeepBars / KeepNews switches are in the ini and in features_help, and not hidden.
- test_escort_242_static and test_sus_stages_static still pass (key compare changed).
Game tests (written for A3, not run here):
- `test_rule9_keep.py`: C1_4, a guard brought to stage 2 (bar 0.4-0.6; c47menu_gesture [9] = his pose). F5, wait 2 s, F9.
  Within 1 s of play: his bar >= 0.30, Instinct / st_stage reads 2, [9] is the same pose. Then he drops to 1, then 0, inside the
  decay time. Repeat at stage 1, and with KeepBars=0 (bar 0 after F9, as today).
- The escort F9 test (242) again, with the bar kept: the row at 3, [13] >= 1, no attack by itself.
- `test_manhunt_news_keep.py`: target found, F5 at 15 s (c47menu_manhunt [16] = k, fewer than all), F9: [16] == k and [18] the
  same, not all and not 0.

## 6. Risks
- **Downgrade:** a new save loaded in an older build. The bar bits in K make its key compare fail, so the stage rows are lost
  there. (A newer build reads old saves fine.)
- **Key stability:** name hash + nth in chars_list order assumes a fresh copy lists characters in the same order, as the escort and
  cleanup.rs assume already. A key clash (same 23-bit hash) gives the wrong man, rarely. The manhunt roll has a hash check and
  falls back to the guess.
- **NSAVE = 8:** in a busy scene (manhunt: many guards at 2) the lowest bars are dropped, and counted. Raising it to 12 costs
  8 names (RATCHET +8).
- **The WIPE order:** if restore_rows did not clear WIPE itself, a late sus_decay could wipe the restored bars. Covered by step 1
  and unit test 6.
- **Full bars:** restoring `full` re-arms the stock reaction on his next sight, for the reason from the row's table or the entry.
  That is faithful, but a guard who was full and searching attacks on sight after the load. The full hold restarts at 10 s.
- **Escort (job 242):** with the bar kept full, `escort_of` sees bar_full = true after F9, where today it is false.
  trespass_step's path changes. Re-run the 242 tests.
- **Not kept:** `ours` (clear.rs told guards), recog / armed_t, the time since the last sight, and the drop memory (already "not
  saved"). There is up to 0.5 s of staleness (the save cadence) and up to 0.07 less bar.
- **RR_St reset list:** scene_restore resets at most 24 RR_St names that a save lacks. 16 stage plus 8 news names fill it alone
  when a save lacks them all, so a game stat could miss its reset. Raise the array to 48 in the same job.
- **Resume window:** a guard who drops to 1 and climbs back to 2 within 3 s keeps the old pose (RESUME is cleared below 2, so this
  only happens without a frame read below 2). Minor.
- **Not proven:** none of this is built or run. Every engine fact comes from the code and other modules' notes.
