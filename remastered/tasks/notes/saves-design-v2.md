# Saves v2: the whole-state snapshot model (lane 1, design for 1.1)

Status 2026-12-03: design. Code: `plugins/c47menu/src/saves.rs` + `checkpoint.rs` (branch `saves`).
Sources: `saves-research.md`, `re-saves-engine.md`, `walkthrough-c1_4.md` section 2, this session's notes in `saves.md`.

## 1. The model in one paragraph
A save is a snapshot of the things the mission can change, taken on the game thread at F5. A load does not rebuild
the level from the snapshot. It restarts the mission the game's own way (47 dies, then the briefing laptop restarts
the mission, or the menus do when there is no laptop). That gives a FRESH level in its start state. Then it plays the
snapshot back over the fresh level as a DIFF: everything that differs from a fresh start is put back, using the
engine's own operations where they exist (its Die native, pickup / drop / add messages, door open / close, script
state switches, scene-store setters). Anything not in the snapshot is as at the mission start: that is the rule for
deciding what must be captured.

## 2. What is captured (per category, with the v2 changes)
| # | category | captured now | v2 change |
|---|---|---|---|
| A | 47 | spot, facing matrix, health, armour, outfit name, inventory (template names + reserve ammo) | + **held item** (hero +0x4c) and hand (soup in his right hand); health re-checked after the level-start steps (1.5) |
| B | dead characters | unique group name + body spot / facing | + **body state** (1.2): ragdoll root pose, clothes-taken flag, hidden, dragged (and the position at the save, not the death spot) |
| C | living characters | spot, facing, script state name, script member block (ints / floats / character refs), alertness | + **walk / track routine state** (1.3): the path follower's target waypoint, speed, walking flag |
| D | doors | open / closed, locked (by name + local position) | unchanged |
| E | world items | template, parent group, local + world position | + hidden flag; the **level's own instance** for unique scripted items (1.4) |
| F | scene values | ints / floats that changed since the level start (objectives, Status*, RR_*) | unchanged |
| G | extras | blown outfits, sedated characters, the C1_4 LevelControl flags (+0x1d8 / +0x1d9), script time offset | per-level C++ state like the LevelControl one, as found by the walkthrough steps |

## 3. How it is restored (order, and why)
1. **Restart** (restart.rs / checkpoint.rs menu route). The curtain (loadscreen.rs) covers it (1.6: on by default, no
   laptop or start flash).
2. **WM_CK 1** (game thread, once the fresh 47 is in play):
   1. 47: placed, health / armour, outfit.
   2. Inventory: extra items removed; missing ones added. The level's own hidden instance is used if there is one
      (jade, poison), else the template; a unique item no template can make is picked up (SoupBowl).
   3. Every saved dead character is killed (Die native).
3. **WM_CK 2** (0.5 s later: the deaths have settled): reserve ammo; bodies to their saved spots (v2: pose / state).
4. **WM_SV 2** (place_living):
   1. Living characters: placed, then members, then the exact script state. Entry-replay guard: a state whose entry
      would replay a dialog / cut sequence restores its safe neighbour.
   2. v2 (1.3): **re-enter the walk routine** where the state's movement is engine-side, so path movement restarts
      from the restored spot.
   3. Extras.
   4. LevelControl flags.
   5. Doors.
   6. World items.
   7. Scene values.
   8. v2: the **held item** last (it needs the inventory settled).
   Characters go before doors and items because scripts read door and item state on their next frame. Scene values
   go after states, so a state's entry code can't overwrite them.
5. The curtain comes down when the plugin reports the load done.

## 4. Deliberately NOT restored (and what the player sees instead)
- Physics in flight: falling items, bullets, shell casings, ragdolls still moving, glass shards. They are at rest or
  gone after a load.
- Sounds and music mid-play: the level's music state restarts (1.6 asks for a mellow track over the curtain).
- A dialog mid-line or a cut sequence mid-play: resumed at its end state (DialogEnd / the state the sequence ends
  in). Its lines don't replay.
- AI perception memory: what a guard has seen or heard, beyond the script's own members and alertness. A guard
  that was searching resumes his saved state with a fresh memory.
- Timers inside a state's sleep(): the state restarts its body. The script clock is offset to the save's time, so
  time checks still hold.
- Particle effects, decals (blood, bullet holes).
- Anything a level keeps in C++ that no step has needed yet. These are found per level by the walkthrough
  per-step tests (1.8), then added as category G.

## 5. Tests (each sub-fix: a whole-state test written first, failing, then green)
A shared checker `tools/tests/saves_state.py` compares a snapshot taken right before F5 with one taken 8 s after the
load completes, and reports every difference. It covers:
- 47: spot, health, outfit, held item, inventory;
- every character: alive / dead, spot, script state, walking (moved > 50 cm in 8 s if it walked before the save);
- bodies: present, spot, clothes flag;
- doors;
- world items per template + hidden flag;
- scene values.
Tests use it in:
- 1.2: C1_2 / C1_4, kill + take clothes;
- 1.3: C1_4, Madam + Lei Ling + patrol guard;
- 1.4: giveall + dropped items; C1_4 jade / poison / soup;
- 1.5: respawn health;
- 1.8: the C1_4 walk, every step.

## 6. Added with the approval (coordinator, 2026-12-03)
- **Post-load diff report (A).** After every real load, the plugin compares the snapshot it loaded with the live
  state 8 s after the load ends. It uses the same fields as `saves_state.py`: 47's spot / health / outfit / held
  item / inventory, every character's alive flag / spot / state, bodies, world items per model. It writes the
  fields that differ to `load_diff_<time>.txt` beside the session log (the playtest Feedback folder), and the F12
  snapshot includes the last one.
- **F5 during a dialog or a cut sequence (B): DECIDED by the owner (2026-12-03): saving is BLOCKED.** F5 and the menu
  save show a short "cannot save now" message and do nothing. Autosaves / checkpoints skip too. So a save never holds
  a mid-dialog / mid-sequence state (the entry-replay guard stays only for older saves). Test: start a dialog / cut
  sequence, F5 -> no file + the message; after it ends F5 works.
  **Implemented** (saves.rs `scene_busy`, in `sv_save`): busy = any living character, 47 included, whose script
  state name contains Dialog / CutSeq / Cutscene. `test_saves_no_dialog_save.py` PASS (C1_4: the Madam's Dialog,
  Lei Ling's CutSeq_Ladder).
- (superseded) F5 during a dialog or a cut sequence: To decide by test (Smith, the dentist, Lee Hong's talks). The safer
  candidate is to snapshot the state the sequence ends in (the entry-replay guard already maps Dialog / DialogRun
  to DialogEnd), with a "not now" message only where no safe end state is known (a cut sequence mid-play). Then
  document the choice here.
- **Regression list** (each stays covered by a test that uses the checker):
  - the frozen patrol guard and Madam (C1_4 brothel; the report says C4_1);
  - bodies gone after a load;
  - the Uzi drop retry after giveall;
  - full health after a death restart;
  - the soup state (in hand, poisoned, served).
