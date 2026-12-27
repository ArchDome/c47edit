# Job 173: the first five minutes, with every switch on (walk-through, notes only)

Branch `a2-first-five` on `a2-join-trial-4` (9f945793). No game was run and nothing was compiled. No code was changed.
Everything below comes from reading the code and the notes. FACT = seen in code or data (file:line, plugin files are in
`plugins/c47menu/src/`). GUESS = my inference, not proven. "Every switch on" means each feature in `mod/features.ini`
is set to yes, including the ones that are off by default: `profiles`, `hideout_hub`, `newspaper`, `economy`,
`notoriety`, `loading_tips`, `armory`, `mom`, `second_wind`.

Pictures (computed sight, untracked: `*.png` is gitignored):
- `tools/test-results/first-five/stretch1.png`: from the title to the first mission.
- `tools/test-results/first-five/stretch2.png`: from the first mission's end into the next one.
- They are made by `tools/first_five_sheet.py`. Run `tools/paper_local_mock.py` first to get the paper tile.

## 0. Four facts that shape both stretches
1. **The hideout cannot be reached on this branch.** FACT:
   - `hideout_flow_pure.rs` is a rule with unit tests only. There is no `mod hideout_flow` in lib.rs, no switch, and no
     `C0_1_Hideout.zip` in build_mod.
   - The trip (`tasks/notes/hideout-trip/PLAN.md` on `a2-hideout-trip`) is a plan only. That branch is not joined, and its
     plan says: "Nothing of the trip is built yet".
   - The hideout is shown below as **planned**.
2. **A new player never sees the mode page or the campaign page.** FACT:
   - `mode_pure.rs:66 skip_hub`: a profile with no mission done and no one-life run leaves the stock title as it is.
   - `mode_page.rs:111` then returns.
3. **With `profiles` on, the profile list comes before the title** (PickAtStart, `profiles.rs:226-231`).
   - FACT in code, not proven in a game.
   - `a2-mode-page/PLAN.md:130` warns that after a pick the player may land on the level list without seeing the title.
4. **With the newspaper on, the laptop's end pages never show.** FACT:
   - The end goes paper, then the old MISSION COMPLETE panel, then the stock laptop. `death.rs:216` holds the end for the
     paper, and `dh_hold_now` calls `rl_drop()`.
   - `paper.rs:411` says: "RatingLaptop is not on this tree".
   - So the pages "Mission Rating", "Notoriety" (the pay page) and "New challenges" appear only with the newspaper off.
   - Stretch 2 therefore has two routes:
     - **Route A:** literally every switch on.
     - **Route B:** the newspaper off, everything else on.

Keys everywhere (FACT, `input.rs:105-138`, build_mod.py:2132-2140, `menu_keys` on):
- Keyboard: arrows = Up/Down/Left/Right, Enter = Accept, Backspace = Back.
- Pad: D-pad and left stick move, A = Accept, B = Back, RB/LB = PageNext/PagePrev, Start = Menu (Esc in a mission).
- Pad repeat: 400 ms delay, 120 ms rate.

## 1. Stretch 1: from the title to the first mission

### 1.1 Intro films (stock)
- **Keys:** Esc (pad Start) skips each film. There are two intro movies and a cinematic
  (`tools/re/headless.py:2167-2172`; test route `menu_gametest_lib.py:272`).
- **Presses:** 3.
- **Hold:** the film lengths are not in the code. The files are the engine's own `.ANM` format, and I did not measure them.
- **Text:** none. The mod's skip prompt is not drawn over movies (`skip_hint.rs:8`).

### 1.2 Title / main menu (stock, plus mod lines). Shortest route: not passed (PickAtStart)
- **Keys:** arrows and Enter, pad as above. The first arrow press jumps to the nearest button, which is Credits, because
  the pointer starts at 0,0 (`menu.rs:496`).
- **Presses:**
  - If the title shows: 3 (arrow, Right, Enter).
  - GUESS: plain Enter may already start it (the tests press Enter there).
