# The open reds of the night run 2026-12-28: mod or test?

Read only: logs, code, saved pictures. No game was run, nothing was built. Build: worktree `next`, e05db291.
Log = `C47-wt/next/tools/test-results/n1228/live_results_20261228.txt` (line numbers below). The failed tests' full
outputs were not kept, only about 12 lines each. Paths are relative to `C47-wt/next`. "11d / 11e" = join-11d / join-11e.
`saves_hotel_marks` is not here (someone else has it).

## Do this first: the test install in `next` still holds a test's engine record

- Fact: `build/Hitman Codename 47 TEST/Hitman.sav` was written at 07:36:12 (1375 bytes; the clean one is 1184). Its
  current profile is "RR Menu GT" with LevelSaves [11, 12].
- Fact: `test_menu_gt_start_retry` 1920 timed out at 07:36 and was killed. `EngineRecord.restore()`
  (tools/tests/menu_gametest_lib.py:220) only runs when a test ends by itself.
- Inference: a campaign start in that install now goes to C1_2, not C1_1. Reds on this PC after 07:36 are suspect.
- Put the clean record back before any rerun in `next`. It was not touched here. The laptop may have the same
  leftover (guess: start_retry 640 timed out there at 07:37).

## Table

| Test | Verdict | Sure | Cured in 11d / 11e |
|---|---|---|---|
| fire_escape_saves walk | undecided, leaning mod | 60 % | no |
| garden_sneak front, `slope` | undecided | - | no |
| menu_gt_paper, pad Y (both sizes) | small mod fault, shown by the test's staging | 90 % | no |
| menu_gt_paper_folder 1920, pad LB | the same fault | 90 % | no |
| second_wind_real | test (he was revived) | 95 % | no |
| own_car | test out of date | 97 % | no |
| footstep_turn_save | test | 90 % | yes, both (not played) |
| restart_arrival | environment (the record above) | 85 % | no |
| saves_f9_slow_arrival | environment (the record above) | 85 % | no |
| footprints on and off | test staging | 80 % | no |
| garden_sneak edge | test | 90 % | yes, both (not played) |
| garden_sneak front, `front` | test (the driver at the double door) | known | no |
| loading_tips_game | test | 95 % | no |
| menu_gt_campaign_first 1920 | test (the checker) | 95 % | no |
| menu_gt_paper 640, rating contrast | test (the checker) | 95 % | no |
| menu_gt_paper_folder 640, contrast | test (the checker) | 80 % | no |
| menu_gt_paper 640, "mission that started" | test library, known | known | yes, both (not played) |
| quick_items_past64 | test premise | 85 % | no |

A mod fault no check caught, seen in the pictures: the newspaper's headline is cut at the bottom (last section).

## Mod faults and maybes

### menu_gt_paper (pad Y) and menu_gt_paper_folder 1920 (pad LB)
- Log 1290-1341: "the pad's Y turns it back (turns 1 -> 1)" at both sizes; "pad LB: a newer page (opens 3, page up 1)".
- Checks: tools/tests/test_menu_gt_paper.py:101-102, test_menu_gt_paper_folder.py:109-112.
- Evidence (code): the paper comes up with "every button is down" (paper.rs:415 and :633, NP_PAD_PREV all set). A tick of
  np_pad_tick (paper.rs:520) with nothing held clears it. With no pad connected, pad_tick returns early (input.rs, the
  NO_PAD_TICKS test) before the paper's line (input.rs:326), so that tick never comes. The first press after a pad
  appears then counts as "already held" and does nothing. The second works.
- Evidence (test): both tests switch the fake pad on with the button already pressed, and in both the red is the first pad
  press. In the paper test at 1920 the next press (A) worked. `L.Pad(r)` itself switches nothing on.
- Not proven: the order of ticks was not seen in a game.
- For a player: only when the pad is connected or wakes while the paper is up; one press is lost. A pad connected
  before the paper is not affected.
- Smallest cure: while the paper is up, do not take the early return, so the pad-less tick reaches np_pad_tick with
  no buttons. The two tests then judge it as they are. Add a case with the pad connected before the paper.
- The early return (1b0ce0ccd) and np_pad_tick are the same in 11d and 11e.

### fire_escape_saves walk
- Log 981-994: after the load 47 is at (-4503, 1170, 3698), health 150; "stuck: wanted (-4498, 3597), is at (-4503, 1170, 3698)".
- Check: tools/tests/test_fire_escape_saves.py:95 "he walks on down".
- Evidence: he walked a flight down from there before the load, and not after it. The picture shows him on the steps at the
  outer side. tasks/notes/fire-escape.md (11d) says a 47 placed closer than about 25 cm to that wall (x < -4502) cannot
  turn and W does nothing. The load put him at x -4503. saves.rs saves hero_pos (+0x8e8), which can lead his body
  while he walks.
- Guess: the load puts him 1 cm past the limit he would have stopped at by walking.
- For a player: a save on the fire escape's steps near the outer rail could load into a spot he cannot walk out of.
  Whether S or turning frees him is unknown.
- Smallest cure, if a game run confirms it: after a load, move 47 back to the distance walking allows when he stands
  closer to a wall than that; or save his body's place, not the leading point.
- To decide: one run that prints x before the save and after the load, then tries S and both turns.
- The test changed in 11d / 11e (it waits for the scenes); no cure for this was found in saves.rs there.

### garden_sneak front
- Log 1071-1083: "slope: not there, 47 at [394,-582,9527] at 140 s, the meter at most 1000 of 1000", then the right door
  man attacks. Check: tools/tests/test_garden_sneak.py front(), printed at :435.
