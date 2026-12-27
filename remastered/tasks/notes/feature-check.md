# Feature check: every feature the owner asked for (job 160, branch a2-feature-check) - 2026-12-27

Base: a2-join-trial cf9c434e / 6e730eaa (27 branches joined on pc/next-046, see tasks/notes/a2-join-trial/ORDER.md).
Sources: the owner notes in C47-comms (last-job.md with the epilogue, ghost-town.md, challenges.md, newspaper-and-vanish.md,
clean-scene.md, play-statistics.md, hideout-courses.md, hideout-between-missions.md, time-bonus.md, plus helicopter-hunt,
jungle-war, dying-sound, controller-casual, instinct, sound-mix, live-map, blood-and-first-shot) and tasks/notes.
There is no epilogue.md in C47-comms. The epilogue is the "THE EPILOGUE" part of last-job.md.
How it was checked: `git branch -a`, `git log`, `git merge-base`, file lists per branch, each branch's own note
("proven / not proven"), and lib.rs (is the module in the plugin, or only rules on their own). No game was run. Nothing was compiled.

## Four facts first
1. **Nothing A2 built has run in a game.** Every A2 note says "not played". The only game runs found are the PC's:
   the fire escape (headless, 12-25), the aim camera (aim-lock-2), the first shot measure (first-shot), the C2_1 deal load.
   The owner has played second wind in its old form (playtest 045).
2. **The join as a whole has never been compiled.** A3 compiled the single branches only, named in the "compiled" column.
   Commits added after those A3 refs are not compiled.
3. **Almost every new feature is switched off by default** (newspaper, economy, profiles, hideout_hub, second_wind_beat,
   clean_music, the three pad switches, helicopter_hunt, and so on). With today's defaults the owner would see none of them.
4. Many features are **rules only**: a `*_pure.rs` file with unit tests, NOT in lib.rs, so nothing in the game calls it
   (ghost_pure, epilogue_pure, raid_pure, money_wind_pure, hideout_flow_pure, war_pure, page_store_pure, vanish_pure, shred_pure).

