# Saves engine research: what "the whole state" is in C47, what saves.rs misses, a full-rollback design

For the saves session (FIXES 007: "Save/load must roll EVERYTHING back ... progress talking to Madam, following Lei
Ling to her room: after a load Lei Ling is back with Madam"). That level is **C1_4** (Lee Hong), not C4_1 (C4_1 is the
jungle). Game-free research 2026-12-03 (Claude nonlethal): gsc.dll / HitmanDlc decompile, the C1_4 scripts
(`tools/scratch/c1_4src/`), saves.rs as in the `saves-007` worktree (d73aa86 + its uncommitted IntMembers change),
and the playtest 007 session log. Nothing here was run in the game. Marks: **V** = read in code or the log,
**I** = inferred, **?** = to measure.

## 0. Short answer

1. **What the owner saw (V, playtest 007 log, 21:59-22:01):** the save was made at 21:59:37 while Lei was in
   `EscortHitmanToLadderWait` (she had already talked to 47 in her room). After the F6 load, 47 is put back near the
   saved spot (22:01:19). But **no script state is restored**: Lei prints `WaitForCustomers called by StartingPoint`
   and nothing else until the owner talks to Madam again at 22:01:40. Then `BrothelMadame: IdleOriginal > DialogRun >
   DialogEnd`, and `Concubine: WaitForCustomers > EscortHitmanToRoom`: the whole Madam / Lei chain starts over.
   A restored state would have printed `LEI: doing EscortHitmanToLadderWait`, because every Lei state starts with a
   print.
2. **Three gaps explain it.** Each one alone would break this scene.
   - **(a) Int members were not written back** (007 build): Madam's `iHitmanDialog` (0..3), Lei's `iPositionState`,
     `iDialogState`, `bOverrideNeutralStuff` and `bDialogMode`. The saves session's uncommitted `IntMembers` change
     (small ints -1..0x100) covers these.
   - **(b) Lei's state switch never happened, cause unknown.** `exact_state` runs only when `mem_restore` returns
     true. When it returns false, `restore_state` maps only alert states, so a civilian like Lei gets nothing.
     Candidates, cheapest check first:
     1. Her data block is larger than `MEM_MAX` (2048), so `mem_capture` stores 0 bytes and `mem_restore` fails.
        Neutral → Man → Being carry many members plus std::strings (DialogPrefix and others); guards fit.
     2. WM_SV 2 (`sv_place_living`) never ran or gave up (SV_ERR 9 after ~25 s of `hero_ids_ok` failing). In that
        case doors, items and scene values were also not restored, while WM_CK 1 had already placed 47.
     3. Her saved state name does not match any name in her VM's state table.

     One run of `test_saves_c1_4` with prints settles it: `c47menu_sv_members` (characters restored),
     `c47menu_sv_states`, SV_ERR, and Lei's `mem_block` size.
   - **(c) Engine-side state outside the VM.** "Can talk to her" is an engine action object, not a script variable
     (section 1.3). Copying memory cannot restore it, and Madam's `rDialog` handle from the fresh level stays live.
     So after a load Madam offers "Talk" again even when her ints are right.
3. **Objectives are not saved at all.** `ObjectiveCompleted` writes the global table `lGlobalStatusReftab`, not the
   scene store saves.rs walks. Re-killing with the `Die` native skips OnDead, so a load loses e.g. EliminateLeeHong
   and FindSafeCombination on the laptop debrief (re-objectives.md). Also lost: the kill table, LevelControl's body
   counter (+0x14c) and its own fields, and the scene **bools** `b<Name>`. scene_walk keeps only int and float types.
4. **Recommended design (section 3):** keep the "fresh level + apply a snapshot" route, but restore each script
   actor in a fixed order:
   1. members
   2. engine side effects re-done through the script API (dialog action, door protection, item owner, look-at)
   3. state
   4. an "entry-replay guard" for states whose first lines send messages, play cut-sequences or push music

   Add the objective table, LevelControl and scene bools to the snapshot. Full VM-image restore (instruction pointer,
   stacks, waits) is possible in principle (section 1.1) but risky; keep it for later.

## 1. Where state lives

### 1.1 A script actor (gsc.dll VM object = track-link object +0xa43) (V unless marked)

Offsets are on the VM object. switchState is 0xfc1c55e and set-state-name is 0xfc1c4c5. The run loop is
0xfc16efe; its prologue starts at the 0xfc194xx labels.

