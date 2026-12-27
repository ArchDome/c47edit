# A new player, end to end (job 185, branch a2-new-player-e2e on a2-join-trial-7b 44d4181c)

One walk from the title to C1_2 starting, on paper. The same walk as a game test: `tools/tests/test_new_player_e2e.py`
(written, not run: no game on this machine). Texts in quotes are read from the code. Seconds are guesses (nothing was timed).

## 1. The switches this walk needs
The playtest build must have these. Several are OFF in mod/features.ini, and the playtest preset does not turn them on
(see gap G4).

| features.ini | default in 7b | playtest023 preset | needed | writes (build_mod.py) |
|---|---|---|---|---|
| rating | yes | - | yes | [Menu] Rating ... |
| newspaper | **no** (features.ini:264) | not set | yes | [Newspaper] Enabled=1 (only with rating), PressPhoto=1, Language=en, FolderKey=0 |
| profiles | no (:408) | yes | yes | [Profiles] Enabled=1 PickAtStart=1 |
| economy | **no** (:483) | not set | yes (page 1 money; page 3 pay) | [Economy] from mod/economy.txt |
| notoriety | no | yes | for page 3 only | [Notoriety] |
| hideout_hub | **no** (:487) | not set | yes (stats, challenges, mode page) | [Hideout] Hub=1 |
| hideout_between | **no** (:493) | not set | yes | [Hideout] Between=1, UseKey=69 (E); builds C0_Training\C0_1_Hideout.zip |
| laptop_keys | yes | - | yes | [Menu] LaptopKeys=1 |
| laptop_space | yes | - | yes | [Menu] LaptopSpace=1 (Space starts / goes on) |
| one_end_route | yes | - | yes | [LeanRoute] OneEndRoute=1 |
| straight_in | yes | - | yes | [LeanRoute] StraightIn=1 |
| (fixed) | | | | [LeanRoute] HoldSkipMs=1000 (not used in this walk) |
| (fixed) | | | | [Menu] RatingLaptop=1 (the rating is page 2 of the debriefing) |

The game test sets these in its own plugin folder's c47menu.ini (menu_gametest_lib.plugin_dir), never in mod/features.ini:
[Menu] RatingLaptop=1 LaptopSpace=1 LaptopKeys=1 (+ the library's BASE_MENU: Rating, RatingCircle, RatingScreen,
WaitAfterDeath, Difficulty=0, DifficultyFromProfile=0), [Hideout] Hub=1 Between=1 UseKey=69, [Profiles] Enabled=1
PickAtStart=0 (see step 2), [Controller] Enabled=1, [Newspaper] Enabled=1 Language=en FolderKey=0 PressPhoto=1,
[LeanRoute] OneEndRoute=1 StraightIn=1 HoldSkipMs=1000, and the [Economy] section from mod/economy.txt. The hideout zip and
the newspaper texts / pictures are put in the test install for the run when it lacks them (test_hideout_trip.ensure_zip,
menu_gametest_lib.ensure_paper_texts), and removed after.

## 2. Every screen, every press
Keys: the keyboard first, then the pad (XInput: A = Accept, B = Back, Start = Menu, D-pad = arrows). "test" = what the
game test does instead, and what it reads.