- **Hold:** none. Attract demos never start because none ship (`tools/rr_demos.py`).
- **Text:**
  - Stock buttons: `Credits`, `Start game`, `Options`, `Quit`.
  - Mod button: `Load game`.
  - `Front pages` shows only when the book has a page, so never for a new player.
  - Bottom left: `Remastered and Restored v0.14` (`native_ui.rs:133`).

### 1.3 Profile list (stock StateLoadGame page)
- **Keys:** menu keys. Esc / B goes to the title.
- **Presses:** about 2 (GUESS: one arrow to a button, then Enter on New).
- **Hold:** none.
- **Text:** stock only. The buttons are Delete, New, Cancel and Ok, plus one row per profile.

### 1.4 New game, plus the mod's rules panel (`newgame.rs`)
- **Keys:**
  - Name box: keyboard only (`profiles.md:94`).
  - Difficulty slider: Left / Right.
  - Permadeath: Tab, LB / RB, or a click.
  - The Mom notch (`mom` on): Left at Easy.
- **Presses:** about 3 (GUESS: at least one letter, then arrow and Enter on Ok).
- **Hold:** none (polls every 100 ms).
- **Text (`newgame.rs:261-294`), for the Normal setting:**
  `NORMAL` / `Saves: 5 per mission` / `Guards notice you at the usual pace` / `Suspicion meter: shown` /
  `Respawns: 5 per mission (soon)` / `Can be changed mid-campaign;` / `trophies follow the lowest one` /
  `Permadeath: off` / `One life for the whole campaign` / `Tab, LB / RB or click: switch` /
  `(takes effect in a later version)`.
- **Other settings:**
  - Easy: `Guards notice you slowly (x0.6)`, `Respawns: unlimited (soon)`.
  - Professional: `Saves: none`, `Guards notice you fast (x1.4)`, `Suspicion meter: hidden`,
    `Respawns: none (death ends it)`.
  - Mom: `MOM   (Right: Easy)` and `Instinct: 2 minutes when Instinct is on`.

### 1.5 Level list (stock StateSelectLevel)
- **Keys:** with menu_keys, Enter selects a row and Enter again starts (`features.ini:629`).
- **Presses:** 2 (the C1_1 row, then Enter). GUESS: 1 if C1_1 is already lit.
- **Hold:** none.
- **Text:** stock rows. Level pictures are off: `LevelPictures=0`, with no feature switch (build_mod.py:2020).

### 1.6 Mission load (`C1_1_pre`, stock)
- **Keys:** none.
- **Presses:** 0.
- **Hold:** about 0.6 s, plus the real load (`loadscreen.rs:212`).
- **What shows:** the mission's own 640x480 picture, with a red bar along the bottom.
- **No tip.** Loading tips are drawn only on the mod's load curtain. That curtain goes up only for F9, a load from the
  save list, or a respawn (`saves.rs:904/1239/1843`). This is FACT.

### 1.7 Briefing laptop (stock pages, mod keys)
- **Keys:**
  - Space starts the mission (`laptop_space`). Esc does nothing here (`ls_pure.rs:32`).
  - Backspace = Back.
  - Map page: PageUp/PageDown zoom.
  - Pad: Start = power, which starts the mission; A = click; B = back; sticks pan the map; LT/RT zoom.
- **Presses:** 1. The stock kit needs no shop step.
- **Hold:** none from the mod. GUESS: the stock laptop opens with its own animation of about 2.5 s ("triangle",
  `death.rs:473`).
- **Text:**
  - Stock pages.
  - The mod draws `Space: start the mission` bottom left (`laptop.rs:359`). There is no pad text for it.
  - Shop: `[2x]` on pistol rows, the `MERCERS` label, a `Coin` row.
  - `armory` adds nothing on a first mission.

### 1.8 Arrival film `C1_1_HitmanArrive`
- **Order:** the scene log goes `_pre`, level, `_Laptop`, HitmanArrive (`saves-c5_1-load.md:15`). GUESS: the player sees
  it after the briefing.