| field | what |
|---|---|
| +0x51 / +0x59 | state records (+0 code offset, +4 id) / count. switchState looks the id up here; an unknown id throws "switch state not able to find" |
| +0x5d / +0x65 | name records (id, name) / count. +0xb9 = the current state's name (what saves.rs saves) |
| +0x75 | current state record |
| +0x95 | the current state's `UnknownEvent` handler (looked up on every switch) |
| +0xce | buffer object: the bytecode (+0xd3 = begin) |
| +0xdb | buffer object: the member block (+0xe0 / +0xe4 begin / end; saves.rs `mem_block`) |
| +0xc2 / +0xca | offsets of std::string members / count |
| **+0xe8** | **instruction pointer** (code begin + state id at a switch) |
| +0xf0 | frame base: a negative operand is relative to it, so state locals (fDist, fEndTime...) live on the VM stack, not in the member block |
| +0x29 | operand / local stack (5-byte entries: value + type byte) |
| +0x35 / +0x3d | handler / call stack (5-byte entries) / depth; switchState pops all of it |
| +0x25, +0x31 | wait bookkeeping, cleared by switchState (I: +0x31 = the event a `waitForEvent` waits for) |
| +0xff | run mode: 4 = blocked (waiting for an event), 5 → 1, 0 = ? |
| +0xfb | float wake-up time: the loop runs only when runtime+0x6e vfunc 4 (the clock) ≥ +0xfb. This is how `Sleep` works (I) |
| +0xf9 | "running now" flag. A switch while running is deferred into +0xbd |
| +0x113.. | saved copy of the 11 dwords from +0xe8 (IP and friends) while an event handler runs (0xfc1ca54 enter / 0xfc1ca9d leave). A switch requested inside a handler is applied when it ends |
| +0x19 | instructions per tick |

So the complete runtime of one script is: member block + current state + IP + operand stack (locals) + handler stack
+ wait mode / time / event. saves.rs saves the first two. It restarts the state from its first instruction, so
**locals reset and the state's entry code runs again** (section 4).

gsc also has a **program serialiser**: 0xfc1cc9b, with size 0xfc1caf5 and I: loader 0xfc1cff2. It writes the code,
the member block, the state / name / handler tables and a few header words (+0x79/+0x7d/+0x81/+0x95/+0xa5/+0xa9/
+0xad). It does **not** write the IP, stacks or waits. It looks like the compiled-script cache, not a savegame (I).
C47 has no hidden savegame code to switch on.

The **wait clock** is runtime+0x6e vfunc 4, not the `System.GetTime` native that saves.rs reroutes (I: both read
engine time). A future full-VM restore must rebase +0xfb the same way SV_TOFS rebases GetTime.

### 1.2 Mission progress (V)

