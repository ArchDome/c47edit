# What 047 can turn on

Branch a2-ready-047, on a2-b11-join13 75fae6995. Written 2027-01-01 by reading only. No game, no build, no test game was run.

What is listed: every switch that ships "no" and that join13 adds, or changes the work behind.
- Part 1 (the eleven merges in b11-pile.md "Join 13") and part 2 (stats-check, hideout-look, static-reds12, tips-toggle,
  recognise-stages, easy-tips) are in join13 75fae6995.
- Part 3 is NOT in join13 yet. It was read in C:/GameDev/C47-a2-lb10 at: ending-page 547cae710, casings 1c98eefcd,
  recognise-stages b93d30ba6, card-hide 07e717dd4 (holds sword-duel 1d0ac75a3), leaderboard 4b84cba33, cut-words cded43751,
  cut-letters d0d86035c (branch a2-cut-letters), hideout-boot 113605ee4. Their tests run only once part 3 is merged.
- Part 3 with no switch: static-reds12 61643a440, scan-counts 27036e551, load-wait 851223ed9, course-player 1241a45e4,
  stuck-void 0bb6a0ab9 (tools, tests and rules only). tips-toggle 3a133d1ce is already in join13.
- Other "no" switches of the tree (about 190 in all) are not on this page.

How to read a line: what the player gets; where the game row is written; the test; minutes of game.
- Minutes: the test's own cases, waits and timeouts, counted at about 3 minutes a game (the rule of a3-queue-join11.md).
  "guess" = counted that way. "from runs" = two clock times of past runs in a note.
- Build: B0 = the join's normal TEST install (mod/features.ini as it is). The B0 tests write their own ini or level copy,
  so the switch need not be on in the install. Other builds (CW, OP, EP, TEST_BUILD) cost a build first.
- A PASS frees a switch only for what the test reads. Where a person must still look or listen, the line says so.
- "Needs X (no)" = the switch does nothing useful while X is off, and X also ships no.

## Order: cheapest first (game minutes per switch freed)

### On B0: one install for all of these

1. cut_letter_boris, cut_letter_pablo, cut_letters_1989 (three switches, one test; part 3)
   - Player gets: the unused letters lie on the targets' desks (Lee Hong, Pablo, Kovacs) and can be picked up and read.
   - Row: owed_games.txt of a2-cut-letters, `4|B0|python tests/test_cut_letters_game.py`.
   - Test: test_cut_letters_game.py (three games: C1_4, C4_3, C5_1; 8 s of play each, then the pickups).
   - About 6 minutes, guess. 2 minutes a switch.
   - Still a look: the page the item menu shows when a letter is read.

2. load_plain_curtain
   - Player gets: loads show black with the spinning gun, no level picture; two rows in Options > Post FX & camera.
   - Row: owed_games.txt `4|B0|python tests/test_tips_toggle_game.py` (a2-tips-toggle).
   - Test: test_tips_toggle_game.py, cases on and off (two games, main menu only, timeout 150 s each).
   - About 3 minutes, guess.
   - Not read by it: a real load with the plain curtain (test_loading_tips_game.py plays loads).

3. dejavu_line (part 3)
   - Player gets: the first time 47 walks into a hospital corridor in C5_1, a thought of his shows as text.
   - Row: owed_games.txt of a2-cut-words, `4|B0|python tests/test_cut_words.py dejavu`.
   - Test: test_cut_words.py dejavu (one game, own C5_1 copy, about 75 s of steps).
   - About 3 minutes, guess.

