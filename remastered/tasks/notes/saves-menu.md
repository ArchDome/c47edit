# saves-menu (Q51 quicksaves keep piling up, Q52 load from the main menu) - newest first

## 2026-12-22 night - progress
- Main menu button DONE and seen (scratch/main_menu_buttons.py): "Load game  Credits  Start game  Options  Quit game",
  the game's own ZBUTTON at (184, 400), same italic font / grey / hover. Findings:
  - at the Intro state's StartState the 4 stock buttons are NOT in the StateIntro window yet (count 0); the build is
    retried from the SwapBuffers hook (sm_frame, every 10th frame, ~10 s) and works on the first retry;
  - the engine routes a click on our button to Intro's handler (0xfd214b0, `ret 8` = thiscall(this, button, arg)):
    one handler call with our button per click, so no hit test of our own.
- The saves.rs / checkpoint.rs half is written as `tools/scratch/saves_menu_patch.py` (anchored; `--check DIR` tests
  the anchors; they match both main's and sw-saves' copies). Applied locally (never committed) it compiles and lints
  clean. It is applied for real after `git merge main` once sw-saves is in.
- Open: test_native_version_text FAILED once with the button ("back from Options: NO TEXT", made 1): checking whether
  the "Right x3 + Enter = Options" walk now starts on Load game (probe with the pointer per key).

## 2026-12-22 - design (for the owner to confirm)

Owner (12-22 evening): "making a quick save should not overwrite the last one. You should be able to keep making
quick saves and a new save game is created. Lets also start working on being able to load saves from the main menu
too." This replaces spec section 8's "Quicksave = one slot of the same system".

### Q51: F5 = a new save every time, F9 = the newest
- F5 writes a NEW save file in the first free slot of the mission (`free_slot`, the same as "+ New save" in the F6
  screen), tagged as a quicksave so the lists call it "Quicksave". Nothing is ever overwritten by F5.
- F9 loads the NEWEST save of this mission and difficulty, whatever made it (F5, the F6 screen, the Easy autosave) -
  the same save a respawn picks. "No save in this mission" when there is none.
- Older quicksaves (the old fixed slot 99) stay valid: listed as "Quicksave", loadable, and F9 takes one if it is the
  newest.
- Limits per difficulty, unchanged in spirit (every F5 is one save):
  - Easy: unlimited saves. The files per mission (and profile) are capped at 98 (slots 1..98; slot 0 = the
    autosave, still one file that the autosave overwrites). When all 98 are used, F5 says "All save slots are full -
    delete one" (F6 screen: Left / Right -> Delete). No silent overwrite.
  - Normal: 5 saves per mission, F5 and the F6 screen together (as before). F5 with none left: "No saves left in this
    mission". Loading a save sets the count back to that save's count, never below what this run used (as before).
  - Professional: none (F5 does nothing but say so).
  - Respawns are unchanged: Enter after death loads the newest save; Normal 5 respawns, Professional none.
- How the tag is stored: Head.used bit 16 (the count stays in the low 16 bits). Old files have it 0 = "Save" (slot 99 =
  "Quicksave" by its slot).

