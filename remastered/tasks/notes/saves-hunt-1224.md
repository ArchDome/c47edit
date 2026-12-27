# Saves hunt, 12-24 (branch saves-hunt-1224)

Two jobs: the load that "hung" in the nightly (messy C1_4, step 22), and a read of the whole save / load path for
faults the tests do not see. Results of the game tests are at the end (RESULTS).

## 1. The load that did not finish (test_playthrough_messy --levels C1_4, step 22)

"F9 1/1 did not finish in 240 s ... sv_err 0x6, sv_state 0x30038, sv_dbg 0x6d0803, rs 0x60300, checkpoint 0x800"

Decoded from the source:

| word | value | meaning |
|---|---|---|
| sv_err | 0x6 | `6 \| RS_STATE << 4`: sv_load_from's `ck_start` refused, RS_STATE was 0 |
| sv_state | 0x30038 | screen down, no menu, saving allowed, 3 saves, 3 rows listed, SV_LOADING 0 |
| sv_dbg | 0x6d0803 | 3 saves made, 8 loads done, 109 living placed by the last load |
| rs | 0x60300 | RS_STATE 0 (idle); power and OK seen earlier |
| checkpoint | 0x800 | 8 loads done, CK_PHASE 0 |

So no wait of the plugin was running: the load had been refused at once, and everything was idle. The picture of the
failure (seed47_C1_4/fail01_C1_4_step22.png) shows the death prompt ("Enter = respawn at the latest save"), and the
recover line has 47 at y -1,293,899 with health 0.

What happened: F9 was taken with 47 alive (SV_PEND). The worker hands the load to the game thread 0.6 s or more later.
In that gap 47 died (the step before had teleported him; he was falling out of the world, and the test's keep-alive
was off). `ck_start(kill = true)` ends the mission by killing 47 - `ql_start` and `rs_kill` both refuse a dead 47 - so
the load answered "That save could not be loaded" and left the player on the death screen. The test never presses
Enter there and waited out its 240 s.

Fix (commit "a load asked for alive, started dead"): sv_message looks at 47 when the load starts; dead = the respawn's
route (sv_load_as(.., dead = true), the death screen released), no respawn counted. `[Saves] LoadWhenDead=0` = before.
Test: test_saves_f9_killed.py.

Every wait of a load, and what ends it (read, not each run):

| wait | where | ends by |
|---|---|---|
| F9 taken, not yet started (SV_PEND) | saves.rs sv_tick | 8 s -> "could not be loaded" |
| restart to the laptop (RS_STATE 1..5) | restart.rs rs_tick | RS_UNTIL budget (RS_BUDGET_MS 180 s) |
| quit-level fallback | restart.rs ql_* | 5 s -> rs_kill |
| new 47 (CK_PHASE 2) | checkpoint.rs ck_tick | 120 s; step-1 deferral adds 60 s, still under the 240 s below |
| replay steps (CK_PHASE 3, 4) | checkpoint.rs | ReplayCapMs 30 s |
| menu route (CK_PHASE 5) | checkpoint.rs | CK_AT |
| whole load (SV_LOADING 2) | saves.rs sv_tick | RS_BUDGET_MS + 60 s -> ck_abort, err |
| SV_LOADING 1 | saves.rs sv_tick | 15 s, ends SILENTLY (no message, no err, no count) - see list |
| SV_LOADING 3, 4 | saves.rs sv_tick | 60 deferrals / 5 s -> err 8 |
| input lock | load_lock.rs | LK_CAP_MS |
| curtain | saves.rs | LS_CAP_MS |

No wait without an end was found. One wait that ended too EARLY was found and fixed (next section, A).

## 2. Fixed

A. **A pending load could time out at once** (saves.rs sv_tick). `t.wrapping_sub(SV_PEND_AT) > 8000` is unsigned; the
   worker reads its tick `t` first, and when the game thread takes F9 just after that, the stamp is newer than `t`,
   the difference wraps to 4 billion and the F9 is dropped: no load, no message. Now signed (sv_pure::waited_over) and
   the stamp is stored before SV_PEND. Test: test_plugin_units (sv_pure): red with the unsigned compare, green now.