- **Keys:** Esc / pad Start skips. Space does not skip.
- **Presses:** 1, or 0 if the player waits.
- **Hold:** about 20 s (`saves-handoff.md:123`).
- **Prompt (`skip_hint.rs:48-49, 111`):**
  - Any press shows a prompt for 4000 ms: `Esc to skip`.
  - **The pad text is cut** to `Esc / Start to ski`. Line 49 copies 15 of the 16 letters of `" / Start to skip"`. FACT,
    checked by hand. It is a one-character bug, reported here and not fixed: this job makes no code changes.
- **After the film:** control. 47's restored line `1H` starts 2 s into the level and lasts about 11.5 s
  (`rr_intro_lines.py`).

### 1.9 The returning player's way (mode page and campaign page, `hideout_hub` on)
These replace 1.3-1.5 once a mission is done. GUESS: how a returning player reaches the title after PickAtStart is not
proven (see fact 3).

**Mode page, "Choose your work"** (`mode_page.rs`, `mode_pure.rs`):
- **Keys:**
  - Up / Down choose, Enter goes, Esc / Backspace goes back.
  - Pad: D-pad, A, B.
  - Mouse: hover, then click.
- **Presses:** 1. It opens on the last mode used.
- **Hold:** none.
- **Text (`mode_pure.rs:263-315`):**
  - `Choose your work`
  - `CAMPAIGN  (on)` with `Next: <tag>. Briefing, shop, go.`
  - `FREE PLAY` with `Missions done: <n>. Any of them, your own kit.` (locked: `Finish a mission first.`)
  - `ONE TICKET` with `One life. Own purse, own guns. From C1_1.` or `Run on: next <tag>, purse <12.000>.`
    (locked: `Win the campaign first.`)
  - Hint: `Up / Down: choose   Enter: go   Esc: back`
  - The stats page is drawn beside it: `Mission ratings` and the pie, `Kills: n`, `   targets n`, `   guards n`,
    `   civilians n`, `Times detected: n`, `Deaths: n`, `Missions finished: n`, `Time played: <h> h <m> min`,
    `Challenges: n of m`, `Loading a save does not undo these totals.`, `Counted since <date>`.
  - Before the first finished mission the pie reads:
    `No campaign mission finished yet: the pie comes with the first one.`

**Campaign page, "CAMPAIGNS"** (`campaign_page_pure.rs:275-356`):
- **Keys:**
  - Arrows, Enter, Esc. N = new, R = rename, Del = delete.
  - Pad: A, B, X = delete, Y = rename.
- **Presses:** 1. It opens on the campaign in use.
- **Hold:** after Enter, the plugin clicks through Start game, the profile, the row and Ok by itself (`checkpoint.rs`).
  - Timing: first step at 500 ms; per click about 0.5 + 0.25 + 1.2 s; re-checks every 300-400 ms.
  - GUESS: about 10-12 s of visible clicking.
- **Text:**
  - Head: `CAMPAIGNS`, `<n> of 6 used`.
  - Each row: `<name>`, `<difficulty>[, permadeath]`, `$ <money>`; then `Mission <i>: <title>`; then
    `[####--------] <k> of 12 missions`, `Last save: <date>`.
  - Last row: `+ Create new campaign`.
  - Footer: `Enter/A: go  N: new  R/Y: rename  Del/X: delete  Esc/B: back`.
  - The new-campaign form, rename and delete pages are as in `campaign_page_pure.rs`. They are not on the shortest way.

### 1.10 The hideout before the first mission
Never: a hideout stop comes only after a won mission (`hideout_flow_pure.rs:7-13`), and it is not built (fact 1).

## 2. Stretch 2: from the first mission's end into the next one (C1_1, then C1_2)

### 2.1 Mission end (stock)
- The level's own exit. No mod screen.
- **Presses:** 0. The stock length is not measured.

### 2.2 Newspaper (Route A; `paper.rs`, `paper_layout_pure.rs`)
- **Keys:**
  - Any key or mouse button goes on. L turns the page between English and Chinese.
  - Shift, Ctrl, Alt, Win, F12, volume and similar keys pass through to the game.
  - Pad: Y turns the page; any other button goes on, when it is released.
