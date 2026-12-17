# Saves research: what a load must roll back, and a proposed complete design (2026-12-03)

The owner (playtest 007): "a load must roll EVERYTHING back". In C1_4, after a load Lei Ling stood with the Madam again
and the mission progress was gone, and a load after killing Lei Ling crashed. This note covers:
- how this engine keeps mission state;
- what the saves keep today and what they miss;
- how other games save;
- a design for complete rollback, with what is done now and what comes next.

## 1. How C47 keeps mission state

There is **no in-mission save in the engine**.
- `Hitman.sav` (HitmanDlc 0xfd24dd3 and nearby, strings `CurrentSavegame`, `LevelSave`, `Credits`, `Weapon`,
  `Clothes`) is the profile: per level only credits, weapons and clothes.
- No object has Save / Load virtual functions.
- Hitman 2 and later added a serializer; Glacier 1 at the C47 stage had none.

So a save has to read the state out of the running level, and a load has to put it back into a **fresh copy** of the
level. The fresh copy comes from the game's own restart: 47 dies, the death screen, the laptop, OK. Switching the
scene directly ends the process.

The state lives in these places:

| Where | What | Kept by the saves? |
|---|---|---|
| Characters (track-link objects, vtable VT_TLO) | position / matrix, alive / dead (+0x76e), health | yes: living placed, dead killed + bodies placed |
| Each character's gsc script VM (`[t+0xa43]`) | the current **state** (name at vm+0xb9); the state is a coroutine, so where it is inside its code (sleep, wait loop) is not reachable | the state name (ExactStates: switchState to the exact state, which runs from its start) |
| | **member variables**: the data block `[vm+0xe0, vm+0xe4)` | floats + refs to characters (v6); **small ints since this change** |
| | members that are refs to objects made during play (`rDialog` = the Talk action, items, paths) | no: they name another object in a fresh copy |
| Scene store (`Com.SetSceneInt` / Float) | mission progress shared between scripts (`KnowsSafeCombination`, `StatusSafeCombination`, `RR_St*` rating stats, `RR_AlertLevel`) | yes: every value that differs from the fresh level's start |
| Engine-side per-character state set by natives | dialog actions (AddAction / RemoveAction: the "Talk" prompt), the path being walked, the animation, LookAt, damage multipliers | no (a state switch re-runs its setup, e.g. WaitingInRoom calls EnableDialog) |
| Doors | open / closed / locked (ForceLock) | yes (v3) |
| World items | dropped / picked up items, by template | yes (v4; the exact spot of a dropped item: not yet, see saves.md) |
| 47 | position, health, armour, outfit, inventory, ammo | yes |
| Plugin memory | blown outfits (alert.rs), sedated (sedative.rs) | yes (on branch saves-profiles) |
| Script time | System.GetTime restarts with the fresh level | rebased (v6) |
| Cutscenes / dialogs in progress | the Dialog object, a running cut sequence | no: a save in one restores the state that started it |

## 2. The C1_4 cases

**The crash: fixed in d73aa86.**
- Cause: C1_4 has a track-link object named "Hero" (not 47) with no skeleton block. The save listed it as a living
  character, and the load moved it (vfunc 0x5a0). The IK matrix update then read through the null `[t+0x1f6]`
  (HitmanDlc 0xfdb4b3e) and the game ended.
- Scope: this hit **every** load in C1_4, not only after killing Lei Ling.
- Fix: such objects are neither saved nor moved.
- On the same restart route, two more fixes:
  - The laptop's power press is repeated when no "restart?" box opens. C1_4's laptop ignored an early press, and the
    restart then waited until it gave up.
  - The time budget is 180 s (was 60 s).

**Lost progress with Lei Ling and the Madam.** Their progress is script ints and engine flags:
- Lei Ling: `iPositionState` (2 = in her room, 1 = on her way to the ladder), `iDialogState` (which conversation is
  done: DialogEnd switches on it), `bDialogMode`, `bOverrideNeutralStuff`.
- The Madam: `iHitmanDialog` (0..3: Welcome1..3), `bDialogMode`. The "HitmanTalkedToLing" event turns her dialog
  off.
- Before this change, a load wrote none of these ints back. A state that reads them (DialogEnd, Idle) then went the
  fresh level's way: `iDialogState = 0` leads nowhere, and the Madam could start her welcome again.
- After a load from inside a conversation, ExactStates puts Lei into the dialog state, which ends at once into
  DialogEnd. With `iDialogState` lost, she went back to her start routine.
- If the load's place-living step gave up (SV_ERR 9 after 25 s while 47 was not ready, a busy PC; or the crash
  above), nobody is placed and Lei is back at her start spot "with the Madam". That fits the owner's report too.

## 3. How other games do it

There are two families.
- **Full snapshot (serialize every object).** Hitman: Contracts and Blood Money (Glacier 1.5) save every entity
  through its own save / load functions: AI, scripts, the scene's variables, cutscene positions. The design also limits
  saves per difficulty (BM: Rookie 7, Normal 2, Expert 1, Professional none), and a load rebuilds the level, then
  restores every object. Most modern games work this way: a component writes its own state; IDs are stable across
  loads; references are saved as IDs and resolved after all objects exist ("two-phase load").
- **Checkpoint + replay / re-apply.** The level is rebuilt from scratch and a log of facts is applied (who is dead,
  which doors are open, which triggers fired). Many console action games do this with checkpoints at fixed
  points, where few scripts are mid-sequence.