### Q52: the main menu's "Load game"
- Main menu (StateIntro): a native "Load game" button, the game's own ZBUTTON object like the Options pages' rows
  (native_rows.rs builder): same font, colours, hover grey, arrows / D-pad and Enter / A walk it like the stock buttons.
  Placement: one line above "Start game", same left edge (in the bottom row left of Credits it took the first Right
  press from the pointer at (0,0) and broke test_native_version_text's "Right x3 = Options").
- It opens the save screen (the F6 screen's look: list left, thumbnail right) in an "all missions" mode:
  - every save of the current profile's folder (C47Saves[\<profile>]), every mission and difficulty, newest first;
  - each row: mission name, kind (Save / Quicksave / Autosave), difficulty, date and time; the selected save's
    thumbnail;
  - input: Up / Down (keys, D-pad, mouse hover), Page Up / Down (LB / RB, mouse wheel), Accept = Load (Enter, A, a
    click), Left / Right -> Delete (asks for a second Accept), Back (Esc, B, a right click) closes it.
- Loading from the main menu: the difficulty becomes the save's, then the mod walks the game's own menus (Start game ->
  the profile -> the mission's row in the level list -> Ok; the same route a load in a mission without a briefing
  laptop already uses, checkpoint.rs menu_route) under the load curtain, and the save is applied once 47 is in the
  mission (the normal load replay).
- The mission of a save: the save files are named by a fingerprint of the level (m<hex>_<slot>.sav), not its name. A
  small index C47Saves[\<profile>]\levels.ini ([Levels] m<hex>=C1_4) is written with each save. A save made before
  this change in a mission not saved in since shows "Unknown mission" and can't be loaded from the main menu (it still
  loads in its mission with F6 / F9).

### Entry points (other sessions)
- gameover (Q50, death.rs): its "Load save" button calls `crate::saves::sv_open_load_list(h)` (game thread): the save
  screen in load-only mode over the game-over screen, 47 dead is fine; Back returns to it. Proposed to the coordinator
  12-22.

### Files
- new `plugins/c47menu/src/saves_menu.rs`: the main-menu button (Intro state's button handler, vtable 0xfeb5044 +0x94
  = 0xfd214b0, thiscall(this, button, arg), ret 8 - same shape as the Sound page's 0xfd2d360: both checked with a
  disassembly, `ret 8`). Built from native_ui.rs's StartState / Activate hooks (one added call there).
- after sw-saves merges: saves.rs (F5 / F9, the quick tag, the all-missions list, sv_open_load_list, the menu load),
  checkpoint.rs (start a load at the menu route from the main menu; the route's main-menu check counts 4 stock
  buttons, so ours is left out of the count).

## 2026-12-23 - owner's fuller design (via coordinator), for AFTER playtest 042
Owner (condensed): "very important ... a save and load system from the menu ... click on a mission and you can see all
of the saves you've ever made for that mission, grouped ... like the date where you did that mission ... then you could
set up some cool scenarios for me to test ... I can send you this save ... make it so that these loads are properly
saved permanently and can be used for debugging."
1. Browser tree Mission -> Playthrough (one run: mission start or restart until the level ends; label date, time,
   difficulty) -> Save (time in mission, quick / auto / checkpoint, thumbnail, 47's outfit). Load from main menu.
2. Permanent: nothing deleted or overwritten automatically; caps removed or archive instead; show disk use if big.
   (Today: autosave slot 0 is overwritten per mission; 98 player slots per mission fingerprint.)
3. Debug: sidecar JSON per save (BUILD.txt id, level, game time, 47's state, nearby guard ids); "Scenarios" group fed by
   saves we drop in with a name + question label; F12 snapshot copies the newest save + JSON into Feedback.
4. Load fairness is sw-saves' work; we record guard states / facings just before the save and just after the load.
File ownership: sw-saves owns saves.rs / checkpoint.rs / load_lock.rs until merged; menu, grouping, sidecar writer and
scenario folder can live in saves_menu.rs.

### Plan for the fuller design (draft, 12-23 night)
- Playthrough id = wall-clock time (u32 seconds) when the mission was started fresh (main menu / laptop "Start" or a
  restart that is NOT a save load). Kept in saves_menu.rs (SM_RUN); every save's sidecar records it. A save LOAD sets
  SM_RUN to the loaded save's id (continuing that playthrough) - needs one call in saves.rs's load-done (patch script).
  A fresh start / restart: one call where the mission starts (checkpoint.rs or newgame.rs - find the hook; patch).
- Sidecar `<save>.json` next to each .sav, written by saves_menu.rs from sm_note_level (already called after every
  write): build, level code + title, wall clock, game time, difficulty, kind (quick / save / auto), playthrough id, 47
  (pos, yaw, health, armour, outfit, in hand, inventory), characters within 30 m (name, pos, state). That is
  playtest.rs build_json's content: reuse it via a pub(crate) entry point (one-word edit in playtest.rs - ask).
- Browser (F6 "all missions" mode grows a tree): Mission list (13 + Scenarios) -> its playthroughs (date, time,
  difficulty, saves count) -> saves (time in mission, kind, outfit, thumbnail). Read from the sidecars; a save without
  one goes under "Older saves".
- Permanent: autosave slot 0 is overwritten per mission today -> autosave into a new slot too (the 98-slot cap: raise
  the slot field to 3 digits = new file names, or archive the oldest to C47Saves\archive\). Needs saves.rs (patch).
- Scenarios: C47Saves\scenarios\<name>.sav/.bmp/.json with "question" in the JSON; listed as the "Scenarios" mission.
- F12: copy the newest save (+ .bmp + .json) into Feedback\ - playtest.rs (owner of F12) or a hook from saves_menu.rs
  if playtest.rs exposes "snapshot taken" (ask).
- Load fairness record: at save write and 2 s after load-done, guard list (name, pos, yaw, script state) into the
  sidecar / a load_<time>.json beside it.

## 2026-12-23 early - merged with main (sw-saves in), patch applied (c24b6248)
- Proofs before the merge (patch on main's copy): test_saves_quicksaves PASS + mutate red (QuickNewSlot=0);
  test_saves_main_menu_load PASS + mutate red (MainMenuLoad=0), both by their own verdict.
- Tests that globbed `*_99.sav` (the old fixed quicksave) now use test_saves.quick_saves() (slot 99 or a quick-tagged
  slot); test_saves_respawn expects the respawn from the quicksave's slot (3), not 99. These checks tested the rule
  the owner changed on 12-22, so adapting them is not loosening them.

### For the owner (playtest 042)
- F5 now makes a NEW save every time ("Quicksave 01", "Quicksave 02", ...); nothing is overwritten. F9 loads the
  newest save of this mission. Easy: up to 98 per mission; Normal: 5 saves per mission in total (F5 + F6 together, as
  before); Professional: none.
- Main menu: a new "Load game" line above "Start game" (arrows / mouse / pad like the other buttons). It opens a list
  of every save, all missions, newest first: mission code, Quick / Save / Auto + number, date and time; the picture,
  the mission's name, difficulty and time on the right. Up/Down or the mouse to pick, Enter or a click to load (the
  game takes the save's difficulty), Right then Enter to delete, Esc or a right click to go back.
- Saves made before this build show as "????" in that list until you save once more in that mission.