- **Presses:** 1.
- **Hold:** 700 ms. Every press in the first 700 ms is eaten (`GRACE_MS`, `paper_layout_pure.rs:218`).
- **Text for C1_1:**
  - Paper: `The Kowloon Lantern`. Motto: `Lit every evening since the typhoon of '52`.
  - Headline from `c1_1.<loud|found|vanished>`, for example `NEGOTIATOR FOUND|DEAD BEFORE TALKS`.
  - Sub line by class, for example `No witness, no weapon, no theory`.
  - Story, for example `The negotiator was found dead on the eve of a meeting meant to end a feud. Both families deny any
    part. Neither is believed.`
  - Up to 4 fact lines, for example `Neighbours counted {shots} shot{shots:s}.`
  - A picture caption, for example `The scene this morning.`
  - Two ads.
  - Foot line: `L / Y: 中文`.
  - There is no "press any key" line. Only that foot line is drawn (`paper_gdi.rs:371-385`).
- **Picture:** the sheet uses the mock `paper-local/2_kowloon_en.png`. It shows the Hong Kong look with C2_2's text,
  not C1_1's.

### 2.3 MISSION COMPLETE panel (Route A; `rating.rs:719-764`)
- **Keys:** Enter, Space, E or a left click. Pad A.
- **Presses:** 1. The paper's press does not carry over.
- **Hold:** none.
- **Text:**
  - `MISSION COMPLETE`, then the rating: `Silent Assassin` / `Badass Assassin` / `Professional` / `Hitman` / `Butcher` /
    `Mass Murderer`.
  - Left column: `Time taken`, `Targets eliminated`, `Guards killed`, `Civilians killed`, `Bodies found`, `Witnesses`,
    `Times spotted`, `Alarms raised`, `Outfits changed`, `Sedated`.
  - Right column: `Shots fired`, `Hits`, `Misses`, `Accuracy`, `Headshots`, `Headshot kills`, `Non-head kills`,
    `Hits taken`.
  - `Badass slips N of 1`, then `Notoriety: N (+d)`.
  - One of: `Silent Assassin missions: n/12` / `Congratulations! Your first Silent Assassin.` /
    `SA every mission for an exclusive weapon: n/12`.
  - `Profile: <name>   Best: m:ss[  NEW RECORD]`, then `Time trophy: Gold|Silver|Bronze` or `No time trophy`.
  - Footer: `Press Enter (or click) to continue`, or `Press A to continue` with the pad.
- **Picture:** a crop of `pro-names/now.png`. It is an older single-column mock.

### 2.4 Debriefing laptop, page 1 (stock page, mod money rows)
- **Keys:** stock next (the arrow button or Enter). Backspace = back. Esc / pad Start = power.
  - `laptop_space` does not apply here: no Space, no hint (`ls_pure.rs:57-61`).
- **Presses:** 1. GUESS: power leaves the laptop and goes on to `C1_2_pre`.
- **Hold:** the stock page types objectives, reward and "Success" over about 10 s (`rating-on-laptop.md`).
  - GUESS: power works while it types.
- **Text (economy rows, `economy.rs:261-283`):** `Mission reward` 13.000, `Expenses` (-spent), `Cleaners` (-bill),
  `Income`, then the stock `Success`.
- **The pay row** is here (in Route A there is no separate pay page).

### 2.5 Route B only (newspaper off): pages 2-4 of the same laptop (`rating_laptop.rs:293-318`)
**Page 2, "Mission Rating":**
- The panel's rows in laptop green, without `MISSION COMPLETE` and without the footer.
- **Presses:** 1. **Hold:** none.

**Page 3, "Notoriety"** (the pay page; only with `economy` on and notoriety above 0; `economy.rs:340-353`):
- **Text:** `Reduce Notoriety` / `Notoriety: N of 100. Guards notice a known face sooner.` /
  `The Agency can make people forget. It is not free.` / `Notoriety: N -> M` / `Price: X` / `Balance: B -> B-X` /
  `Pay X` and `Keep the money`.
  - Without enough money: `Not enough money` and `Continue`.
  - After paying: `Arranged` / `Your notoriety is down to N.` / `Balance: B` /
    `The right people have forgotten your face.`