C47 forces a hybrid: a fresh level (as in the checkpoint family), then as much object state as can be read and
written safely (as in the snapshot family).
- The rule both families share: **save facts, not engine handles.** Refs and handles are re-resolved by stable
  names; anything engine-internal is rebuilt by running the owner's own setup code (here: the script's state entry).

## 4. Proposed complete design (what to keep, by layer)

1. **Facts by name** (have): who is dead / alive, positions, doors, items, scene ints, 47.
2. **Script state** (have, improved): the exact state name, then the members:
   - floats, and refs to characters (by name tags);
   - **small ints (-1..0x100), when the fresh value is small too** (this change: `[Saves] IntMembers=1`). The
     probe `tools/scratch/int_members_probe.py` (two fresh C1_4 games, then play) shows the ints that change:
     - bools / enums / stage counters: Lei 0x2ec = 2, 0x2fc = 1; the guards' 0x3b4 / 0x4c0 / 0x51c in 0..4;
     - climbing words (0xd8, 0x500, 0x548...: ~0x130 3 s in, then thousands; engine sequence numbers);
     - heap-like values.
     The size test keeps the first and leaves the other two.
3. **Engine-side effects of script calls.** These are re-made by running the state, or need their own handling:
   - dialog availability: save whether `rDialog != 0`; on load, call the script's own DisableDialog / EnableDialog
     (the gsc VM can run a script function by name) when it differs. Next.
   - paths: a state that walks restarts its walk (WalkToRefLocation in its entry); fine.
   - one-shot commands to doors (ForceLock): the door restore covers them.
   - objectives (`ObjectiveCompleted`): the rating's objective table is re-read; the mission's own objective flags
     need a check (C1_4 FindSafeCombination). Next.
4. **In-flight sequences** (dialog lines, cut sequences): don't save in the middle; save just before or just after.
   - F5 during a conversation should wait until it ends ("Saving after this conversation"), or save the state
     before it (the dialog's DialogEnd target).
   - A cut sequence's MustFinish flag blocks saving already; the curtain covers the load.
5. **Order on load**, already like a two-phase load:
   1. fresh level;
   2. 47 placed, kills, items;
   3. ammo, bodies;
   4. living placed + members + states;
   5. doors, world items, scene ints;
   6. plugin memory.

   Characters are always matched by name, never by handle.

## 5. Rating / SA stats on load

They roll back. Every stat is a scene int `RR_St*` (rating.md), and the scene restore writes the values of the save
over the fresh level's. The replay's kills run the Dead state again, but the scene values written after them win.
test_rating_saves covers F5, kill, F9 (count back). Plugin-side baselines (rating.rs DEAD_BASE, objectives) re-sync
per level copy.

## 6. Seamless load (owner, 007) - design, not built yet

- **Curtain.** Hold the black "Loading" curtain from the key press until sv_place_living is done. Today it covers
  ck phases 1-3 only, so the fresh level shows for a moment before WM_SV 2. That means phases 1-4 plus SV_LOADING
  != 0.
- **No laptop screens.** restart.rs already presses through the death screen and the laptop (power, OK) by itself.
  The briefing laptop of the fresh level still waits for the player's power press. Press it from the load
  (button_named "ButtonPower", once the fresh level's laptop is up and CK_PHASE == 1, RS_STATE == 0). The test
  presses it today.
- **Sound.**
  - Mute the laptop's sounds and music while the curtain is up: the engine's master volume, or the sound mixer's
    music channel.
  - Play a mellow track through waveOut from the plugin (a WAV from the owner's pick in J:\GameDev\C47\music-preview),
    fading out when the level shows.
- **Spinner.** A spinning Silverballer symbol bottom right on the curtain: a small RGBA texture (made at build time
  from the HUD icon) drawn rotating in ck_curtain.
- restart.rs is locked by the ui session (comms/LOCKS.md); the briefing press can live in checkpoint.rs, as the
  re-power does.

## 7. From the RE session (re-saves-engine.md, branch nonlethal 3d4aa3b) - next steps

- The owner's 007 log: the load at 21:59 placed 47 but **no script state came back**. Lei Ling printed only
  "WaitForCustomers called by StartingPoint". So her exact state was not switched. `exact_state` runs only when
  `mem_restore` returned true. Find out which of these blocked it (test_saves_c1_4 with her state forced into
  EscortHitmanToLadderWait + `c47menu_sv_states`):
  - a member block bigger than MEM_MAX (2048) or of another size;
  - WM_SV 2 never ran (hero_ids_ok put off until SV_ERR 9);
  - a state-name mismatch.

  Then let ExactStates run without members too (state names alone are safe; members are the risky part).
- Dialog availability: call the script's own EnableDialog / DisableDialog from a saved "rDialog != 0" flag (§4.3).
- Not saved yet:
  - objectives (lGlobalStatusReftab, HitmanDlc 0xfd23720 / 0xfd238e0);
  - the kill table;
  - LevelControl +0x144 / +0x14c / +0x140;
  - scene bools `b<Name>` (the scene walk takes ints and floats only?).
- Exact restore re-runs a state's entry code. Madam.DialogEnd sends GoToRoom again; Lei's CutSeq_Ladder / GoodBye
  replay the cutscene and its music. A guard table of states to map to their follow-on state is in that note's §3.
- The VM runtime layout (IP +0xe8, stacks +0x29 / +0x35, waits +0xff / +0xfb) would allow resuming INSIDE a state.
  That is the "full snapshot" end of the design; risky, last.
