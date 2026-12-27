# hotel-marks: a load in C3_1 no longer leaves seats taken by nobody (autopilot shift 00:26, 2026-12-26)

Branch hotel-marks, off pt-1226-final f3e0681d. Code: plugins/c47menu/src/ss_pure.rs only. Found while reviewing load-wake.

**The fault (new in pt-1226-final, from a3-save-state; 044 does not have it):** save_state.rs keeps every scene bool that changed ("RRB_<name>").
C3_1's HotelGuest.sdl marks the seat a guest uses with such a bool: Chair_01_01..44, Shower_01_01..14, SwimLane1..4. a3-save-state's list of bools the
scripts read missed them: their names are built from variables.
1. A load enters the guest's state again, and the entry takes a NEW seat. The old mark, back from the save, has no owner and is never freed.
   It stops at 32 (MAX_KEEP), so the 44 chairs do not run out. By reading only: the 4 swim lanes can (then nobody swims), and with no shower free a
   guest would search for ever and stand there; the game would not hang (gsc 0x0fc16efe: a limited number of steps per script and tick).
2. A mark once made stays in the save. With 32 of them DentistQuietDead, set later, is not kept: the receptionist (DentistReceptionist.sdl,
   ActorDead) could take a quiet death for a loud one after a load. That she then calls the guards was not seen.

**Seen:** the save of load-wake's test run (12-25 23:09, 5 guests eating) holds RRB_Chair_01_07, 15, 19, 37, 43.

**The cure:** seat marks are not kept, and marks already in a save are not put back. The fresh level frees every seat and each guest takes one, as in 044.

**In game (test_saves_hotel_marks, 12-26; a copy of load-wake's install = pt-1226-final's levels + load_wake, both plugins):**
| | old plugin (12d4b984) | new |
|---|---|---|
| chairs taken by nobody after F5 + F9, 6 times (6 guests eating) | 6, 12, 18, 24, 30, 30 | 0 every time (two runs) |
| seat marks in the saves | 32 | 0 |
| every seat used once, then DentistQuietDead = 1: in the save / back after F9 | no / no | yes / yes |
| a save of the old plugin with 5 marks in it | - | loads, no chair taken by nobody |
Old plugin: the dentist part ran twice, the six loads once. New: PASS twice (6 loads; 1 load with the old save).
One earlier run of the new plugin crashed in the dentist part (c0000005): the TEST's fault. It wrote to scene entries looked up frames before;
every SetSceneBool frees the entry and makes a new one (EngineData 0x0ff88b90). It looks them up anew now, and the crash did not come back.

**Static:** test_save_state_units: two new tests FAIL before, all 10 PASS after. test_lint_plugins PASS. Merges clean with step2-dry 9d9f3631.
**Not proven:** a real build_mod build of this branch (stopped, the PC was short of memory); a save made with 044 (it has no marks: nothing to put back,
by reading); a real quiet kill of the dentist (the flag was written by the test).