B. **A load asked for alive, started dead** - job 1 above. Test: test_saves_f9_killed.py.
C. **A cut-off save file blocked F9 and the respawn.** The lists read only the head. A file with a good head and less
   than the fixed part (a write that stopped: disk full, the game ended mid-save) was listed, was the "newest save",
   and never loaded ("That save could not be loaded"; the respawn: plain mission failed), with good older saves behind
   it. Now (1) such a file is not listed (head_read: size under BASE_SIZE), so the next newest is used; (2) a save is
   written to `m<level>_<slot>.tmp` and renamed when whole (MoveFileExA, replace + write-through), and only then is the
   older file of that slot archived. `[Saves] SkipCutFiles=0` = before. Test: test_saves_cut_file.py. Old saves load as
   before (nothing in the format changed).
D. **A load's replay was logged as play** (account 3's find). playtest.rs logged the replay's re-kills as "kill", the
   health write as "47 hit", the restored states as state changes. pt_rebase() (new) after the replay (checkpoint.rs
   ck_message steps) and after the living are placed (saves.rs): the next scan only notes what is there.
   `[Saves] LogRebase=0` = before. Test: test_saves_log_rebase.py. Cost: a real kill in the second after a load ends
   is not logged.
E. Q55 tick stamps: checkpoint.rs (11, account 3's patch, every reader checked: all through el()), saves.rs (4:
   SV_LS_IDLE, SV_LS_AT, SV_RUN_SINCE, FALL_STILL_AT).

## 3. Read, not fixed (file, trigger)

Wall clock
- saves.rs sv_list / time_key: the "newest" save is by the LOCAL time in the head (GetLocalTime). The hour that
  repeats when summer time ends, or any clock change, makes an older save the one F9 and the respawn pick. Cure: a
  running number in the head (spare field), time only as a tie-break. Not done: it changes what "newest" means for old
  files; wants a decision.
- saves.rs sv_tick SV_LOADING 4: the game thread has 5 s (wall clock) to handle WM_SV 2. A game thread that stands
  still (window dragged, alt-tab, a long hitch) -> err 8 "could not be loaded"; the late message then still runs
  sv_place_living (the handler does not check that SV_LOADING is still 4): says failed, restores anyway, and
  sv_menu_undo has already put the difficulty back. All load caps count on the worker's clock, so a game that is
  paused by Windows during a load can fail it (120 s, 30 s caps: needs a long stall; the 5 s one does not).
- saves.rs SV_LOADING 1 -> 0 after 15 s: no message, no SV_ERR, no failure count. The player sees nothing.

Stale state after a load
- Delayed steps after a load (pw_restore +2.5 s, pw_sweep, the item check with 8 retries, patrol_kick, walker_watch
  every 3 s for 2 min, load-diff) are cancelled only by the NEXT load's start, not by a new mission or a return to
  the menu. They then use PW_TLO pointers of the old level (guards: vtable, dead, skeleton; addresses are often
  reused). walker_watch could "finish" a walk for a character of the new level.
- saves.rs sv_load_from: a failed read (SV_ERR 3/4/5) has already overwritten SV_HEAD / SV_CK / SV_LIVE / SV_DOORS,
  which a just-finished load's delayed steps still read.
- saves.rs SV_TOFS (script clock offset) is not reset when a load fails after its restart: the fresh mission keeps
  the previous load's offset (can be negative).

Format
- Live.state is 64 bytes: a script state name of 64 characters or more is cut at the save; the exact restore then
  falls back.
- A v6 file cut inside the tail / members / extra / door block still loads, silently without members, the sedated
  and blown lists, the held item, the LevelControl word, doors past 128. New saves cannot be cut any more (C); an
  old cut file can.