- **Keys:** Up/Down choose; Enter. The default is Keep.
- **Presses:** 1. **Hold:** none.

**Page 4, "New challenges"** (only when this end earned some; `chal_page.rs:248-274`):
- **Text:**
  - Title `New challenges`.
  - One card per challenge: the name, the text, then `YYYY-MM-DD  <difficulty>`.
  - Foot: `C1_1: N of 13`.
  - C1_1 cards that can be earned: `Silent on Easy|Normal|Professional`, `Badass on ...`, `Own Suit`,
    `Silent in Own Suit`, `From the Street`.
  - The four "Part" ones never show here: Clean Scene, Loud and Clear, Needle in Kowloon, The Long Way Down.
- **Hold:** no lock. Each card sharpens from grey 0.6 s after it starts, over 1.2 s, and the cards start 0.4 s apart. With
  4 cards the last is in full colour at 3.0 s.
- **Pictures:** the card pictures are not copied by build_mod, so the cards are dark (`chal_page.rs:18-19`).
- **Presses:** 1.

### 2.6 Briefing and shop for C1_2 (same laptop, stock pages)
- **Text:**
  - The economy shop line: `The best goods from Y Mercers` or `Better goods from X, the best from Y Mercers`.
  - The `MERCERS` label.
- **Presses:** 1 (power).
- **Hold:** none from the mod.

### 2.7 The hideout (PLANNED only: trip plan D4-D6, not on this branch)
- **On the panel:** a new row `< Go home >` / `< Next mission >`. Go home is the default, so it costs 0 presses;
  Left / Right switch it.
