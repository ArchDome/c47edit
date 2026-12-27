# scene-refs: scene ints that hold an object's number, over a load (2026-12-25, autopilot shift)

State: cargo check, the unit tests and the static test pass (12-25 17:00). **No level build, not run in a game.**

**Rule for new scripts:** a scene int that holds an object's number (iRefThis, Ref(), a guard, a body) is named `l<..>Ref<..>`: small l
first, "Ref" somewhere in it, e.g. `lRRSmithRef`. Then a load leaves it alone. Never store a count, a time or a yes / no under such a
name: a load would lose it. test_scene_refs.py checks both. After a load it is 0 until a script writes it again, so a state that a
load can enter anew writes it first.

## The fault (read from code; found by Antigravity's sweep, its 2ba13ed6)
- A load builds the level anew, every object gets a new number. `scene_restore` (saves.rs) wrote back every saved scene int
  except RefTab / `l..Ref..` names and values that name an object of the fresh level. An old number names nothing there, so it was written back.
- 20 of our scene ints and 12 of the game's hold an object under another name.
- Only values that differ from the level's start (baseline, about 2 s into the mission) are saved. So real, by reading:
  - `RR_Escorter` (C1_4): a save in mid escort; after the load nobody can clear it for up to 90 s, no guard warns a trespasser.
  - `RR_SmithRef`, `RR_SmithShooter` (C1_4): a save while Agent Smith runs; guards look for a dead number: nobody shoots, nobody curses.
  - `RR_StBodyLast`: the body found last can be counted twice. `RR_ChatSeek` / `RR_ChatReply` / `RR_LureBy`: some seconds only.
- Probably **not** real although reported as high: the waiters (`RR_WaiterA/B`). They register in their first state, before the
  baseline, so the values are normally not in the save. The same goes for the game's own C1_4 points (rHQPanic1..6, rGQBalcony, ...).
  They are in the list all the same: writing such a number back is never right.

## The fix
- `plugins/c47menu/src/scene_ref.rs`: the name rule, with the list. `engine_ref` asks it. Saves of older builds are helped too
  (the file is not changed, the number is not written back). No renames, so nothing changes for the open C1_4 branches.
- `rr_trespass.py`: both escort states write `RR_Escorter` again when entered, since a load enters them anew and the old number is gone.
  Smith needs nothing: a load enters `Leaving` anew and that writes `RR_SmithRef` first.
- `tools/tests/test_scene_refs.py` (static): every object our scripts or the clean ones store has a covered name, and no count
  stands under a listed name. `--old` fails with 28 of our lines and 13 of the game's. `--root <checkout>` checks another tree: c14-all,
  basement-shift, c2-2-suit, a3-bridge, jungle-truck, owner-1225, footstep-turn, mansion-patrols and lei-gate all pass with this list.

## Left
1. `build_mod.py`, compile_check C1_4.
   Merge check: clean with a3-save-state, a3-bomb-save, owner-1225; with draw-save, garden-route and c14-all only the test list in
   test_plugin_units.py clashes: keep both sides.
2. In game: test_saves_scene, test_saves_c1_4, test_trespass / test_smith_escape. No game test makes a save in mid escort yet:
   F5 in RREscortFollow, F9, then `RR_Escorter` must be the same guard's new number and 0 once he is done.