| # | screen | what the player sees (from the code) | keyboard | pad | sec (guess) | test: how, and the check |
|---|---|---|---|---|---|---|
| 1 | intro films | the stock films | Esc x4 | none known (G10) | 20 | headless INTRO: Esc x4 with waits |
| 2 | title | "Start game" etc. With PickAtStart=1 (profiles=yes) the profile list comes first and this press goes | Enter | A | 4 | Enter. If the mode page is up (an old profile was the last one), Esc first |
| 3 | profile list (StateLoadGame) | Ok, New, Delete in the bottom row | Right, Enter (to New; the pointer is said to start on Ok, not seen) | D-pad right, A | 3 | a click on New (as test_menu_gt_lean_route: an Enter on Ok would load an old profile); check: the new-game screen up (c47menu_newgame bit 0) |
| 4 | new game (StateNewGame) | the name box, the difficulty slider and our rules panel on the right | type the name, Enter (Ok) | **no text entry by pad** (G6) | 10 | WM_CHAR "RR E2E New", Enter |
| 5 | level list | clicked by itself: C1_1's row, then Ok (lean_route.rs lr_tick -> checkpoint.rs ck_straight_in, row 2) | none | none | 3 | check: c47menu_lean_route straights 1, ck_menu_route row byte 2 |
| 6 | C1_1 briefing laptop | the briefing; hint bottom left "Space: start" (pad: "Start: start") | Space | Start | 15 load + 1 | check: briefing up (c47menu_laptop_space bit 0); Space; 47 alive (test_checkpoint.wait_ready); the plugin's profile = the new one |
| 7 | C1_1, played | the mission | the player wins it (minutes) | | 600+ | debrief.end_well (objectives set, LevelControl state 4, its TerminateLevel), as the other menu tests |
| 8 | the newspaper | the front page over the dimmed world, the press photo of "the temple in the park" (press_photo_pure SPOTS[0]) as dots; presses count after 700 ms (GRACE_MS) | Space (any key; L turns the page) | A (any button; Y turns; Start tap) | 5-10 | check: c47menu_paper bit 27, shown 1, no "no text" bit; press photo armed 1, read 1, handed 1 (c47menu_press). Space after 0.9 s: paper gone, no old panel (c47menu_rating_screen bit 0 = 0), c47menu_paper_to_laptop 1 |
| 9 | debriefing page 1 (StateDebriefing) | the game's own page: objectives, reward, expenses, income, "Success" (types itself, about 10 s); our money in it (economy.rs); hint "Space: go on" | Space (or Enter / the arrow) | Start (A clicks the pointer's button) | 5-15 to come + 10 | check: debrief.wait_page, c47menu_rating_laptop state 2, c47menu_economy [2] booked 1; no row here (c47menu_hideout bit 26 = 0) |
| 10 | page 2 "Mission Rating" | header "Mission Rating"; the rating and its rows in the page's green; at the foot "< Go home >   Next mission", Go home bright (chosen by default) | nothing to choose (Left = Go home, Right = Next mission); Space goes on | D-pad left / right; Start | 5 | check: state 3, flips +1, the go-on was Space's (c47menu_rl_lean); row shown (bit 26), choice 0 (bit 23), the stop armed for C1_2 (phase 1, next 12) |
| 11 | page 3 "Notoriety" (the pay-down page) | only with notoriety > 0 (G2); a new player's clean C1_1 has none, so it does not come | Up / Down, Space | D-pad, Start | 0 | printed if it comes (Space through it); not judged |
| 12 | page 4 "New challenges" | the cards this end earned (at least "no disguise" for a clean end_well, chal_pure earned) | Space | Start | 5 | check: state 5 came, c47menu_chal_page [9] = 1; Space; state 0, the row gone |
| 13 | C1_2 briefing laptop + shop | **comes here, before the hideout** (G3): "Space: start" | Space | Start | 10 load + 1 | check: C1_2_Laptop pushed; Space (headless briefing_power) |
| 14 | the hideout loads | C1_2_Pre, then C1_2 renamed to C0_Training\C0_1_Hideout; 47 at (-1680, 900) | none | none | 15 | check: the push, 47 alive, phase In (2), next 12, stops 1, LevelControl C0_1's class |
| 15 | walk to the desk | 47 walks to (-1930, 905) facing the card; prompt "E: read today's paper" (pad: "A: ...") | W A S D | left stick | 5-10 | **teleport**, not a walk (test_hideout_trip.place); check: prompt kind 1 |
| 16 | today's paper | the C1_1 front page from the record book (paper_record.rs pr_open(0)) | E to open; Enter or Esc closes | A opens; A or B closes | 5 | check: c47menu_paper_record bit 24, reads +1, code 11 (C1_1); Enter: page gone |
| 17 | walk to the laptop | 47 at (-1795, 935) facing the laptop; prompt "E: laptop - on to Ambush at the Wang Fou Restaurant" | W A S D | left stick | 5 | teleport; check: prompt kind 3 |
| 18 | the laptop, twice | first E: "E again: go to Ambush at the Wang Fou Restaurant"; second E within 4 s: "On to Ambush at the Wang Fou Restaurant" | E, E | A (G5: one A may count twice) | 2 | check: after one E no go (bit 27+ = 0); after the second, go 1 |
| 19 | C1_2 loads | C1_2_Pre (renamed from C0_1_Pre), maybe the C1_2 briefing laptop again (G3), then C1_2 (renamed from C0_1) | Space if the briefing comes | Start | 15-25 | check: both pushes, no C0_1 training on the way; the briefing laptop seen or not (printed, judged: see G3); 47 alive in C1_2, LevelControl C1_2's, phase Idle, stops 1 |

Presses from the title to C1_2, keyboard: Esc x4, Enter, Right, Enter, the name, Enter, Space (C1_1), the mission, Space
(paper), Space (page 1), Space (page 2), Space (challenges), Space (C1_2 briefing), walk, E, Enter, walk, E, E, (Space if the
briefing comes again). About 20 presses plus the name and the walking.
Time without the mission: about 3 to 4 minutes (boot 20 s, menus 20 s, C1_1 load 15 s, paper 10 s, debriefing 35 s, C1_2
briefing load 10 s, hideout load 15 s, walk and read 30 s, C1_2 load 20 s). The game test needs about 6 to 9 minutes (its
waits are longer than a player's).

## 3. Where the code (as merged in 7b) disagrees with the walk the coordinator wrote
- **G1, pay before rating.** The coordinator's order is "rating, pay". In 7b the money is on page 1 (the game's debriefing,
  booked by economy.rs) and the rating is page 2. rating_laptop.rs:18-19 (the states), :351-353 (rl_next: page 2, then
  page 3 only with ec_offer, then page 4 only with cg_end_due). The HOWTO calls page 1 "the pay page".
- **G2, the pay-down page does not come for a new player.** Page 3 "Notoriety" comes only when there is notoriety to pay:
  economy.rs:312-313 (ec_offer) and econ_pure.rs:64-66 (offer: None when notoriety <= 0). A new profile starts at 0 and a
  clean C1_1 does not raise it. Also economy=no and notoriety=no in mod/features.ini (:483, notoriety block).
