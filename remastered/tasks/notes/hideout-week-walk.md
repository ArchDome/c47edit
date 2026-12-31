# The hideout week, read from code (b9-prep), 12-31

Tree: J:/GameDev/C47-wt/a3-keysrow, branch b9-prep. Read at 069e7023d. While I read, HEAD moved to ca1de960d (3 commits by
someone else: test_script_parse_static, test_saves_drag. No plugin file changed). Nothing written there.
Build 9 is being built now from 069e7023d (join-11h2/tools/test-results/j11h2/b9/master.log, 03:28). Its features_b9.ini has
every switch below on: hideout_between, hideout_hub, hideout_desk, hideout_rack, epilogue, died_page, economy, newspaper,
rating_laptop, death_load, c52_laptop, ica_box.
Logs: one index of 72k text files under C47-wt/*/tools/test-results (bisect/ and base/ source copies left out).
"b8" = j11h2 build 8, head 5a5f69edc, logs under J:/GameDev/C47-wt/join-11h2/tools/test-results/j11h2/b8/runs/ (12-30 23:10 to 12-31 01:40).
b8 is an ancestor of b9-prep. After b8 these flow commits came in: a2-dead-f9-home (891d1bf04, hideout_flow.rs hf_end),
a2-refusals-speak (F5 / F9 refused on the paper), a2-died-at-home(-2), ica-box-1/2 (death.rs ib_won).

## Switches

All paths are relative to mod/ and tools/presets/playtest/. pt024 means playtest024.ini, playtest024_trial.ini and
playtest024_hideout.ini; ptH means playtest024_hideout.ini only.

| switch | features.ini | pt024 / trial | ptH | b9 build |
|---|---|---|---|---|
| hideout_between | no (834) | yes | yes | yes |
| hideout_hub (mode page) | no (823) | yes | yes | yes |
| hideout_desk | no (854) | not set = no | yes | yes |
| hideout_rack | no (840) | not set = no | yes | yes |
| newspaper | no (361) | yes | yes | yes |
| paper_fade | yes (378) | features default | same | yes |
| economy (payout page) | no (813) | yes | yes | yes |
| notoriety (page 3) | no (800) | yes | yes | yes(*) |
| rating_laptop | yes (355) | yes, RatingLaptop=1 | yes | yes |
| one_end_route | yes (1132) | yes | yes | yes(*) |
| debrief_text | no (813) | not set | not set | no |
| death_load (F9 when dead) | no (426) | yes | yes | yes |
| epilogue (night hideout) | no (875) | not set | yes, Epilogue=1 | yes |
| died_page | yes (880) | features default | same | yes |
| c52_laptop | no (366) | not set | not set | yes |

(*) = not checked in features_b9.ini, read from the preset only.
[LeanRoute] HoldSkipMs=1000 is set in all three pt024 presets.

## The won way, in player order

Every game test but one wins its mission by debrief.end_well (tools/re/debrief.py:39). That is a plugin-side shortcut: code
injected on the game thread sets the objectives, LevelControl state 4, and calls TerminateLevel. Only test_win_home_twice plays
a mission to its end. Teleports between room spots are SHORTCUTs too. The keys after them are real key or pad presses.

| # | step | (a) where | (b) green in a game: test, row, log, date, way | (c) if never green: the shortest test |
|---|---|---|---|---|
| W1 | Mission won by playing (the ExitBox / TerminateLevel state >= 4) | death.rs:223 dh_terminate; :246 hf_end(won) -> hideout_flow.rs:188 (arms the stop; hideout_flow_pure.rs:384 Flow::end). Switch hideout_between | **NEVER green by playing.** test_win_home_twice (no args), b8 runs/win_home_twice.log, 12-31 01:04: FAIL 10 checks / 1 failed. Green: C1_1 played, R93 shot, 1 target kill, objectives, "no paper 10 s after the shot". Red: "C1_1: the paper is up after the won end (0x4000101)". That value means papers shown 1, went on 1, up 0: the paper DID come and was gone before the check ("the walk into the exit: 47 not found"). Cause open. Most likely the test's own walk (d.go keeps pressing keys) turned the paper after its 0.7 s grace. b7 (12-30 22:01) died on a numpy ValueError in the check. With the shortcut: every test below | test_win_home_twice as it is, once its walk into the ExitBox stops pressing keys when c47menu_paper bit 27 rises (test_win_home_twice.py:180, a test fix, not a mod change). Until then a red there stays "cause open". |
| W2 | The paper after the won end; any key after 0.7 s goes on; L / pad Y turn it | paper.rs:475 np_begin (called from death.rs:268); paper_layout_pure.rs:417 key; paper.rs:528 np_next. Switches newspaper, paper_fade | test_menu_gt_paper (no args = 640x480), b8 runs/menu_gt_paper.log, 12-31 01:15, PASS 80/0. Rows: "the paper is up after the won end (shown 1)", "L turns the page", "the pad's Y turns it back", "Enter goes on: the paper goes", "the debriefing laptop comes, page 1 shown". Keys: yes. Win: shortcut. Also test_hideout_trip trip "the paper ... Space" (b8 PASS) | (the played-win paper: W1) |
| W2b | Esc held 1 s on the paper skips the end run (pt024 HoldSkipMs=1000) **with the trip on** | lean_route.rs:121 lr_skip -> rating_laptop rl_skip_begin -> death.rs:365 dh_release. The row's default "Go home" is armed, so by the code it goes home, not to "the next briefing" as the preset's note says | **NEVER green with Between=1.** test_menu_gt_lean_route lean_hold is green (b8 runs/menu_gt_lean_route.log, 12-31 01:23, PASS 107/0) but its ini has [Hideout] Between=0: it lands on the next briefing | test_menu_gt_lean_route plus one argument (e.g. `--between`): part 2 (the hold) with [Hideout] Between=1, checking where it lands (hideout pushed, phase In 13, or the briefing, by the owner's rule). Owner question: home or briefing? |
| W3 | Debriefing page 1 = the payout (reward, cuts, You keep, balance); first Space shows the end, the next turns the page | economy.rs:200 ec_end (decided at the rating's snapshot), :252 ec_build (books once), :276 po_arm; payout.rs:120 po_arm, :134 po_finish, :202 po_frame; rating_laptop.rs:102 rl_begin_booked. Switches economy + rating_laptop (debrief_text off everywhere) | test_economy payout, pro-reload/tools/test-results/mp6/g3/economy_rest.log, 12-30 20:35 (commit fcd60074b): every row green ("the reward first, alone", "the lines come one by one", "Enter: the end at once", "the next Enter: the rating", "C1_3: the account is the booked balance") except **"every sound due was played by the engine" FAIL**. Keys: yes. Win: shortcut. With the trip on: test_hideout_trip money, b8 runs/hideout_trip.log, 12-31 01:02, PASS 195/0 ("booked once", "the payout's Space", page 2 row). test_new_player_e2e --desk 1, j11h2/b6/runs/new_player_e2e_desk.log, 12-30 19:59, PASS 28/0 (step 9 booked once) | Pay-page sounds: red in every payout run. test_menu_gt_pay_rating (A2's: page turns Backspace / pad B, booked once over every turn) has **never passed**. Last run join-9e1-a3/tools/test-results/g9e5/3f_pay_rating_640.log, 12-27 22:37, FAIL 40/3. Rerun `--res 640x480` on b9. |
| W4 | Page 2 "Mission Rating" with the row "< Go home > Next mission"; Left / Right, D-pad, pointer choose | hideout_flow.rs:321 row_up (hideout_flow_pure.rs:687 row_on); keys :335 hf_action, :378 hf_msg (VK Left / Right); pad :345 hf_pad_tick; drawn as page text rating_laptop.rs:482; pointer rating_laptop.rs:504 rl_foot_msg -> hf_choose :332 | test_hideout_trip trip, b8 PASS: "Mission Rating shows the row (bit 26)", "Go home chosen, the stop armed (phase 1, next 13)". Case skip, b8 PASS: "the pad's D-pad right chooses Next mission". Keys: pad yes. hideout_death visit1/visit2 (b8) and e2e (b6) show the same rows | **Keyboard Right / Left and the mouse on the row words: never in a game** (only the pad). test_hideout_trip skip plus one argument (`--keys`): Right arrow instead of the D-pad (bit 23 = 1), Left back (0), Right; and one click on "Next mission" (page_fit_pure FOOT_X_NEXT). |
| W5 | Page 3 Notoriety (pay or keep), page 4 New challenges | economy.rs:430 ec_offer, :436 ec_page (offer set :279). Switch notoriety | test_hideout_trip money, b8 PASS ("page 3 Notoriety, Up Up Enter: paid once"). test_economy won / keep / won_click / keep_click: green rows, mp6/g3/economy.log 12-30 20:11 (the case log FAIL is only from afford). e2e b6 step 11-12 (state 5). Keys and clicks: yes | - |
| W6 | "Next mission" taken: no stop, next briefing at once | hideout_flow.rs:127 (Flow::skip at the next push), desk.rs:61 dk_forget | test_hideout_trip skip, b8 PASS ("no stop: stops 0, phase Idle, Next mission taken once", inventory equal to trip's) | (keyboard / mouse: W4) |
| W7 | The way home: the debriefing's push of <N>_Laptop becomes C0_Training\C0_1_Hideout | airport.rs:88 -> hideout_flow.rs:124 hf_push -> hideout_flow_pure.rs:463 Flow::push, :284 name_of; :163 hw_write (wall cards). Needs C0_1_Hideout.zip (build_mod hideout_zip) | test_hideout_trip trip, b8 PASS ("the hideout pushed, no C1_3_Laptop before it", phase In 13, stops 1, C0_1's LevelControl). test_new_player_e2e --desk 1 b6 PASS (steps 13-14, from C1_1). test_hideout_death visit1 / visit2 b8 rows (from C1_1 and C1_2). Keys: Space through the pages | **Home after C1_3, C1_4, C4_3, C3_1, C2_1, C2_2: never in a game.** The stops are hideout_flow_pure.rs:1011 [11,12,13,14,43,31,21,22]. C1_3 has its own end (death.rs:46 OWN_ENDS, laptop true). Only C1_1 and C1_2 were ever won into the hideout. test_hideout_trip trip plus one argument (`--from C1_3`; NEXT from the stop list, menu_gametest_lib LEVEL), run for C1_3 and C1_4 first. |
| W8 | Arrival: in the room, in his suit, the first visit's arrival line; wall cards and rack judged per copy | hideout_flow.rs:473 hf_frame (:494 arrival, :517 hw_frame, :518 hr_frame); hideout_wall.rs:173; hideout_rack.rs:42 | test_hideout_trip trip, b8 PASS (arrive, suit, not Madman). test_first_hour_game (no args), b8 runs/first_hour_game.log, 12-31 01:30, PASS: "2 the hideout's first visit: the arrival line said once and drawn". test_hideout_rack none some, b8 runs/hideout_rack2.log, 12-31 01:26: 74 checks, 0 FAIL (the shown set, nothing of the rack goes to C1_3). Switch hideout_rack only in ptH and b9 | Day hideout unrated / no training attempt per visit: only in test_win_home_twice (not reached, W1) |
| W9 | Today's paper at the desk (E) | hideout_flow.rs:400 use_now case 1 -> paper_record.rs:327 pr_open; prompt :594 | test_hideout_trip trip, b8 PASS ("desk paper: prompt kind 1", "the page opened is C1_2's (12)"). e2e b6 steps 15-16. Teleport to the desk (shortcut) + the action key (real) | - |
| W10 | Older papers on the wall (E) | use_now case 2 -> paper_record.rs:354 pr_open_tag; hideout_wall.rs | test_hideout_trip trip, b8 PASS (wall_paper, C1_4's page 14). test_hideout_wall PASS 31/0, join-9e1-a3/tools/test-results/dbsp/r4_wall_cured.log, 12-29 10:37. Teleport + key | - |
| W11 | Save and load at home (F5 / F9); Esc menu; the restart key says "you are home" | hideout_flow.rs:254 hf_save_code; :372 MSG_NO_RESTART | test_hideout_trip trip step 7 + pause case, b8 PASS. test_home_saves pro normal visits old_menu, b8 runs/home_saves.log, 12-31 00:14, PASS 137/0. Keys: yes | - |
| W12a | The laptop, Desk=0 (pt024 / trial): E twice within 4 s -> RR_HideoutGo=1 -> the hideout's end made a failed one -> C0_1_Pre renamed <N>_Pre | hideout_flow.rs:428-432, :446 go; death.rs:72-87 dh_terminate_own (turns won into failed); hf_push renames C0_1_Pre | test_hideout_trip trip step 8, b8 PASS ("the laptop twice: RR_HideoutGo sent", "C1_3_Laptop pushed", "loaded exactly once, after the hideout"). Teleport + key twice | - |
| W12b | The laptop, Desk=1 (ptH, b9): one E opens the desk page; Next mission / shop / mode / leave | desk.rs:96 dk_open, dk_msg; hideout_flow.rs:294 hf_desk_go; :602 prompt. Switch hideout_desk (+ hideout_hub) | test_hideout_desk (all cases), j11h2/b3/runs/hideout_desk.log, 12-30 08:22, PASS 165/0 (page, next, shop, leave, resume, new, big). test_new_player_e2e --desk 1, b6, 12-30 19:59, PASS 28/0. Keys / pad: yes, after a teleport | Not on b7 / b8 (not run there). Rerun on b9 |
| W13 | The next mission's briefing laptop (its own first page, MERCERS = the booked balance), shop, power (Space) -> the mission | hideout_flow.rs:175 clear_override, :157 ec_set_pre_scene; the stock <N>_Pre -> <N> -> <N>_Laptop | test_hideout_trip trip / money, b8 PASS ("C1_3_Pre / C1_3 pushed", "47 alive in C1_3", "money: MERCERS = record less ticked gear"). briefing_power = Space (real key) | **Buying a gun on that Equipment page after home and finding it on 47 in the mission: never green.** test_win_home_twice part 4 (not reached: W1). The cheapest alternative: test_hideout_desk shop plus one row (tick one gun, power, the gun and its rounds in 47's inventory) |
| W14 | The next mission won again: a second visit in one game (stops 2, wall shows the first page) | the same code, a second pass | **NEVER green.** test_win_home_twice parts 3 and 5 (not reached). hideout_death visit2 starts from a record already at C1_2: one visit per game | test_win_home_twice (W1 fix first). Without it: test_hideout_trip plus one case (`twice`): after trip step 8, end_well in C1_3, Space through the pages: hideout pushed, next 14, stops 2, the wall shows C1_2's card |
| W15 | Free Play's won mission: no row, back to its own list | hideout_flow.rs:206 end_free_play | test_hideout_trip free, b8 PASS | - |
| W16 | C5_2 won -> the night hideout -> the case, the stair, the title | hideout_flow.rs:130-148 (ep_*), :585 stair prompt; epilogue_end.rs. Switch epilogue (ptH, b9) | test_epilogue_end, j11h2/b4/runs/epilogue_end.log, 12-30 11:04: every row ok (1-10, "Walked into the sun") but verdict FAIL: "12/11 numbered checks passed" is the test's own count (test_epilogue_end.py:455). test_night_hideout_rated (no args), b8, 12-31 01:29, PASS 15/0 | The verdict count: test_epilogue_end on b9, and look at its N_CHECKS |

## The way back after a death, in player order

| # | step | (a) where | (b) green in a game | (c) if never green |
|---|---|---|---|---|
| D1 | 47 dies in a mission: death camera (DeathCamSecs, Accept after 1.5 s), the failed end held; respawn offer when a save exists (Enter = the newest save) | death.rs:448 dh_frame, :272 hold, :361 dh_hold; saves.rs:2546 sv_respawn | test_saves_respawn PASS, join-9e1-a3/tools/test-results/g11e/g_test_saves_respawn.log, 12-28 07:55. The kill is test_death_wait.kill (health 0 + engine vfunc: a shortcut). Enter is a real key | - |
| D2 | F9 while dead (over the body, at the offer, on the Failed laptop); "Load save" opens the list | death_keys.rs:19 dk_f9, :44 dk_frame. Switch death_load (features no; pt024 / ptH / b9 yes) | test_death_load PASS, a3-lod2/tools/test-results/j11g/runs/g_death_load.log, 12-29 19:57 (11g build, not 11h2). Keys: yes | Not since 11g. Rerun on b9 |
| D3 | No save / give up: the "Mission Failed" laptop, Load save / Restart mission (Restart pushes <level>_Pre) | death.rs:649 go_begin, :779 go_frame, :892 go_press | test_game_over, c51-status/tools/test-results/gbc/04_game_over.log, 12-28 04:53: every row ok ("click: Restart mission restarts", "keys: Enter on Restart mission restarts", "Load save loads the save") but FAIL on "the page looks like its golden" (no golden blessed). Last full PASS: death-045/tools/test-results/game_over3.log, 12-26 22:47. Clicks and keys: yes | test_fail_page (Options over the page, the pointer selects): **no game log found** (only statics). Run on b9 |
| D4 | Won but bankrupt: the failed page, "Redo mission" (click, Enter, pad A; the 2 s net) | economy.rs:214 -> death.rs:647 go_bankrupt | test_economy bankrupt / bankrupt_net, pro-reload/tools/test-results/mp6/g3/economy.log, 12-30 20:11: all those rows ok ("Redo mission by click / enter / pad_a ... its account as before"). The log FAILs only on afford | - |
| D5 | **Back into the chain: the replayed mission won -> paper -> pages -> home** (ck_end_ours: our own restart / load is "ours" until 47 plays: checkpoint.rs:292) | death.rs:224 + :246 + :268 all wait for !ours | Pieces only. (1) After F9 + F11 F11 in the mission, a win reaches paper and pages: test_menu_gt_paper (640) b8 PASS ("F9 loaded", "restart: Attempts +1", then "the paper is up"), with Between=0. (2) After a bankrupt Redo, the clean replay won reaches the paper and the debriefing: test_economy afford, b8 runs/economy_afford.log, 12-31 00:16, rows ok up to "the clean replay is not bankrupt", then **FAIL "afford: on to C2_1 with it (None, 10200)"** (the test's fixed Enters vs. the pay pages, cause open), Between not set | **After a DEATH (respawn, Restart mission or F9 dead), a won end that goes home: never green.** test_hideout_trip plus one case (`died`): C1_2, F5, kill, Enter on the respawn offer (a second run: Backspace -> Restart mission), play 2 s, end_well, then trip steps 2-4 (paper, row armed for 13, hideout pushed) |
| D5b | A main-menu load of a MISSION save, then the won end goes home | saves.rs:1714 sv_menu_load (code 0: hf_menu_load does nothing), then W1 | **No log found** with the trip on | test_hideout_menu_load plus one case: a C1_2 save loaded from the menu, end_well, the hideout pushed (phase In 13) |
| D6 | Death at home (day): RR_HideoutGo=2 after 3 s, home again, nothing booked, the next mission stays next | hideout_flow.rs:503-515 (hideout_flow_pure.rs:665 dead_step), :446 go(2); death.rs:72 dh_terminate_own | test_hideout_death visit1 visit2, b8 runs/hideout_death.log, 12-30 23:55: every visit1 / visit2 row ok ("after the death the hideout is pushed again", "no mission on the way home", "the engine record unchanged", "the laptop leads on"). The log's FAIL is dead_f9 only. Kill: shortcut | - |
| D7 | Dead at home, F9: the visit's save loads, or home again; never the training | hideout_flow.rs:199-203 (Flow::home_end, hideout_flow_pure.rs:615), cure 891d1bf04 (after b8) | **NEVER green.** dead_f9 red in b7 (12-30 21:51) and b8 (12-30 23:55): "he came home one way or the other (None)", phase 0. That is the documented pre-cure red. dead_f9_nosave was never run | test_hideout_death dead_f9 dead_f9_nosave on b9 |
| D8 | Quit; a home save loaded from the main menu; the title's Continue goes home | saves.rs:1714/1734 -> hideout_flow.rs:270 hf_menu_row, :260 hf_menu_load; desk.rs:87 dk_continue_home, hideout_flow.rs:293 | test_hideout_menu_load en, j11h2/b6/runs/hideout_menu_load_en.log, 12-30 20:03, PASS 61/0. Older cases late / fail / training / refuse PASS, join-9e1-a3/tools/test-results/gN/nB2042-45, 12-29. local PASS only on mercers29/green_menu_load.log, 12-29 09:59. test_home_saves old_menu b8 PASS. test_hideout_desk resume / leave b3 PASS. Menu clicks by the route (real clicks) | local on 11h2: never. Rerun `en local` on b9 |
| D9 | A death in the campaign's night hideout: "Died at home" written, the white page (died_page), then the title | hideout_flow.rs:136 (Flow::night_death :597, ep_died, dhm_start); died_home.rs:108 dhm_start, :146 dhm_msg. Switches epilogue (ptH, b9) + died_page (features yes) | **NEVER green.** test_night_one_life campaign freeplay, b8 runs/night_one_life.log, 12-31 00:07: VOID, "the night hideout never came after C5_2's win" (only OptionsScreen pushed; enter x79). died_home: statics only | test_night_one_life campaign freeplay on b9. If VOID again, the route into the night hideout (test_epilogue_end's, which reached it on b4) is the cause, not the death |
| D10 | Start again from the title / mode page after quitting (the campaign start, no lost click) | checkpoint.rs menu_route, start_retry_pure.rs | test_menu_gt_start_retry (A2's), join-9d-sus-a3/tools/test-results/g11b/33_start_retry.log, 12-28 07:38, PASS 25/0 | Not since 12-28. Rerun `--res 640x480` |

## Never green, as the player meets them
1. W1: a mission won by playing has never reached a green paper (win_home_twice b8 red, cause open, probably the test's walk keys).
2. W2b: Esc held on the paper with the trip on (the presets' HoldSkipMs=1000): untested; the code goes home, the preset's note says briefing.
3. W3: the pay page's sounds red in every run; test_menu_gt_pay_rating never passed.
4. W4: keyboard Left / Right and the mouse on "Go home / Next mission": untested (pad only).
5. W7: home after C1_3, C1_4, C4_3, C3_1, C2_1, C2_2: never (only C1_1, C1_2).
6. W13 / W14: gear bought after home into the mission, and a second visit in one game: never.
7. D5 / D5b: death (respawn / restart / F9) or a menu load of a mission save, then a won end that goes home: never.
8. D7: dead at home + F9 (cure after b8); dead_f9_nosave never run.
9. D9: death in the night hideout -> white page -> title: never (VOID b8).
10. D3: test_fail_page never ran in a game; test_game_over has had no full PASS since 12-26 (golden only).

## Run list after build 9 (in this order; RUN_ALONE tests one at a time; game tests write to files)
1. `python tests/test_hideout_trip.py` (all cases: trip skip pages_off pages_on money pause free): the won way, W2-W15
2. `python tests/test_new_player_e2e.py --desk 1`, then `python tests/test_new_player_e2e.py --desk 0`: the whole walk from a new profile
3. `C47_AUTO_LAPTOP=0 python tests/test_win_home_twice.py`: W1, W13, W14 (expect the same red at W1 until its walk is fixed)
4. `python tests/test_menu_gt_paper.py`: W2 (+ F9 / restart before the win: D5 part 1)
5. `python tests/test_economy.py payout payout_f9 bankrupt bankrupt_net afford`: W3, D4, D5 part 2
6. `python tests/test_menu_gt_pay_rating.py --res 640x480` (A2's): W3's page turns
7. `python tests/test_menu_gt_lean_route.py`: W2b's base (Between=0)
8. `python tests/test_hideout_desk.py` (all cases): W12b, D8
9. `C47_AUTO_LAPTOP=0 python tests/test_hideout_rack.py none some`: W8 rack
10. `python tests/test_first_hour_game.py`: W8 arrival line
11. `python tests/test_home_saves.py pro normal visits old_menu`: W11, D8
12. `python tests/test_hideout_menu_load.py en local`: D8
13. `python tests/test_hideout_death.py visit1 visit2 dead_f9 dead_f9_nosave`: D6, D7 (dead_f9 should turn green on b9)
14. `python tests/test_saves_respawn.py`, `python tests/test_death_load.py`, `python tests/test_game_over.py`, `python tests/test_fail_page.py`: D1-D3
15. `python tests/test_menu_gt_start_retry.py --res 640x480` (A2's): D10
16. `C47_AUTO_LAPTOP=0 python tests/test_night_hideout_rated.py`, `python tests/test_epilogue_end.py`, `python tests/test_night_one_life.py campaign freeplay`: W16, D9

New rows / arguments that would close the never-green steps (not written; send to the test owners): win_home_twice's walk stops at
the paper (W1); lean_route `--between` (W2b); hideout_trip `--keys` on skip (W4), `--from C1_3` (W7), case `twice` (W14),
case `died` (D5); hideout_menu_load case "mission save then win" (D5b); hideout_desk shop row "tick, power, carried" (W13).