- `front`: never green so far; the driver does not get through the double door (tasks/notes/garden-route.md). Test.
- `slope`: unseen twice on 12-26 (meter at most 86), seen now. Either the door man now sees the foot of the slope, which
  a player on the right route would meet, or the walk ran about 1.3 s late against the plan. The log does not decide it.
- To decide: the `door` part (it timed out on the laptop) and one `slope` run with the times printed.

## Faults of the tests

### second_wind_real
- Log 851-863: "counted 3 heads in 48 shots ... state 2, health 13", then "1 more bullets, health -11". Only "revived" is red.
- Check: tools/tests/test_second_wind_real.py:97, `state() == 2 and hp() == 40`, read 0.6 s after the third head.
- Mod: plugins/c47menu/src/second_wind.rs:250-256 writes the revive health (40); a lost window writes 0, and inside the
  window health is held at 1. Health 13 in state 2 therefore means: revived to 40, then hit for 27 within 0.6 s.
- Cure for the test (exact, not softer): read the revive counter and the health on the frame the window closes.
- The laptop's flake on 12-27 was another thing: 2 heads in 15 shots, window lost, not staged.
- A design question for the owner, not a bug: there is no grace after the revive. Here 40 health lasted under a second more.

### own_car
- Log 837-849: only the static check fails, so the game part never ran and is still owed.
- Check: tools/tests/test_own_car.py:106 wants "bRRCar" exactly once in the script.
- Reason: tools/rr_chal_facts.py `_sea()` (6d038add1, 12-27) added a marked second block that only records the "left by
  boat" challenge. The end conditions are still one set for car and boat.
- Cure for the test: take out exactly that marked block, then count one.

### footstep_turn_save
- Log 782-794: at the save the guard is 66 degrees round and already in Guard.AttackTarget. Check: test_footstep_turn_save.py:63.
- Reason: 47 stands 180 cm behind him; under 2 m the guard notices him before the save is due. The later reds follow from it.
- 0a8d2074d (in 11d and 11e) stages it from the road. Not played yet.

### restart_arrival and saves_f9_slow_arrival
- Log 1475-1502: laptop up at once, 0 arrival frames, "started 0"; and "F9 after F5: a quicksave first" red after 30 tries.
- Checks: test_restart_arrival.py:52 and :55, test_saves_f9_slow_arrival.py:42.
- Reason: both need C1_1's arrival, ran at 07:39 and 07:42, and start the campaign without naming a mission. With the
  leftover record they most likely got C1_2 (the log does not name the mission). Both passed on this base on 12-27.
- Cure: a private copy of the engine record per test (or put it back at the next start), and both tests must demand C1_1.

### footprints
- Log 996-1007: "pools: {'BloodPool': 0}" with the feature on and also with it off. Checks: test_footprints.py:73 and :88.
- The game's own pool is missing, so the mod had nothing to find. The test makes the body by calling the ragdoll
  directly, not by a shot (likely reason, not proven).
- Cure for the test: a real shot, then wait for the pool. The footprints are still unproven in a game (off by default).

### garden_sneak edge
- Log 1037-1048: "in the open beside it he is noticed (0 of 4)"; behind cover 6 of 6 are right. Check: test_garden_sneak.py:479.
- Reason: 47 was already seen once when put on the sand, and the guard does not report him again in the same look.
- 648d83ce (EdgeLook, in 11d and 11e) fixes the bookkeeping. Not played yet.

### loading_tips_game
- Log 1195-1208: "the curtain is up for the picture". Check: test_loading_tips_game.py:122. The picture shows the normal game.
- Reason: the test raises the curtain with nothing loading. plugins/c47menu/src/saves.rs:1983-1986 takes it down after
  300 ms, as it should. Tips were drawn in both real loads.
- Cure for the test: take the picture during a real F9.

### The readability checker (campaign_first 1920; paper 640 rating; paper_folder 640 newest and older)
- campaign_first, log 1222-1234: the "drawn line" (112, 80, 1808, 92) is the save list's red rule along its top edge, not
  text. The other complaint, "Remastered and Restored v0.14" 1.16, is the title's version line dimmed under the open page.
- Rating at 640: run offline on the saved picture, the checker reports two spots "leaving the page", (0, 420) and (408, 424).
  They are the lit street under the panel. The panel's own text is clear.
- paper_folder at 640: offline, no drawn line is too faint in either picture. The likely complaint is again the version line
  dimmed under the page (its log line was not kept).
- Cure for the checker (exact, not softer): judge a native line only when no page of ours covers it; a rule with no
  letters is not a line of text; a page's edge cells joined to the world are not our text.
- Files: tools/tests/menu_readability.py; unchanged in 11d and 11e.

### quick_items_past64
- Log 1471-1474: "menu rows 27 (items 26)". Check: test_quick_items_past64.py:44.
- The 65 items / 67 rows of LIMITS.md seem to count what is carried, not menu rows. giveall in C1_4 gives 26 menu items.
- 11d raises the row limit to 256 (a3549831f). Its new test_item_wheel_past64.py has the same premise and will likely be red too.
- Cure for the test: build a list past 64 rows directly, not by giveall.

## Seen in the pictures, caught by no check: the headline is cut

- paper_1920x1080_page.png ("QUIET STREET") and paper_folder_640x480_newest.png ("RESTAURANT"): the bottom of the
  headline's second line is missing. A player with the newspaper on would see it (the feature is off by default).
- ce0a92e00 in 11d (and 11e) is made for exactly this and has a static test. No picture of the cured page was looked at.