"Compiled": yes = an A3 -a3 ref or a pc/* ref that holds this code; partly = an older part is compiled, the newer part is not;
no = never compiled; tool = Python only, no plugin code.

## The table (sorted by what the owner would notice first when playing)

| # | Feature (owner's ask) | Built where (branch: files) | Compiled | Tested in game | Still missing |
|---|---|---|---|---|---|
| 1 | Mode screen on the title: CAMPAIGN / FREE PLAY / one-life ("ONE TICKET"); Quit to menu in a mission goes to it | joined: a2-mode-page, a2-quit-to-modes, a2-mode-glue: mode_page.rs, mode_pure.rs, quit_pure.rs, pause_diff.rs | yes (a3/stats-page-a3, a3/pie-short-a3) | no | Needs profiles on (off). A one-life run does not carry guns yet and has no refusal text of its own. Not known if the page shows after the profile pick at start. |
| 2 | Campaign page: name, difficulty, progress, last save; new / rename / delete; at most 6; old saves become "First campaign" | joined: a2-campaign-data, a2-mode-glue: campaign.rs, campaign_pure.rs, campaign_page_pure.rs, sav_record_pure.rs | yes (same A3 refs) | no | Live reload off (CampaignReload). Mission and money refresh only at a swap. The training choice is stored, not used. Never tried on a real profile folder. |
| 3 | Play statistics: pie on the main screen, totals, attempts, hardest mission | joined: a2-play-stats, a2-stats-page, a3/pie-short-a3: stats.rs, stats_pure.rs, stats_page.rs, pie_pure.rs | yes (a3/pie-short-a3) | no | Where the pie sits on screen is a guess. "Detected" counts alarms until the suspicion stages exist. The PC must check the files grow and F9 / a crash never count twice. |
| 4 | Tips while loading (switch to turn off, real keys, pad names) | a2-loading-tips (not joined): loadscreen.rs, rr_loading_tips.py, mod/loading_tips.txt (40 tips) | no | no | Join, compile, look at it on the curtain. Pad names switching with the last device not proven. |
| 5 | Controller for the casual player: camera follows 47's back, aim button, aim help / magnetism on Easy | joined: a2-pad-casual on pc/aim-lock-2: aim_cam.rs, magnet.rs, magnet_pure.rs, pad_game.rs, pad_btns.rs, rmb_aim.rs | partly (pc/aim-lock-2 yes; a2-pad-casual's part D no) | aim camera yes (PC, aim-lock-2); follow cam, aim button, magnet no | Compile, play. Three switches off. Labels: in a2-join-trial-2 fix G, not in a2-join-trial (there: hidden). |
| 6 | Instinct (rename of Focus, auto on Easy, spend to stay unseen), Mom difficulty, pistol whip | a2-fix-instinct: instinct_pure.rs, slowmo.rs, meter.rs; a2-fix-mom: mom.rs, mom_pure.rs; a2-whip-writeup: whip.rs, whip_pure.rs (none joined) | no | no | Join, compile, play. The sly head turn and the whistle: rules only (a2-blend-in bl_pure.rs). |
| 7 | Live map on the laptop, game keeps running, people by role and colour, key | a2-live-map (not joined): live_map.rs, lm_pure.rs, tools/live_map_floors.py | no | no | Nothing is drawn yet. The running-world part is a plan only. |
| 8 | C1_1 helicopter hunt: time to hide, more roof units, search mode | joined: a3/heli-hunt-a3b: tools/rr_heli_hunt.py, roof_cue.rs, c11_heli_cover.py, test_heli_hunt_game.py | yes (a3/heli-hunt-a3b) | no (game test with 8 cases written, not run) | Run test_heli_hunt_game. Roof units placed on paper only. Switch off. |
| 9 | C1_1 fire escape (the challenge "The Long Way Down" needs it) | joined via a3/heli-hunt-a3b: pc/fire-escape-final (rr_fire_escape.py, roof_cue.rs) | yes (pc) | yes, PC headless 12-25: ambush 6/6, whole way 3/3 | The save test never passed. Not in pc/next-046 itself. |
| 10 | Second wind on the beat, own song, song dies down in 15-20 s, music slider works, sound mix | joined: pc/second-wind-cut, a3/music-player-a3, a2-second-wind-beat (in a2-clean-mood): swb_player.rs, sw_beat.rs, second_wind.rs | partly (music-player-a3 and pc yes; a2-second-wind-beat no) | old second wind yes (owner, 045); new song and player no | Game tests of the new song and the player. The loudness list (a2-sound-list) is notes only. |
| 11 | Sound of dying: sounds distort as death comes closer, music stays tough | a3/dying-sound-a3 (NOT joined): dying_pure.rs, swb_player.rs | yes (a3/dying-sound-a3, 39/39 static) | no | Port onto the new track player (big conflict, see ORDER.md "Join later"). BeatDuck 900 vs 0. The game-sound part (steps, voices) is not built. |
| 12 | Bloody footprints, blood trail, wall blood seen from every side, bloody outfit | a2-footprints-wiring on pc/blood-trail: footprints.rs, fp_pure.rs, blood_trail.rs; a2-fix-wall-blood: wall_blood.rs; a2-bloody-outfit: bo_pure.rs (none joined) | pc/blood-trail yes; A2 parts no | no (pc/blood-trail: "not yet seen in the game") | Join, compile, play. Owner question open: does the napkin wipe prints. |
| 13 | Late first shot after a fast turn | pc/first-shot (first_bend.rs, fb_pure.rs); a2-first-shot note | yes (pc) | measured by the PC (first_bend 6-7) | Not joined into a2-join-trial. |
| 14 | Newspaper before the rating: real numbers, headline by worst / best thing, 5 places, ads, sketch by witnesses, local language key | joined: paper line, last a2-paper-record + a2-paper-esc: paper.rs, paper_pure.rs, paper_gdi.rs, paper_layout_pure.rs, paper_fonts_pure.rs, paper_record.rs, mod/paper/*.txt (6 languages), tools/paper_pictures.py | partly (to a3/paper-wire-a3: page + language key; paper-record, paper-esc no) | no | Switch newspaper off. Never seen on screen. Per-place layouts and pictures not seen. A native speaker should read each language. |
| 15 | Who fired: only 47's kills count (feeds paper and rating) | joined: a3/who-fired-a3, a2-who-fired-2, a2-wf-garrote: who_fired.rs, who_fired_pure.rs, tools/rr_who_fired.py | partly (who-fired-a3 yes; the wiring after it no) | no | Compile the wiring. Play a guard shooting a civilian. |
| 16 | Clean scene in the report: casings, blood, damage; piles; pick up; napkin | rules: joined a2-clean-scene-rules (cs_pure.rs), a2-clean-report (clean_report_pure.rs); counters: a2-mess-counters / a2-mess-live (mess.rs, mess_pure.rs); a2-casing-find (tools/re/casing_items.py, not joined) | no | no | The real casing is a 4 s particle (ShellDrop is not used), so casings do not stay. To build: casings that stay, piles, pick up, blood and damage counts, report rows, money. |
| 17 | Time bonus on the pay page | joined: a2-time-bonus: tools/economy_model.py, tools/tests/test_time_bonus.py, tasks/notes/time-bonus.md | tool | no | Model only, no game code. Owner has not confirmed the proposal. Times per mission, the clock rule, the pay page line, best times, new retirement goal: all open. |
| 18 | Challenges: list, earned at a won end, pause page of cards, "New challenges" end page, mission ones | joined: a2-challenges, a3/chal-hooks-a3, a2-chal-rest, a2-chal-street: chal_pure.rs, chal_page.rs, chal_rest.rs, rating_laptop.rs, tools/rr_chal_facts.py | partly (to a3/chal-hooks-a3; chal-rest / chal-street no) | no | 25 hooks Ready, 2 not ready (CHECK.md). No card picture taken (48 listed in tools/challenge_shots.json). Some need parts not joined (sniper swap, garden route, crane, silos). Rewards later. |
| 19 | Old front pages: folder on the main menu | a2-paper-folder (in a2-join-trial-2, not in a2-join-trial): paper.rs, paper_record.rs, saves_menu.rs | no | no | Compile, play. |
| 20 | Hideout between missions: today's paper on the desk, old papers on the wall as items, "Next mission" skips it | paper only: a2-hideout (HIDEOUT.md, racks.tsv), a2-hideout-flow (PLAN.md), a2-paper-object (16 wall places), joined a2-end-flow (hideout_flow_pure.rs) | no | no | The room itself (walls taken out of C0_1), the trip into C0_1 and back, the paper items in C0_1, a "Read" option, saves in the hideout. This is the big unknown. |
| 21 | Hideout as the hub at the start (title, profile, hideout, CONTINUE) | a2-hub-start (not joined): hub.rs, hub_pure.rs, checkpoint.rs, saves_menu.rs | no | no | Needs row 20 first. Switch hideout_hub off. |
| 22 | Hideout shooting courses: slow and fast, every target must be hit, score, high score, dummies that shoot back | plan joined (a2-hideout-courses, tools/re/hideout_courses.py); code not joined: a2-course-targets / a2-courses-wiring (courses.rs, course_pure.rs, rr_courses.py), a2-dummy-shoots (rr_dummy_shoots.py) | no | no | Can a dummy hold and fire a gun: not known. Par times. Opening the locked door. Needs the hideout room. |
| 23 | Vanishing Act rating (nobody ever knew) | a2-vanish-rating (vanish_pure.rs), a2-vanish-places (tools/re/vanish_places.py, 13 levels) (not joined) | no | no | "Gone" places per level in the game, counting bodies in them, wiring, report and paper lines. |
| 24 | Ghost Town: all dead, cleaner van arrives (film + blue text), cleaner crew, mop, shredder, last things on the map, calm music, rating, strange paper | joined: a2-cleaner-person (ghost_pure.rs, cleaner_cast.py, ghost_arrival.py), clean music (a3/clean-music-a3, a2-clean-music-wire: clean_music.rs, clean_music_pure.rs); join-trial-2: a2-van-mesh (van_mesh.py), a2-cleaner-look (cleaner_look.py, cleaner_mop.py, cleaner_props.py), a2-accident-cause; not joined: a2-shredder (shred_pure.rs) | partly (clean_music_pure only) | no | Almost all of it in the game: the all-dead count, the film, the van driving in, the cleaner's work, the mop, "put him in", the map marks, the rating, the paper. The music's +0x5c call must be measured first; clean_music.rs is called by nothing. |
| 25 | Jungle war (bonus mission): soldiers vs natives, ambushes, holding positions | joined: a2-jungle-war2 (war_pure.rs, jungle_war_sim.py, jungle_war_film.py); newer a2-jungle-war3 (+1, not joined); a2-bonus-jungle (paper) | partly (war_pure unit tests by A3, 6/6; not in the plugin) | no | Step 0 proof: does one NPC's bullet hurt another. Nothing is in the game. The bonus mission itself is paper. |
| 26 | Epilogue, the last job: quiet door / raid by heat, police, the money case, Agent 48, one life, fourth and fifth endings, white suit, dead policeman | rules: joined a2-epilogue (epilogue_pure.rs, money_wind_pure.rs, raid_pure.rs), a2-raid, a2-street-b, a2-epilogue-levels (epilogue_cast.py, street_b.py); a2-street-copy (in join-trial-2: builds a test C0_1 with C1_2's street, test-results only); white suit pictures in C47-comms only | no | no | Everything in the game: the street piece, SWAT copied into C0_1, Agent 48, the films, the suit in the game. Needs the hideout (row 20). |
| 27 | Standard ending film: up the stair, floor shutters, into the sun | nothing found (only the word in epilogue_pure.rs) | - | no | Not started. The note says do it first, it needs no Hitman 2. |
| 28 | Secret Italy ending: drawn film without Hitman 2; the real Hitman 2 map; 47 the gardener, Father Vittorio, Mr. X | drawn film: pc/retirement + a2-fix-retirement (retirement.rs, retire_pure.rs, tools/art/retirement_scene.py) | partly (pc/retirement yes; a2-fix-retirement no) | no ("not yet run in the game") | The Hitman 2 map converter: not started (first proof: read the scene offline, one picture). Gardener, priest, Mr. X: not started. |

Smaller, not in the owner notes above: a2-level-pictures (mission picture beside the level list; lpics.rs, not compiled),
a2-pro-names (note only), a2-markers-tooltip (joined, markers.rs, not compiled).

## Next two weeks (proposal)
Week 1 - make what exists real:
1. PC: compile the join (a2-join-trial-2 tip, it has fix F and G) and run test_plugin_units. Fix what breaks.
   This alone covers many files that were never compiled (ghost, epilogue, raid, clean report, mess, chal_rest ...).
2. PC: one playtest build with newspaper, economy, profiles and the rating laptop switched on, and the owner plays two missions:
   mode screen, campaign page, pie, newspaper, pay page, "New challenges". These are rows 1-3, 14, 18: what he sees first.
3. PC game tests that are written and waiting: test_heli_hunt_game (8 cases), second wind / music player set, rating_on_laptop.
4. Join the ready small branches on top: a2-loading-tips, a2-fix-instinct, a2-fix-mom, a2-whip-writeup, a2-paper-folder, pc/first-shot.
   Then compile again.
Week 2 - the hideout, because rows 20-23 and 26-27 all wait on it:
5. The hideout room alone in C0_1 (a2-hideout plan B): does C0_1 load with walls taken out; then the trip in and out (a2-hideout-flow).
6. Clean scene step A-B: casings that stay on the floor (a2-casing-find's answer), so the report, the paper and Vanishing Act have a real count.
7. The standard ending film (row 27): our own film in our own hideout, no Hitman 2 needed.
8. Port the sound of dying onto the track player (row 11).
Left for later on purpose: Ghost Town in the game, Agent 48, the jungle war in the game, the Hitman 2 map.

## Proven / not proven
- Proven (read from git and the notes): which branch holds which file; which branches are in a2-join-trial; which parts are in
  A3's compiled refs (git merge-base --is-ancestor, git cat-file); which modules are in lib.rs; each branch's own proven list.
- Not proven: anything about how a feature behaves. I trusted each branch's note for what it says was proven.
  Branch tips may have moved after this check (a2-jungle-war3 and a2-cleaner-look already moved past ORDER.md).