- Hotel doors block (241 doors): offsets come from the file's own Extra / pose sizes; a failed second read falls back
  to the 128 rule; scenario copies use CopyFileA (whole file). No fault found. Freed doors whose address is reused
  pass the live check (already in hotel-doors-1224.md).

When a load / save is pressed
- F9 has no check for a cutscene in the level / scene_busy (saves refuse there, loads do not). Not tried.
- F9, then Esc held: 8 s later "That save could not be loaded" (err 1) though the save is fine.
- The autosave is not held back while a load is pending (SV_PEND): it can be written in the 0.6 s before the load
  starts and be the "newest" (the load itself has its slot already, so this one is harmless today).
- Dragging at the save is not refused (owner: only if it ever misbehaves; saves-solid.md says it was tested).
- checkpoint.rs level_print (XOR of the character group-name hashes): notes say a mission's fingerprint can differ
  (041: two for C1_4). The F6 list, F9 and the respawn look saves up by the current print only: if it changes within
  a run, earlier saves vanish ("No save to load", plain mission failed). When it changes is not known: one probe.

Seen in a rerun, not looked into (coordinator, 12-24 noon; same seed as job 1, passes on other runs: timing)
- **Two dropped Berettas lost by a load.** test_playthrough_messy --levels C1_4, step 22, output
  agent-af43d4dc062be8e73/tools/test-results/triage/playthrough_messy.1798130189.txt lines 85-95. At the save three
  loose Beretta92 (two in C1-4_Lobby at (-2333, 201, 2058) and (-2284, 201, 1552), the guns of killed lobby guards;
  one in C1-4_VIPFrontRoom); after the load only the VIPFrontRoom one. The load itself reported done (14.9 s,
  sv_err 128), 4 bodies, inventory 27 as saved, the plugin had 0 items past its cap. Where to look: saves.rs
  witems_restore (its retries end silently) and the replay's re-kill of the two lobby guards - a re-killed guard
  whose gun the fresh level still holds in his hand vs. the saved loose copy. A player would notice this.
  Guess from the read (saves.rs witems_restore step 2, about line 2712): a saved loose item the fresh level lacks is
  made by giving 47 the template and sending him MSG_DROPITEM for his last item of that kind (drop_spot.rs moves it
  to the saved spot). Nothing checks that the drop happened. 47 was being shot at that moment; if he cannot drop
  (hit reaction) or takes only one drop per frame, the two Berettas stay in his inventory and ck_items_trim then
  removes them as surplus: inventory as saved, guns gone from the world - what the test saw. One probe: run that
  restore with 47 in a hit reaction and count the drops (SV_WI_DBG "made" vs loose items a second later).
- **47 holds "PullWeapon", which is not in his inventory, 0.5 s after the same load** (hand at the save: Hardballer;
  later reads say Hardballer again). Either the draw animation's stand-in item read too early by the test, or the
  held-item restore passing through it; 47 was under fire (health 150 -> 83 in 12 s). Needs one look at what
  "PullWeapon" is before calling it a fault.
  Read since: every gun item has child states HolsterWeapon / PullWeapon (audio-009.md, disarm-pickup.md), and
  test_playthrough_messy.py line 143 already knows the hand can read as a "PullWeapon" object mid-draw. So most
  likely the test's read during the load's own draw of the saved Hardballer, at 0.5 s only: a test matter (allow the
  name of a child state of an inventory gun), not a save fault. Not proven.
  **2026-12-25 (draw-tests.md):** yes, the drawn Hardballer itself: a test matter, the test's reading is corrected. The plugin's
  template_of reads names the same way; a wrong save from it was looked for and not seen (open point there).

Scene values (saves.rs scene_walk / scene_capture / scene_restore, about 2808-2900)
- A scene value whose name is longer than 46 characters is never saved (scene_walk skips it).
- More than MAX_SCENE (128) changed values in a long mission: the rest is dropped without a word (the RR_St* stats
  go first, so those survive).