- **G3, the C1_2 briefing comes BEFORE the hideout, not after.** "Go home" keeps the stock order: debriefing, then C1_2's
  briefing laptop and shop, then C1_2_Pre; only the push of C1_2 itself is renamed to the hideout
  (hideout_flow_pure.rs:7-9, :212-217; tasks/notes/hideout-trip/PLAN.md:13, :42). After the hideout the briefing MAY come a
  second time (hideout_flow_pure.rs:233 waits for it; PLAN.md:250 and :268: not known). The coordinator's last step
  "C1_2 loads and its briefing starts" is therefore either a second briefing (with a second shop) or nothing. The test
  records which, and judges "C1_2 started" either way (step 19); the second briefing is printed, not judged.
- **G4, the playtest preset does not switch the walk on.** newspaper (features.ini:264), economy (:483), hideout_hub (:487)
  and hideout_between (:493) are "no", and tools/presets/playtest/playtest023.ini sets none of them. Without them: no paper,
  no money, no challenges, no row, no hideout. The next playtest needs these four lines in its preset (or in features.ini).
- **G5, the pad's A at the hideout laptop may count twice.** One A press is sent two ways: input.rs:320 (hf_pad_tick posts
  WM_HF 3 -> hideout_flow.rs:177 use_now) and, with the pad's game stage on, pad_game.rs:475 (the DoAction key E) ->
  hideout_flow.rs:186 use_now again. The laptop's "twice within 4 s" (hideout_flow.rs:215-219) then goes on after ONE press,
  without "A again". (At the desk the second one is eaten by the paper's 700 ms grace.) From the code only; not seen.
- **G6, the name box needs a keyboard.** No text entry by pad was found (newgame.rs, profiles.rs, input.rs: no WM_CHAR /
  on-screen keyboard). A pad-only new player cannot make a profile.
- **G7 (test side), the library pins its own profile.** menu_gametest_lib Run.pick calls c47menu_profile_pick, which pins
  "RR Menu GT" (profiles.rs:461, then :239 ignores the engine's strCurrentProfile). In test_menu_gt_lean_route part_straight
  the new player's data therefore goes to the test profile's folder, not the new one. The new test does not pick (own Run
  class) and checks that the plugin's profile is the new name.
- **G8, straight in gives up after 3 s.** If the level list takes longer than WAIT_MS 3000 ms after the new-game screen
  closes, the new player lands on the level list by hand (lean_route_pure.rs:49, :58-59). A slow PC may hit it.
- **G9, PickAtStart.** With profiles=yes the build writes PickAtStart=1 (build_mod.py [Profiles]): the profile list comes
  first and the title's "Start game" press (step 2) is not needed. The menu tests (and this one) use PickAtStart=0 and the
  title route, as test_menu_gt_lean_route does. Not the same first screen as the owner's.
- **G10, the pad and the intro films.** The pad works only while a menu pointer or a laptop is up (input.rs:130, "Stage 1"); the films
  have neither, so the pad may not skip them. Not checked.
- Hold-skip (Esc / Start held 1 s) is not used in this walk. A skip run never shows page 2 and takes the row's default,
  Go home (hideout_flow_pure.rs:272). That matches.
- The row is on page 2 only (hideout_flow_pure.rs:274-276; rating_laptop.rs:128). That matches the coordinator's rule.

## 4. The game test
`python tools/tests/test_new_player_e2e.py` (one run, 640x480; `--res 1920x1080` for the other size; `--stock` = the walk's
switches off, expected FAIL at step 5). RUN_ALONE, silent, mouse free, lockstep; stops only its own game (headless.Game close
on its PID). Pictures: tools/test-results/new-player-e2e/<step>.png. The end prints a table: step, expected, seen, PASS/FAIL,
seconds. A gate step that fails stops the run; the steps after it are listed as "not reached" (FAIL).
Steps with no state to read: the hint texts ("Space: go on", the prompts), the headers ("Mission Rating", "New challenges"),
the row's words; the pictures show them. The walk to the desk and the laptop is a teleport.

## Proven / not proven
Proven (by reading the code and the static tests on this machine): the order of the pages, where the row is, the switch
values, the gaps above with their lines, that the test parses and uses only existing exports and helpers
(test_menu_gametests_static, lint_tests).
Not proven: anything in a game. The test has not run. G5 and G8 are read from the code only. Whether the C1_2 briefing comes a
second time after the hideout. Whether end_well earns a challenge on C1_1 for a new profile (step 12). The seconds.

## Static results (this machine, 2026-12-27)
- test_menu_gametests_static: 391 checks, 0 failed (the new test is in its list). It failed 1 check before this branch too:
  c47menu_ck_buttons is declared `pub unsafe extern "system" fn` (checkpoint.rs:1035) and the export regex did not allow
  `unsafe`. The regex now does.
- lint_tests new_player_e2e: 1 ok, 0 findings.
- test_features_help: 209 switches read, PASS (no switch changed).