4. ica_box
   - Player gets: buy several long guns in the laptop; one on 47, the rest in a case near the start.
   - Row: owed_games.txt `4|B0|python tests/test_shop_longguns.py`; b11-pile.md J13-1.
   - Test: test_shop_longguns.py (one game on C1_2's laptop, the start, one restart). `--stock` = expected red.
   - About 5 minutes, guess.
   - Still a look: three guns ticked, prices, untick refunds, all ticked again after the restart.

5. hand_tips
   - Player gets: on Mom and Easy, a short line names the keys the first times 47 holds a knife, the fibre wire or a coin.
   - Row: owed_games.txt `4|B0|python tests/test_hand_tips.py` (a2-easy-tips).
   - Test: test_hand_tips.py, parts wire and knife (C1_4; wire waits 61 s twice). `--stock` = expected red.
   - About 7 minutes, guess.
   - Needs knives (no) for the knife line. The coin line is not in this test.

6. coin_gesture
   - Player gets: 47 swings his arm to throw a coin; his hand is empty until it lands.
   - Row: b11-pile.md J13-2 (not in owed_games.txt).
   - Test: test_coin_gesture.py, then `--off` = must FAIL (one game each, C1_2).
   - About 7 minutes a run, from runs (coin-gesture.md: --off 10:07, PASS 10:14 on its own branch build). Due again on join13.
   - Still a look: the swing; crouched, first person and ladder throws with no swing.

7. score_pages (the leaderboard rides on it; part 3 for the board)
   - Player gets: each mission's last and best won run, and a local board over all profiles on this PC. Nothing online.
   - Row: owed_games.txt of a2-leaderboard, `4|B0|python tests/test_leaderboard.py`. The score pages' own test_score_page.py
     [desk|title] is in tasks/notes/a2-score-page/NOTE.md only, not in owed_games.txt.
   - Tests: test_leaderboard.py (one game, menus) and test_score_page.py desk and title (two games).
   - About 8 minutes, guess.
   - Needs profiles (no).

8. recognise_stages (part 3 adds the colleague's "leave" line, b93d30ba6)
   - Player gets: a guard in 47's own outfit who sees through him warns first; if 47 walks off, he lets him go.
   - Row: owed_games.txt `4|B0|python tests/test_recognise_stages.py`.
   - Test: test_recognise_stages.py, cases ladder, leave3, other, old (four games, C1_4; stage times 7 s and 6 s). `--off` = red.
   - About 10 minutes, guess.
   - Needs suspicion_stages (no). Still a look and a listen: the walk-up, the gun out, the "leave" line.

9. mess_bill (part 3)
   - Player gets: the cleaners bill each casing of 47's left lying and each thing his shot or blow breaks; the fire axe's pane is free.
   - Row: owed_games.txt of a2-casings, `4|B0|python tests/test_mess_bill.py`.
   - Test: test_mess_bill.py, cases hits, shots, off, axe (four games: C1_2 three times, C2_2 once).
   - About 10 minutes, guess.
   - Needs clean_scene (no) for the casings half.

10. searchlight
    - Player gets: in Plutonium Runs Loose a helicopter with a searchlight comes once Boris is warned. Nobody in it finds 47.
    - Row: b11-pile.md J13-3 (not in owed_games.txt).
    - Test: test_searchlight.py, then `--stock` = red. Parts alarm, stopped, saves, game: four games on C2_2.
    - About 15 minutes, guess. It passed once on its own branch (searchlight.md, 2027-01-01); due again on join13.
    - Still a listen: nobody has heard the rotor.

11. laptop_news
    - Player gets: two laptop messages cut from the Lee Hong mission come during play; the map opens with the way in view.
    - Row: b11-pile.md J13-6 (not in owed_games.txt).
    - Test: test_laptop_news.py and `--res 640x480` (two whole rounds on C1_4: figure, F5, the herbalist, F9, restart).
    - About 20 minutes: 10 a round, from runs (laptop-news.md: 03:22 and 03:33). It passed before a2-news-view; the map part is new.
    - Still a look: the first map picture shows the way.

12. view_after_load
    - Player gets: after a load the camera looks the same way as at the save, not straight over 47's back.
    - Row: b11-pile.md J13-4 (not in owed_games.txt).
    - Test: test_load_view.py (19 start cases, 7 load routes, one a new game process) and `--roof` (C2_1). `--stock` = red.
    - About 25 minutes, guess. It passed once on its own branch (load-view.md, 11:04, 55 checks).

13. sword_duel (part 3; card-hide rides on it)
    - Player gets: Lee Hong circles, takes a guard and springs back when hit; a new challenge card, Blade to Blade.
    - Row: owed_games.txt of a2-sword-duel, `4|B0|python tests/test_sword_duel.py`.
    - Test: test_sword_duel.py, cases duel, hit, off, card_kit, card_found, card_brought, card_off (seven games; the fight
      waits up to 60 s; the card cases take the real way into C1_4).
    - About 20 minutes, guess.
    - Not read by it: the pause page's card count with sword_duel on and challenges_more off (card-hide; see the end).

### Each needs its own build first

14. flashback_subs (part 3) - build CW (flashback_subs = yes)
    - Player gets: English subtitles in the three short memory scenes where the player's language has none.
    - Row: owed_games.txt of a2-cut-words, `4|CW|python tests/test_cut_words.py flash`. On B0 it is VOID.
    - Test: test_cut_words.py flash (three scenes, 25 s each).
    - About 5 minutes, guess, plus the build.

15. hideout_boot (part 3) - build OP
    - Player gets: after the profile pick the game starts at home; the laptop offers Campaign and Free Play.
    - Row: owed_games.txt of a2-hideout-boot, `4|OP|python tests/test_hideout_boot.py`.
    - Test: test_hideout_boot.py, cases mid, free, new, won (four games, menus and the hideout).
    - About 10 minutes, guess, plus the build.
    - Needs hideout_hub, hideout_between, hideout_desk (all no).

16. respawn_item (the coin-bare cure in part 1 made its build finish) - build TEST_BUILD (coin and respawn_item = yes)
    - Player gets: the laptop before The Setup sells respawns for the last two missions. Not on Professional.
    - Row: b11-pile.md J13-7 (a full build, then a C1_1 / C5_1 start and a look).
    - Test: test_respawn_item.py (static, shop, off, bullets; its static part reads the built C5_1 and C5_2).
    - About 12 minutes, guess (a3-queue-join11.md row 53 says ~12; it passed then).

17. epilogue (part 3 ending-page changes its pages) - build EP (epilogue, hideout_between, hideout_hub, ending_film)
    - Player gets: after the last mission 47 is home at night; take the case or not; the campaign page names the ending.
    - Rows: owed_games.txt `4|EP|` test_epilogue_end.py, test_ending_continue.py, test_ending_film_hideout.py.
      test_night_not_won.py (ending-page holes 4 and 5) is not in owed_games.txt.
    - About 30 minutes for the four, guess, plus the build (test_epilogue_end_static.py first: it builds the night hideout).
    - Needs hideout_hub (no). No test at all for holes 3 and 6 (Epilogue=1 with Hub=0; a Free Play save in the night hideout).

### No game test written: a run frees nothing yet

- challenges_more (card-hide 07e717dd4 changes what it shows): a card that cannot be earned is in no list and no total.
  The card-hide note names the case to write next: test_menu_gt_challenges.py with Duel=1, More=0, count the cards.
- hideout_between (hideout-look, part 2): the gun shelf stands on crates. No test; a person must look at it at home.
  The switch's own row, test_hideout_trip.py (OP), is old and not about the shelf.

## Sums (all guesses unless marked)
- B0, lines 1 to 13: about 140 minutes of game for 15 switches. Lines 1 to 6 alone: about 31 minutes for 8 switches.
- Other builds, lines 14 to 17: about 57 minutes for 4 switches, plus four builds.
- Six of the switches still need another switch that ships no (knives, profiles, suspicion_stages, clean_scene, the hideout ones).

## Proven / not proven
- Proven by reading: the switch list (features.ini and c47rr_labels.py diffs of each merge and each part-3 head), the rows
  (owed_games.txt, b11-pile.md, the notes), the tests' cases, waits and timeouts.
- Not proven: every minute marked guess; that any test passes on join13; anything in part 3 after its merge.