- Only values that differ from the level-start baseline are saved, and only RR_St* stats are put back to the
  baseline at a load. A value the fresh level's first seconds change (before the restore runs) and that was still at
  its start value in the save stays changed. Needs a save made in a mission's first seconds; not tried.

Caps that end silently (none reached in a test)
- checkpoint.rs MAX_DEAD = 64 (ck_capture line 557): a save with more than 64 dead keeps the first 64 in the object
  table's order; the others are alive again after the load. C1_4 has 110 characters, so a player who clears the
  hotel gets there. No message. Raising it changes the Ck record's size (a format step).
- checkpoint.rs MAX_ITEMS = 64 and the inventory read (64 wrappers): items past that are not saved.
- saves.rs MAX_LIVE = 160 living, MAX_WITEMS = 96 loose items, MAX_SCENE = 128 values: the rest is dropped.
- saves.rs MAX_SLOTS = 100 per mission: F5 then says "All save slots are full - overwrite or delete one" (fine, but
  with a new save per F5 a long mission can get there). LIST_MAX = 200 rows in the main menu's list.

Counters
- SV_LOADS / saves in sv_dbg are 8 bits for the tests only (wrap at 256: tests compare for "changed", fine).
- All stamps read back through el() (signed) after E, except the three `now() as usize` stores of SV_PEND_AT
  (0 is not a marker there) and FALL_FAST_AT (wrapping_sub >= 1500: at the 49.7-day wrap it is still right).

Thumbnail (account 3's third find): the periodic shot is one glReadPixels of the whole frame every 2 s on the game
thread (shoot_start), then filtered over frames. An async pixel buffer as playtest.rs pb_step would take the wait out.
See RESULTS for whether it was done.

Not read: saves.rs draw code; pw_fresh; checkpoint.rs 262-640 and
1075-1215; geom_guard.rs past line 60; death.rs go_* past go_frame; most of saves_menu.rs.

## 4. Fixed waits on the way through a load (account 3's a3-perf-read.md item 2) - read, nothing changed

One F9 with its trace (messy C1_4 rerun, 14.9 s in all; trace times in ms from the start):

| part | time | what waits |
|---|---|---|
| F9 -> load starts | 0.6 s | saves.rs sv_tick: the mission must have run 600 ms (SV_RUN_SINCE) after the pause menu closed |
| restart, to the fresh 47 steady | 0 - 9.0 s | the engine's reload, and the briefing laptop (4.6 s up in this run) |
| steady window | 9.0 - 10.3 s | checkpoint.rs phase 2: 1 s of wall time AND 1 s of game time AND 10 mission frames |
| replay and after | 10.3 - 14.9 s | steps 1 / 2 (500 ms apart), SV_LOADING 3 / 4 (+400 ms), the test's own check |

Each timed step carries the incident that put it there:
- restart.rs rs_tick 800 ms after the power button shows, 1200 ms after the press, 500 / 250 ms around the OK click:
  playtest 020 and test_saves_respawn - presses that arrived as the laptop came up were lost, up to 15 s of clicks.
  State 4 already waits for a condition (the game thread pumped the button-down); state 5 re-checks the click.
- checkpoint.rs steady window: soak C5_1 12-21 - the replay ran before the level's first frame, and the level's start
  then undid it. Already a condition (game time and frames); the wall second on top is the smaller part.
- checkpoint.rs step 1 -> 2, 500 ms: the item adds / removals of step 1 land a moment later (the phantom Uzi).

So these are not idle timers that can simply go: where a condition was known it is already used, and the remaining
fixed parts stand in for "the engine has taken the message", which nothing read so far exposes. Candidates, each a
job with its own red / green and a soak, not a quick change:
1. The briefing laptop on the F9 route (about half the restart here). QuitLevel lands on the laptop and the load
   presses through it with the 800 + 1200 + 500 + 250 ms steps. Starting the level without showing the laptop would
   save the most, and is the least known.
2. The 600 ms before a load starts: it is also the gap in which 47 died in job 1. Starting at the first mission frame
   after the menu closed (items.rs CUI_FRAMES moved) instead of after 600 ms would shorten both. Why 600 was chosen is
   not written down; needs the pause-menu F9 tests.
3. Step 1 -> 2: wait until 47's inventory equals the saved one (ck_items_trim's own comparison), cap 500 ms.
The death route's 2500 ms (checkpoint.rs line 666) is the death camera's cut (death.rs, 0.5 s) plus the death
screen coming up; not looked at further.

