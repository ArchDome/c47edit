# save-key-words: an F5 / F9 never vanishes without a word (12-25, branch off 82975e80)

Why: twice an F9 in C1_2 did nothing and said nothing (hear-tests; the lead, 1 of about 27 in throw_repeat).

## Where a key vanished silently (82975e80, by reading)

| # | place | before | now |
|---|---|---|---|
| 1 | input lock, or its unlock marker still on the way (load_lock.rs lk_msg, 5 s at most) | swallowed, sv_f5 unchanged | F5, and F9 during a plain restart: remembered 2 s, then carried out; older: "Not saved / Not loaded - the game was still loading", once the curtain is down. A key made after the unlock passes at once |
| 2 | load / restart / replay still counts as running (sv_f5 3) | counter only | the same; F6: "Not yet - the game is still loading" |
| 3 | MISSION COMPLETE | nothing | "Mission complete - no saving or loading here" |
| 4 | 47 dead (sv_f5 24) | nothing | unchanged: the death screen has its own lines |
| 5 | F5 / F9 over a menu / the laptop (sv_f5 2) | F5 nothing; F9 "Can't load yet - try again in a moment" (waiting never helps there) | briefing: "Start the mission first, then save" / "... then load" (F6: "Start the mission first"); laptop in the mission and menu: "Close the laptop / menu to save", "... to load"; a pointer up but no button on the screen: "Not saved" / "Not loaded" |
| 6 | F5 taken, a menu came up before its picture | save dropped | "Not saved - a menu opened first" |
| 7 | F9 taken, the restart does not begin in 15 s | SV_LOADING back to 0 | "That save could not be loaded - try again", sv_err 11 |

A refused save that is not "busy" said "That save could not be loaded"; now "Could not save".

dual_buy.rs db_msg is innocent: it takes left mouse buttons only, and those only with the laptop up.

## Rules

- An F9 during a load of a save is not remembered: it would load the save a second time (Q58, test_saves_input_lock).
- A remembered key is dropped when F6, Esc, Enter, Backspace, the restart key or a newer F5 / F9 came since, when 47 is
  dead, or in another mission. A lost F5 gets its line in all of these but death and a newer F5.
- The restart presses Enter / Esc itself: those do not drop a remembered key (load_lock.rs lk_ours_now; review 12-26).
- The message to the game thread (WM_SV 15) is sent again after 1 s if it got lost (review 12-26).
- An F5 also waits for the load's last look at 47's items (WM_SV 10: 1.5 s after the load, up to 11 s with its repeats),
  however long it takes: before it 47 is not put right yet, and the save's capture overwrote SV_ITEMS / SV_HEAD, which that
  look reads (by reading). The save screen says "Cannot save now" in that time. Switch [Saves] SaveAfterItems (0 = as before).
- NOT in this branch: a save during a weapon change (81a4a3c2, reverted here: its game test had two red checks on 12-26). An F5
  within about 2 s of a load still writes empty hands, as in 82975e80.
- The briefing is told from the mission's laptop by lsp-keep's rule (laptop.rs lsp_unasked: no laptop key kept, and the
  mission not started by the engine's clock). One rule for LaptopSpace and for these lines; its tick runs with LaptopSpace
  off too, for the lines.
- The line for a lost key waits for the very end of a load (saves.rs SV_PLACING): said while the load put its last things in
  place, MSG_LOADED wiped it at once (game run 12-26, 3 of 4).
- An F5 waiting for the items check: 20 s at most. A load followed by a quick restart no longer counts as "being loaded" (reading).
- Code: save_keys.rs (state), sv_pure.rs wish_stands, saves.rs quick_key / WM_SV 15 / 7, load_lock.rs lk_msg.
- Switch: c47menu.ini [Saves] KeyWords (not written by build_mod; default 1). 0 = as before, also the counter-check.
- Tests' view: c47menu_sv_kw(0..6): remembered, carried out, too late, dropped, F9 during a load, passed the pending
  unlock; key remembered now. c47menu_lk_lost_marker, c47menu_sv_stuck set up cases 1 and 7.

## F5, restart, F9 (12-26, C1_2 on Normal, 82975e80's own plugin)

The restart does not change the difficulty (mission and profile Normal before and after). It ends on the briefing laptop:
an F9 there loads nothing (sv_f5 2, message 17, line on the screen); in the mission after it the F9 loads.

FALSE TRAIL, do not repeat: two probes reported F9s lost 0 - 3 s after the laptop. The pictures show the laptop still up:
c47menu_laptop_up means "drawn in the last 0.4 s" and reads 0 for a moment in lockstep. Ask the engine's log (Pop Scene) and
the pictures: test_saves_after_restart.py. The cures built on it are not in: pointer wait and a second look in the object
table for F5 / F9 / F6, commit 9fa36b52 (on no branch; git drops it some months from now).

## Open

- The lead's F9 with no laptop, over a minute into play, "menu up" still read 240 s later (Linux): unexplained. Only by reading:
  menu.rs pointer() believes a remembered pointer without asking whether the game still has it. c47menu_ptr_live (test export)
  tells: 1 = only the remembered one, 2 / 3 = the game has one. If 1: pointer_real in 9fa36b52 is the cure.
- A second sign of a real menu: a button on the screen (restart.rs any_button; used for the words only).
- F9 in a dialogue is not refused (F5 is: "Cannot save now"), as before.

## Wishes for later (not built)

- An F9 on the restart's briefing laptop loads the save straight from there (a new path, after the playtest).
- 47 stands 4 cm further off after every load + F5 (4, 8, 12, 16 cm; C1_4, old and new alike).

## Proof (12-26, this branch: save-key-words-lsp-nohand, with lsp-keep 6cf12d4d, without the weapon part)

- test_plugin_units PASS (C47_GAME = an install: the .c47tt check needs one).
- test_saves_key_words mission: PASS, 14 of 14, all lines; pictures looked at (early line, "a menu opened first").
- restart: PASS both ways. QuitLevel ends on the briefing laptop: every F9 gets "Start the mission first, then load".
  QuitLevelRestart=0: remembered, too old when the game is free: "Not loaded - the game was still loading".
- 20 plain F9 loads in a row (C1_4, free run, loads20.py): 20 of 20 through, 8 - 10 s each.
- One standstill, NOT explained: a frame-by-frame probe (lockstep, item cheat, merged plugin with the weapon part) stood
  still for 60 s in its third F9 load. No stack taken. Not seen again.
- F9 after a restart, C1_2, engine's Pop Scene: 9 of 9 (save-key-words before the lsp-keep merge).
- The pause menu after the mission's laptop needs a second Esc: 82975e80's plugin too.
- Weapon part (81a4a3c2): red, out. F5 right after a load kept the weapon 3 of 3, twice; but one later load left empty hands
  and a weapon chosen during the load's draw did not win.
- Neighbours: test_saves_lock_bridge PASS, test_saves_f9_killed PASS.

Not run on this branch: test_saves_input_lock, _f9_early, _quicksave_after_load, _no_dialog_save (round 2's list), the won
part, F9 after a restart again (C1_2, C2_1), the counter-checks (KeyWords=0, own keys not told apart, QuitLevelRestart=0 is
done). test_saves_key_words' own weapon check stays on save-key-words only.

## For after the playtest

- The weapon part: handprobe.py and loads20.py lie in J:/GameDev/C47-wt/save-key-words/tools/test-results (not in git). By
  reading: with the same item in hand, hero vfunc 0x5c8 puts it away, so an item asked for twice ends in empty hands. Not shown.
- Seen by the probe in two good loads: the weapon is asked for once and is in the hand 7 frames later.
