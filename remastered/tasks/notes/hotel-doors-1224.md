# Doors in a save: the hotel (branch hotel-doors-1224, 2026-12-24)

Follow-up to finding 1 of review-1224.md. Test: `tools/tests/test_saves_hotel_doors.py`; probes: `tools/scratch/hotel_door_ident.py`
(what tells doors apart), `tools/scratch/hotel_door_backref.py` (many loads in a row).

## What was wrong (seen in the game, C3_1, plugin of swarm-next d46ee45b)
1. A save held 128 of the 241 doors. An unlocked and opened door past the 128th was shut and locked again after the load.
2. Worse, and not known before: the hotel's rooms are copies, so only 85 of the 241 doors have a name + local place of their
   own (93 different ones in all), and the heap order, which decided between namesakes, is another one in every copy of the
   level. A save and a load with nothing touched left 31 locks on other doors than before (64 locked before and after, but
   other rooms). Doors among the first 128 were hit as well: three runs, 28 / 9 / 33 doors wrong after a load.

## The fix (saves.rs)
- A door is now told apart by name + local place + the names of the groups it hangs under (its path: double door / room /
  floor zip / ROOT), kept as a 32-bit hash. All 241 differ, and they are the same in every copy of the level. (The
  geometry's object-table index is not: 1 of 241 the same after a load.)
- File: the old block of 128 doors stays where it is. New at the very end, after the ragdoll poses: a path hash per door, then
  the doors past the 128th. Tail words spare[6] = "47DR", spare[7] = number of doors. VERSION stays 6.
- `[Saves] AllDoors=0` = the old way (the test's red side).

## Old and new files
- **Old save, new build**: no "47DR" word, so the old rule runs unchanged: the file's 128 doors by name + place against the
  level's first 128 in heap order. That includes its faults: in the hotel an old save still puts locks on wrong rooms.
  The file does not say which room a door was in, so this cannot be put right afterwards. A new save made after it is right.
- **New save, old build**: see "Checked".
- A new file whose door block does not read (cut short, over 1024 doors) falls back to the old rule.

## Checked
- Hotel test, plugin of d46ee45b: FAIL (later doors, locks, open doors). With the fix: PASS, 0 of 241 locks and 1 door (a
  guard) off after the load.
- A save written by the d46ee45b plugin, loaded by the new one (HOTEL_LOAD): every door as the old rule says, 0 off. The rule
  in the test (`old_rule`) was checked on the old plugin itself first: 0 off there too.
- A new save opened by the d46ee45b plugin: it loads without an error, the doors as that build always did them (old rule, 0
  off). It does not notice the block at the end. (Only this build was tried.)
- Size: 722,036 -> 730,684 bytes in the hotel (+4 bytes a door, +68 a door past the 128th); 12 bytes more in C1_2.
- Time, the longest frame around F5 in the hotel: 612 / 661 / 629 ms before, 516 / 658 ms after: no difference to see.
- Loads in a row in the hotel: 23 with the new plugin, 10 with the old: no crash. Up to 9 freed "doors" pass the live check after many loads (their geometry's address is in use again, by
  something that is no door); their name / path fits no real door, so they are left alone.
- Save fixture: none in the repo; the old-format file is made inside the test.
- With a ragdoll in the save (HOTEL_BODY=1, the poses lie before the door block): PASS.
- The fix switched off (mutate.py, AllDoors=0): red.
- `run_all.py saves_`: 35 of 56 jobs done, all PASS (the 12 levels of test_saves_all_levels among them), then
  stopped by me for the time. Not run with this change: test_saves_items (was waiting for a game slot) and, in name order,
  everything from test_saves_main_menu_load_guard on (many_items, members, objectives, patrol_dir, quicksave*, ragdoll,
  respawn, scene, special_bodies, uzis, waiters ...).