## RESULTS

State at the pause (13:07, 12-24). Branch saves-hunt-1224, on swarm-next 5e5e1d9c.

| what | commit | proof |
|---|---|---|
| E checkpoint.rs stamps | 5c4fb2ba | readers checked, lint clean, builds; no game test |
| E saves.rs stamps | 13831359 | readers checked, lint clean, builds; no game test |
| A pending load's time-out | 5c69fcff | test_plugin_units: FAIL with the unsigned compare, PASS now |
| B load started dead | bc49fd4b | test_saves_f9_killed: PASS (all slots); LoadWhenDead=0 FAIL, sv_err 0x6 as in the nightly |
| (headless C47_ALONE=0) | a01fb3b4 | cherry-pick of 80235b2d |
| C cut-off file | 9f28c347 | test_saves_cut_file with C47_ALONE=0: PASS; SkipCutFiles=0 FAIL |

NOT committed, in the working tree:
- D log rebase (playtest.rs pt_rebase, calls in checkpoint.rs and saves.rs, test_saves_log_rebase.py): built into
  mod/assets/plugins/c47menu.asi; baseline PASS (C47_ALONE=0, 339 s); the LogRebase=0 run was stopped at the pause -
  red side not shown yet. Run: `C47_ALONE=0 C47_LOW_PRIO=1 python tests/mutate.py saves_log_rebase`.
- Thumbnail through a pixel buffer (saves.rs tp_start / tp_step / filter_rows, playtest.rs pt_pbo,
  test_saves_thumb_async.py): compiles (cargo), NOT in the installed .asi, never run. It filters all 384x216 rows in
  the map frame - that cost is unmeasured and may be a hitch of its own; perf-c4-1.md says the old hitch no longer
  shows on this PC, so a gain may not be provable here. Drop it unless the test's printed times favour it.
  The saves.rs of before these edits: scratchpad saves_preT.rs / playtest_preT.rs (split_saves.py stages by group).
- The first f9_killed sabotage "red" by mutate was a 900 s time-out in the queue; the real red is the direct run above.
Open: everything in section 3 (first the two lost Berettas and MAX_DEAD = 64), section 4's three candidates.

## After the pause (15:40 - )

| what | commit | proof |
|---|---|---|
| D log rebase | 520c6773 | test_saves_log_rebase (C47_ALONE=0): PASS; LogRebase=0 FAIL (kill and "47 hit" lines after the F9) |
| F loose items checked before the trim | 5e40d788 | test_saves_items_lost_drop (C47_ALONE=0): PASS; ItemsVerify=0 FAIL |

**Thumbnail through a pixel buffer: dropped.** Measured in one slot, 800x600, ThumbEveryMs=250, the longest single call
of the periodic shot: straight glReadPixels 325 us (32 shots), pixel-buffer route 1702 us (31 shots; its map plus the
384x216 filter in one frame). The buffer route is five times worse here, and the straight read is a third of a
millisecond: nothing to win on this PC (perf-c4-1.md already said the 2-second hitch no longer shows). The change is
kept as a patch only: scratchpad thumb_plus_witems.patch and test_saves_thumb_async.py.keep (not in the repo).
If a slower GPU ever shows the hitch again: keep the buffer mapped and filter 24 rows per frame, which needs the
wglDeleteContext hook for every player (today only with PlaytestDebug=1).