- **Order:** debriefing, then the next briefing and shop, then the hideout loads in place of `C1_2`.
- **Inside:** prompts at the bottom centre.
  - `Read today's paper`: the action key / pad A opens it; Esc closes it.
  - On the wall: `Read: <mission title>`; at today's place `Today's paper is on the desk`; at an empty place `Not done yet`.
  - At the laptop: `Laptop: on to <mission title>`, then `Press again to go`.
  - With the newspaper off: `No front pages kept`.
- **Presses:** 2 at the laptop, plus the walk to it (seconds not known), plus 2 for each paper read.
- **Risk:** the plan's risk 6 says C1_2's briefing may come a second time after the hideout (1 more press).
- **No string of this exists in the source yet.**

### 2.8 Load and the next film
- **Load:** `C1_2_pre`, about 0.6 s plus the load. There is no tip, for the same reason as 1.6.
- **Film:** C1_2's opening film. GUESS: a must-finish part plus a skippable camera (`skip-prompt.md`).
  - Presses: 1 (Esc), GUESS.

### 2.9 Pages that are not on the way
- **The challenges pause page:** Esc pause menu, then challenges (`chal_page.rs:36-44`). It needs `hideout_hub`.
- **The stats page:** only beside the mode page (1.9).
- **The clean report and the mess counters:** no screen. They only feed the paper's fact lines.
- **The death path in the first minutes** (for reference):
  - The death camera is cut after 4 s when a save is ahead; Accept cuts it after 1.5 s.
  - The respawn offer: `Enter = respawn at the latest save|Backspace = give up`.
  - The failed laptop: its buttons come 1.5 s after "Failed": `Load save` / `Restart mission`. 1 press.
  - A respawn or load shows the curtain and a loading tip.
  - On Normal with no F5 yet there is no offer (GUESS from the rules).

## 3. Totals

Presses are the fewest to go on. Hold s is what the code holds whatever the player does; real load times are not
included. Watch s is with every film and typed page left to run.

| Stretch | Route | Screens before play | Presses | Hold s | Watch s (more) | How sure |
|---|---|---|---|---|---|---|
| 1 | new player (intros, profile, new game, level list, load, briefing, film) | 9 | **12** | **~3.1** (0.6 load + ~2.5 laptop opening) | +20 (film) + intro films (length unknown) | intros, level list, briefing and film FACT; profile 2 and new game 3 GUESS |
| 1 | returning player via mode + campaign page | 8 | **~9** (3 intros, ~2 profile, 1 mode, 1 campaign, 1 briefing, 1 film) | **~14-16** (~10-12 auto-clicks + 0.6 + ~2.5) | +20 (film) | auto-click time GUESS |
| 2 | A: every switch on (paper, panel, debrief, load, film) | 5 | **4** (paper, panel, power, film skip) | **~1.3** (0.7 paper + 0.6 load) | +~10 (debrief typing) + C1_2 film | the power-on-debrief jump is a GUESS |
| 2 | B: newspaper off (debrief, rating, pay, new challenges, briefing, load, film) | 7 | **6** | **~0.6** | +~10 typing +~3.0 cards | FACT, except the film |
| 2 | A plus the planned hideout | 6-7 | **6-7** (+2 at the laptop, +1 if the briefing repeats) | ~1.3 + 2 loads | + the walk + reading | plan only |

## 4. Proposals (owner decides; nothing changed)

**Top 5:**
1. **Pick one end route, so the newspaper does not hide the end pages.** With the newspaper on, the player never sees
   "New challenges" or the notoriety pay page (fact 4). Two options:
   - (a) After the paper, go to the laptop route and drop the old panel.
   - (b) Keep the panel, and put a one-line strip on it: `New: Silent on Normal, Own Suit (4 of 13)`.
2. **Paper and panel can share one screen.** Three summaries of the same mission come in a row: paper, panel, and the
   typed debrief. Put the rating word and 4 numbers (time, kills, spotted, accuracy) in a column on the paper's side, and
   open the full panel only on a key. That saves 1 screen and 1 press.
3. **One key skips the whole end run.** Hold Start / Esc for 1 s on the paper or the panel to go straight to the next
   briefing. Also, the panel's Accept could finish the debrief's 10 s of typing at once.
4. **A new player goes straight to C1_1.** After Ok on the new-game screen, a new profile has only Training and C1_1 to
   play. Skip the level list and push C1_1. That saves 2 presses and 1 screen; the stretch drops to about 10 presses.
5. **One rule for the laptop's keys.** On the briefing, Space starts and Esc does nothing. One minute later, on the
   debriefing, Esc is power and Space does nothing, and there is no hint. Use Space (pad Start) = "go on" on every
   laptop, and show the same bottom-left hint on all of them.

**More:**
6. **Too many screens in a row:**
   - Stretch 1 has 9 screens before 47 moves.
   - Route B has 6 laptop pages in a row. The rating (page 2) and the new challenges (page 4) could share one page.
   - The notoriety offer could be one line on page 1 under "Income": `Pay X to lower notoriety: P`.
7. **Loading tips are never seen in the first five minutes.** The curtain goes up only for loads and respawns (1.6).
   Show one tip on the briefing laptop's hint line, or under the paper. Otherwise the switch is invisible until the first
   death.
8. **The skip prompt's pad text is cut** to `Esc / Start to ski` (`skip_hint.rs:49`, copy 16 letters, not 15). This is a
   bug, not a choice.
9. **Pad hints are missing.** These show keyboard words only, even with the pad last used:
   - `Space: start the mission`
   - the mode page hint and the free-play hint
   The paper, the panel and the tips already switch.
10. **The new-game panel promises things that are not built.** Four lines end in `(soon)` or
    `(takes effect in a later version)`. Hide them until they work.
11. **The mode page's third name differs:** the code says `ONE TICKET`, the stats mock says `ONE LIFE`. Choose one.
12. **The returning player waits 10-12 s of visible auto-clicks** after the campaign page. A black curtain with a tip
    (as on loads) would hide them and give the tip a place.

## 5. Text check: plain, short words (rewrites as proposals)

| # | Where | Now | Proposal |
|---|---|---|---|
| 1 | skip prompt, pad | `Esc / Start to ski` | `Esc / Start: skip` |
| 2 | briefing hint | `Space: start the mission` (keyboard only) | keyboard `Space: start`; pad `Start: start` |
| 3 | mode page title | `Choose your work` | `Pick a mode` |
| 4 | mode, campaign line | `Next: <tag>. Briefing, shop, go.` | `Next: <mission title>.` (no codes like C1_4) |
| 5 | mode, free play line | `Missions done: <n>. Any of them, your own kit.` | `Replay any mission you have done (<n>).` |
| 6 | mode, one-life name | `ONE TICKET` (mock: `ONE LIFE`) | `ONE LIFE` |
| 7 | mode, one-life line | `One life. Own purse, own guns. From C1_1.` | `From mission 1. One life, your own money and guns.` |
| 8 | mode, one-life run | `Run on: next <tag>, purse <12.000>.` | `Next: <mission title>. Money: $12.000.` |
| 9 | confirm restart | `From C1_1. Records, papers and free play stay.` | `Back to mission 1. You keep records, papers and free play.` |
| 10 | campaign footer | `Enter/A: go  N: new  R/Y: rename  Del/X: delete  Esc/B: back` | the keys of the last device only, e.g. `A: go  X: delete  Y: rename  B: back` |
| 11 | campaign form hint | `A ready name: Left/Right for another.` | `Left/Right: another name.` |
| 12 | campaign delete | `Kept: records, trophies, Free Play (the profile's).` | `You keep: records, trophies, Free Play.` |
| 13 | new game, Easy | `Guards notice you slowly (x0.6)` | `Guards are slow to see you` |
| 14 | new game, Pro | `Guards notice you fast (x1.4)` | `Guards are quick to see you` |
| 15 | new game, respawns | `Respawns: 5 per mission (soon)` | hide until built, then `Respawns: 5 per mission` |
| 16 | new game, foot | `Can be changed mid-campaign;` / `trophies follow the lowest one` | `You can change it later. Trophies count the easiest one you used.` |
| 17 | new game, permadeath | `(takes effect in a later version)` | hide until built |
| 18 | stats, empty pie | `No campaign mission finished yet: the pie comes with the first one.` | `Finish a mission to see your ratings here.` |
| 19 | panel footer | `Press Enter (or click) to continue` | `Enter: go on` (pad `A: go on`) |
| 20 | panel row | `Badass slips N of 1` | `Badass: N of 1 slip used` |
| 21 | panel row | `Non-head kills` | `Body-shot kills` |
| 22 | panel line | `SA every mission for an exclusive weapon: n/12` | `Silent Assassin on all 12 wins a special gun: n/12` |
| 23 | pay page, done | `Arranged` | `Done` |
| 24 | pay page | `The right people have forgotten your face.` | `People have forgotten your face.` |
| 25 | shop line | `Better goods from X, the best from Y Mercers` | `More guns at X Mercers, the best at Y.` |
| 26 | challenges foot | `C1_1: N of 13` | `Kowloon: N of 13 done` (mission name, not code) |
| 27 | respawn offer | `Enter = respawn at the latest save\|Backspace = give up` | `Enter: try again from your last save\|Backspace: give up` |
| 28 | tip LaptopKeys | `On the laptop, Backspace goes back and Esc is power.` (wrong with LaptopSpace) | `On the laptop, Backspace goes back and Space starts.` |
| 29 | tip Alert | `Bodies and shots put guards on edge, quiet minutes calm it.` | `Bodies and shots make guards alert. Quiet time calms them.` |
| 30 | hideout (planned) | `Laptop: on to <mission title>` | `Laptop: start <mission title>` |

**30 rewrites.** Most texts are already plain. The paper's texts and the other tips read well and are left as they are.

## 6. Proven / not proven
- **Proven (by reading):**
  - the screen order in both routes;
  - the keys and the timing constants cited above (700 ms paper grace, 4000 ms skip prompt, 1500 ms failed-page buttons,
    card sharpen 0.6 + 1.2 s);
  - the paper / laptop clash (fact 4);
  - the hideout is not built;
  - the skip prompt text cut.
- **Not proven:**
  - every count marked GUESS: the profile list, the new-game screen, power on the debriefing, the C1_2 film;
  - film lengths, apart from HitmanArrive's ~20 s from a note;
  - the stock laptop's opening time;
  - real load times;
  - whether a returning player sees the title after PickAtStart.
  - No game was run, so no screen was seen. The sheets are computed sight: mocks and labelled boxes, not screenshots.