| store | holds | saved by saves.rs? |
|---|---|---|
| scene store ([sysi+0x59] vfunc 0x30) ints / floats | `StatusSafeCombination`, `KnowsSafeCombination`, `HitmanKnowsOfCIA`, `StatusHong`, `StatusJade`, `StatusSafeLocation`, RR_* | **yes** (values changed since level start) |
| scene store **bools** | `b<object name>` = "died" (LevelControl ActorDeadRef 0xfd07180, store vfunc 0x5c) | **no**: scene_walk keeps only TY_INT / TY_FLOAT. Find the bool type id (? EngineData near 0xff97b48) and its setter |
| global store ([sysi+0x59] vfunc 0x2c) `lGlobalStatusReftab` | objective list: name + localised "Accomplished" text | **no**. Read with 0xfd23720 Serialize (fastcall buf/size); write back with 0xfd238e0, or with SetObjective 0xfd07530 per name |
| global `lGlobalKillsReftab` | kills per iDNACode (the laptop's kill fee) | **no** (same blob) |
| LevelControl (per-level class, vtables in re-objectives.md 3) | +0x144 mission state, +0x14c body count, +0x148 objective counter, +0x1ce/+0x140 MissionTimeout (C1_4 arms it when HerbShopOwner / CIA dies), +0x3d0/+0x3d4 respawns, per-level counters (C1_2 +0x1d9 bodyguards left, C1_3 +0x24f) | **no** |
| hero's dress | `strHitmanDress` | yes (Ck.dress) |

### 1.3 Engine objects that scripts change through natives (V for the calls, ? for exact fields)

Dumping memory cannot capture these. Each has to be re-done through the same native or message.

| thing | how a script changes it | C1_4 example |
|---|---|---|
| "Talk" offer | being.sdl `EnableDialog` = `TrackLinkObj.AddAction(Talk, ..., "StartDialog", ref, 230)`, handle kept in member `rDialog`; `DisableDialog` = `RemoveAction(rDialog)` | Madam's case 2 and `HitmanTalkedToLing`; Lei's WaitingInRoom / ladder |
| door lock / protection | messages `ForceLock 0/1`, `ProtectStart` / `ProtectEnd` (Doors.cpp lists the protector) | Lei.StartingPoint locks the backyard door and protects 3 kitchen doors; DialogInRoom unlocks; CutSeq_Ladder unprotects. saves.rs door_restore writes +0x1d "locked", but not the protector list (?) |
| item owner | `Item.SetOwner(ref, item)`, `Item.CreateItem` | Lei creates `SafeCombination`, owns it, then gives it to 47 (DialogOtherSideRoof) |
| path / walk goal | `WalkToRefLocation`, `RunToRefLocation`, `RemovePath`, finished → `OBS_PathFinished` event | every Escort* state |
| look-at / facing | `LookAt`, `SetFacing`, `LockFacing` | Lei |
| cut-sequences | `SendCommand(rCS, "CutSequence_Start")` → `CutSequence_End` event | CutSeq_Ladder, PlayCutSeq_GoodBye |
| music stack | `Sound.PushMusic` / `PopMusic` | CutSeq_Ladder |
| other actors' states | `SendCommand(Lei, "GoToRoom")`, `"HitmanTalkedToLing"`, `rGuardRoof "ContinueWalking"` | Madam → Lei; Lei → Madam; Lei → the roof guard |
| damage multipliers | `SetDmgMult` | Lei.StartingPoint (fresh level sets it again, fine) |
| bodies / ragdolls | checkpoint replay (`Die` + vfunc 0x5a0) | saves.rs |

## 2. C1_4: the Madam / Lei chain and what each gap does

Script flow (C1_4_Madame.sdl, C1_4_Lei.sdl, line numbers from the clean install):

1. **Madam** (`iHitmanDialog`, `bDialogMode`): Talk → `Dialog` picks Welcome1/2/3 by `iHitmanDialog` 0/1/2 →
   `DialogRun` (being.sdl). At 2 she disables her Talk. `DialogEnd` sends **`GoToRoom` to Lei**, walks to her room
   and idles.
2. **Lei**: `GoToRoom` → `iPositionState = 0`, `EscortHitmanToRoom`. She walks to `rRoom` and waits
   (`EscortHitmanToRoomWait`, 20 s) or gives up and walks back to `vOrigin` (`...Failed`), until `OBS_PathFinished`
   → `iPositionState = 2`, `WaitingInRoom` (EnableDialog).
3. Talk in the room → `DialogInRoom`: sends `HitmanTalkedToLing` to Madam, unlocks the backyard door,
   `iDialogState = 2` → `DialogEnd` → `iPositionState = 1`, `bOverrideNeutralStuff = true` →
   `EscortHitmanToLadder`.
4. At the ladder: `iPositionState = 3`, DisableDialog, `WaitingAtLadder`. A fence `CheckInsideEnter` →
   `CutSeq_Ladder` (cut-sequence, music, unprotect doors, roof guard continues) → `iPositionState = 4` → backyard.
5. Talk → `DialogOtherSideRoof`: SafeCombination to 47, `KnowsSafeCombination = 1` → `DialogEnd` case 3:
   `ObjectiveCompleted FindSafeCombination`, `StatusSafeCombination = 1`, goodbye cut-sequence, runs off,
   `DoNothing`.

What a correct load must bring back, and what saves.rs (saves-007 + IntMembers) does:

| item | needed | now |
|---|---|---|
| Lei / Madam position | place | yes (if WM_SV 2 ran) |
| `iHitmanDialog`, `iPositionState`, `iDialogState`, bools | members | yes with IntMembers (not in 007) |
| `vOrigin`, `fLookTime*` | floats | yes |
| `rRoom` (= BrothelPosition ref), `rSafeCombination` | refs to non-characters | kept as the fresh level set them: correct, because StartingPoint sets the same things |
| **Madam's Talk offer (`rDialog`)** | RemoveAction if the saved rDialog = 0 | **no**: the fresh action stays, rDialog keeps the fresh handle |
| **Lei's Talk offer** | AddAction if the saved rDialog ≠ 0 (WaitingInRoom, backyard) | **no**: the fresh level starts her without one |
| Lei's state | exact switch | in 007 it did not happen (gap b) |
| backyard door unlocked, kitchen doors unprotected (after the ladder) | door messages | lock yes (door_restore); protection no (?) |
| SafeCombination with 47 | item owner | 47's inventory replay re-adds a template, but Lei's created one stays hers (?) |
| `FindSafeCombination` done | objective table | **no** |
| Madam in `DialogEnd` at the save | must not re-send `GoToRoom` | **re-sent** by an exact restore. It resets Lei to `iPositionState = 0` / EscortHitmanToRoom even if she was further on |
| Lei in `CutSeq_Ladder` / `PlayCutSeq_GoodBye` at the save | must not replay | **replays** the cut-sequence and PushMusic |
| Lei's walk | fresh path to the goal | yes: re-entering an Escort state calls Walk/RunTo again |

## 3. Design: full rollback

### Option A (recommended): fresh level + per-actor snapshot, restore in order

Keep the restart route (the only safe way to a clean world, saves.md). Snapshot per script actor:

1. name, matrix, position (as now)
2. member block (as now) + **the decoded meaning of handle members**: for `rDialog` store "had a Talk offer"
   (saved ≠ 0), not the number. Generic rule: any member that is an engine object made during play (action, path,
   created item) is stored as a flag or name and re-created through the API.
3. the state name (as now) + the **state it came from** (for the entry-replay guard)
4. animation and look-at are not saved: the state re-issues them

Global snapshot: scene ints / floats (as now) **+ scene bools**, the objective + kill blob (0xfd23720 → write back
0xfd238e0 or SetObjective per entry), LevelControl +0x144/+0x14c/+0x148/+0x1ce/+0x140 and the per-level counter,
doors (+ protector list), world items + **owners**, bodies (as now), 47 (as now).

Restore order on the game thread, after the replay (47, kills, bodies) and once `hero_ids_ok`:

1. scene values + bools, objectives, LevelControl fields (scripts may read them on their next tick)
2. per actor, in two passes so cross-references resolve:
   1. all members (`mem_restore`, with untag)
   2. engine side effects from members: `rDialog` flag → call the actor's own `EnableDialog` / `DisableDialog`. The
      cheapest way is to switch to a tiny helper state; the generic way is a VM call of the script function by name.
      Look-at off (the state re-issues it).
3. per actor: the exact state, **unless its entry has side effects** (guard table below). Then use the safe
   neighbour:

   | saved state | restore as | why |
   |---|---|---|
   | Madame.DialogEnd | Madame.IdleOriginal (+ place at her room) | DialogEnd re-sends GoToRoom |
   | Lei.CutSeq_Ladder | `iPositionState = 4`, run to `rPosSafeBackyard`, then WaitForCustomers (= the end of CutSeq_Ladder: unprotect doors, ContinueWalking to rGuardRoof) | no cut-sequence replay, no PushMusic |
   | Lei.PlayCutSeq_GoodBye | DoNothing at `rPosExit` | goodbye already given |
   | *.DialogRun / Dialog / Dialog* (mid-conversation) | the state before the dialog, with the dialog's effects not applied (= roll back to before the talk) | DialogPrefix etc. are strings (not restored) and the lines can't resume mid-way |
   | Escort*Wait / *Failed | the matching Escort* state | the 20 s timer (a local) restarts anyway |

   A general rule instead of a per-level table: **if the save happened inside a state whose code sends a message,
   starts a cut-sequence, pushes music or changes an objective before its first wait, restore the state that state
   leads to and apply its effects from the snapshot**. Building the table automatically means a static pass over the
   compiled states: list the natives each state calls before its first wait opcode. That is possible from the VM
   tables in 1.1.
4. doors, items (as now). Restore SetOwner for created items: SafeCombination owner = 47 if 47 had it.

Effort: IntMembers (doing) + gap (b) diagnosis ½ day; rDialog + objectives + scene bools + LevelControl 1-2 days;
entry-replay guard with a hand table for C1_4 ½ day, general static analysis 2-3 days; per-level checks of the other
scripted chains (C1_3 police chief, C2_1 Ivan / stripper, C3_1 bomb, C4_1 chief) 1 day each, test-driven.

### Option B: replay (record the player's inputs or the scripts' messages, play them back fast)

Record every script-visible event since the mission start (StartDialog, OBS_*, CutSequence_End, message sends, kills)
and feed them again to a fresh level at high time scale. This is exact only if the game is deterministic. It is not:
`System.Random` in nearly every idle, physics, frame-rate-driven paths. A load would also take as long as the
replayed part (minutes at max time scale). **Not recommended**; it would need a seeded RNG hook and a fixed-step mode.

### Option C: full VM image (IP, stacks, waits) + engine objects

Restore +0xe8/+0x29/+0x35/+0xff/+0xfb as well, so a script resumes mid-state exactly where it was. This needs every
engine object a stack slot or member points to (paths, actions, cut-sequences, the anim being waited for) to exist
with the same identity, and the pending event that would wake a blocked VM (+0xff = 4) must happen again.
Unreal-style (below), but C47's world objects are not serialisable, so the waits break. Later at best.

### How other games do it (I: general knowledge, not checked in code here)

- **Unreal Engine 1/2 (Deus Ex, Thief 3):** a save serialises the whole level package: every actor's properties and
  its UnrealScript state, including the latent-code position (the state's code offset + the latent action such as
  Sleep or MoveTo). Load = deserialise the object graph, no level restart. This is Option C, made possible because
  every object is a UObject with a serialiser.
- **Thief 1/2 (Dark Engine):** the world is properties + links in a database. A save writes the changed properties
  and links of every object, including AI mode / goals. Whole-state, data-driven.
- **Later Hitman titles (Contracts, Blood Money):** saves limited by difficulty, made anywhere. They store the full
  scene state like the Unreal approach (I). Contracts' C02-1 is a remake of C1_4, worth comparing if its save code is
  ever read.
- **Engines without serialisation:** checkpoint saves at authored points (state small and known), or "restart + apply
  deltas", which is what saves.rs does. The usual lesson is to save meaning, not memory: flags and names re-applied
  through the game's own API, exactly as rDialog shows.

## 4. Risks

- **Mid-conversation:** dialog lines, camera and HitmanDisabled (scene int) are in flight. Restore to before the talk
  (the table above) and make sure `HitmanDisabled` is 0 after a load (it is a scene int: a save during a dialog keeps
  1 → 47 frozen; force 0).
- **Pending messages / deferred switches:** messages queued in the engine at the save, and a VM's +0xbd pending
  switch, are lost. Losing one is fine when the target state is restored; a lost `GoToRoom` with Lei still in
  WaitForCustomers is exactly the 007 symptom.
- **Timers:** state-local timers (`fEndTime`) restart; member timers are rebased by SV_TOFS; VM Sleep (+0xfb) is not
  saved, so the sleep restarts (harmless, at most one sleep length late). MissionTimeout (LevelControl +0x140) must be
  saved and rebased, or a load during C1_4's 120 s fail countdown cancels the fail.
- **Cut-sequences:** never restore into one (table above). They also move 47 (Lei's goodbye places him) and lock
  input.
- **Physics:** dropped items land at 47's feet (saves.md known limit). Dragged bodies: the body is replayed where it
  lay at the save; a body being dragged at the save must be dropped first (check the drag state in hero state bits
  0x200000, re-animation.md / movement) or the replay has to re-attach it (no API known).
- **Ref identity:** objects made during play (created items, actions, paths) get new refs in the fresh level. Never
  write raw refs; map them by name or re-create them (saves.rs untag already does this for characters).
- **Order:** an actor whose state sends a message to another must be restored after the receiver has its members,
  or the receiver's handler runs on fresh members (Madam → Lei). Two passes (members for all, then states) avoid it.
- **Script versions:** a save made with other script patches (rr_* features toggled) has another member layout:
  mem_restore already refuses on a size mismatch, but same-size different-meaning is possible. Store a hash of the
  level's script set in the save header.

## 5. Tests to run (game slots)

1. `test_saves_c1_4` extended (gap b): drive Madam's 3 dialogs and Lei to her room with
   `c47menu_sv_set_state` + member writes (or StartDialog messages), F5, F9. Print `c47menu_sv_members`,
   `c47menu_sv_states`, SV_ERR, Lei's and Madam's `mem_block` size and their state names before and after. Pass:
   Lei in the saved state with `iPositionState` as saved; Madam's iHitmanDialog = 3 and **no Talk action** on her
   (count actions near her, or `rDialog == 0`).
2. Same, saved while Madam is in `DialogEnd`: after the load Lei must not go back to EscortHitmanToRoom (the
   entry-replay guard).
3. Objectives: complete FindSafeCombination (or send `ObjectiveCompleted`), F5, F9 → the 0xfd23720 blob still says
   Accomplished.
4. Regression: `run_all.py saves saves_alert saves_doors saves_items saves_scene saves_members saves_respawn
   checkpoint`.

Log suggestion: playtest.rs should log `save slot N` / `load slot N` / `load result SV_ERR` / `states restored n`
lines. The 007 log shows the F6 keys but not what was loaded or whether WM_SV 2 ran, which is why gap (b) is still
open.