**F, the lost Berettas.** What is proven: when the load's own drop of a made item does not happen, the item is gone
from the world and from 47 (the test loses the drop on purpose) - and witems_verify puts it back at its saved spot.
What is not proven: that this is what happened in the messy run. The "PullWeapon in 47's hand" of the same load fits
it: the test's comment (test_playthrough_messy.py line 143) calls it a guard-style item with a model that sits in
47's hand slot a moment after a load - most likely the Beretta the load had just given him to drop, in his hand and
not yet in his inventory list, so "drop 47's last one of that kind" found nothing to drop. The messy test now logs
the plugin's two item counters after each load (restore, check) so the next failing run says which it was.

(2026-12-25: no - "PullWeapon" is a state group of whatever gun is being drawn, there the saved Hardballer; it says
nothing about the Berettas. draw-tests.md)

**The 64-body cap: not changed, design only.** Raising MAX_DEAD changes the Ck record, and every older save then
fails its size check. The way that keeps old saves: bodies past the first 64 go into an extra block behind the door
block (as the doors past 128 did: a tag and a count in tail.spare), read into a second list the replay walks after
ck.dead. What makes it more than an hour's work: CK_BODY, LAY / LAY_POS / LAY_WORLD (the staged ragdoll lay of
steps 1 and 2) and ragdoll_pose.rs's three Poses records are all sized MAX_DEAD and indexed by the body's place in
ck.dead, and the in-memory checkpoint (c47_checkpoint.bin) shares the record. A shortcut through the living list
(mark a body as a "dead" Live entry and kill it at the placement) skips the staged lay and the poses - a body
killed after step 2 has nobody to finish its ragdoll - so it was not taken. Test for it: C1_4, 70 characters killed
by the engine death path, F5, F9, count the dead (takes a full slot for ~5 min).

**Fixed waits: nothing changed** (section 4). The one cheap candidate, the 600 ms before a load starts, has been
there since saves v1 to let the mission run again after the pause menu closed, and the menu check it leans on is
cached for up to 300 ms; half a second of a 15 s load is not worth a new race there today.

**Final build (c47menu.asi built from 5e40d788, 16:13), C47_ALONE=0, one game at a time:**
test_saves_items PASS, test_saves_items_lost_drop PASS, test_saves_log_rebase PASS;
test_playthrough_messy --levels C1_4 three times: PASS, PASS, PASS (0 failed checks each; 16:32 - 17:05).
These three runs took other turns than the failing one (1 body at the save instead of 4, no loose Berettas made by the
load), so they show no harm from the day's changes, not that the Berettas are cured in the wild. The item counters
are only logged when the item counts differ; the next failing or near run will show them.
Passes with C47_ALONE=0 count; none of the failures above came from a run with it except the expected red sides.

Still open, in this order: the lost Berettas in the wild (watch the counters); MAX_DEAD = 64 (design above);
SV_LOADING 4's late message that restores after "failed"; the newest save by wall-clock time; the delayed post-load
steps that outlive their level; fixed waits (section 4).

## Evening, branch save-safety-1224: the open findings of a3-review2.md

- Finding 2 (failed rename): the older save stays in its slot until the new one replaces it in one step; archive\ gets a copy
  first (a failed save leaves that copy there). The player reads "Could not save" (also for an autosave and an overwrite).
  test_saves_rename_fail.py (c47menu_sv_skip 8192 = the rename fails).
- Finding 3 (loose-item check): 47's own pickups after a load are noted (the hook on his action queue, first_person.rs
  fpq_note -> saves.rs sv_note_pick); such an item is neither missing nor surplus. test_saves_items_picked_up.py: the old
  build ended with two R93s. Still open: an item a GUARD or a script takes in those seconds still counts as lost.
  With [Menu] CameraHooks=0 (troubleshooting) that hook is not installed, so pickups are not noted.
- Finding 1 (trap copy after a DataHeal repair): data_trap.rs trap_healed. test_data_heal.py's playtest game checks it.
- Finding 4 (raw patch sites): all eight go through vprot.rs; test_vprot_writes.py's KNOWN_OPEN is empty, OPEN_FAILS = True.
