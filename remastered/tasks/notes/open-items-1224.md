# What is still open in FIXES.md (2026-12-24, branch open-items-1224)

Every open, partly done and waiting item was read against the code, tests, git log and the test history.
Line numbers are FIXES.md's on this branch. No game was started for this.

| Mark | before | after |
|---|---|---|
| open `[ ]` | 135 | 105 |
| done or partly done, waiting for a look or an answer `[~]` | 95 | 113 |
| question `[?]` | 10 | 5 |
| closed `[x]` | 305 | 322 |

Of the 105 open lines, 34 are the owner question list at the end of FIXES.md, which repeats earlier items.
A closed or changed line starts with "(12-24: ...)", which names the commit and test where there is one.

## Still open, most noticeable first

Size: S = under half a day, M = a day, L = several days. "Cause" is a lead, not proven, unless it says so.

| # | Line | What the player sees | Likely cause, where | Size | Game? |
|---|---|---|---|---|---|
| 1 | 60 | C1_4 can crash after the laptop (also seen as the Jade Figurine crash in 042) | Something overwrites the engine's item type table; crash at HitmanDlc +0x1c1238. Writer unknown. plugins/c47menu/src/data_trap.rs logs it in playtests | S to read the log, then unknown | Yes, the next playtest's log |
| 2 | 126, 3107, 153, 50 | 47's walk looks janky: strafing right pops, feet too close together | Slot timing after the mirror swap, plugins/c47turn/src/lib.rs (strafe_mir); numbers in notes/walk-compare.md. test_walk_feet fails on strafe right | L | Yes (walk helper is on it) |
| 3 | 3186 | Hunting guards run, stop, run | 1.2-1.7 s wait for the path answer before each move; tools/rr_hunt_ai.py RRHuntGo. Two fixes already failed, see ready-jobs-1224 job 7 | M-L | Yes (hunt helper) |
| 4 | 344 | People change shape at about 20 m, scenery pops in | Measured only, nothing built: notes/q33-lod-fade.md. Start with tools/scratch/probe_visrange_census.py | S to measure, M to fix | Yes |
| 5 | 156, 123 | Crouch-walk: one foot points down; the head turns oddly after the first body turn | plugins/c47turn/src/crouch_legs.rs phase; the Contracts clip itself half-kneels | M | Yes |
| 6 | 204 | First person: drawing a gun is instant | plugins/c47menu/src/first_person.rs | M | Yes (helper on it) |
| 7 | 1601 | Laptop and briefing text is soft at 1080p and up | Known: letters are drawn at 640x480 size and enlarged; the font loader at 0xfd4cd90 passes 72 dpi. Plan in FIXES | L | Yes |
| 8 | 3204, 386 | Blood on the bandana; a wound that looks like a hole in wood | The engine's decals; bullet holes come from 0x0fdd76d0 (notes/re-bloodmoney-blood.md). No code yet | M | Yes; 3204 needs an answer |
| 9 | 3184 | A guard close to a pillar can shoot through it | The gun's muzzle is inside the pillar; idea: chest-to-muzzle ray at fire time, notes/npc-collision.md | M | Yes |
| 10 | 3187 | Guards sometimes run backwards | Not reproduced. Suspect: AttackTarget keeps them facing 47 while the path goes sideways | ? | Needs an F12 snapshot |
| 11 | 187 | The context menu box is big and needs aiming | Design work, plugins/c47menu/src/hints.rs and the engine's menu | L | Yes, and a talk first |
| 12 | 452 | C0_1: no checkpoint after the guard knocks 47 out | Not built; saves.rs loads C0_1 softly since 3f98370 | M | Yes |
| 13 | 2417 | A shot tower guard in C1_4 doesn't fall off | The tower's own 1 m parapet stops him, not an invisible wall (camera-1224.md). Lower it or leave it | M | Yes |
| 14 | 322 | Wire a guard, press E: his gun jumps into 47's hand too early | The pick-up does not wait for the takedown to end | S-M | Yes |
| 15 | 2439 | C4_1 chief: one-sided crown, square earrings | Faces of his one mesh and texture 13; needs model work | M | Yes, to look |
| 16 | 2436 | C1_1 rooftop railings block sniping | Railing meshes Build01_Top* can be scaled | S | Yes; needs the rooftop |
| 17 | 184, 216 | No throw-arc preview, no master switch for the assist aids, no assisted mode | Not built | M-L | Yes |
| 18 | 330, 370 | Some mod menus are not native game objects | Page by page; notes on ui-native | L | Yes |
| 19 | 176, 178 | Rating screen has no special font | The font is not in the repo yet | S | Yes; needs the pick |
| 20 | 464 | C1_4 basement password scene is voiced but never plays | No script calls it; notes/re-cutcontent.md | M | Yes |
| 21 | 468 | The main menu never plays a demo | Player side works (tools/rr_demos.py); no recordings in mod/assets/demos | S-M | Yes, to record |
| 22 | 2925 | With vsync forced off the fps has no limit; ragdolls differ at 300 fps | No frame cap in c47gfx | S-M | Yes |
| 23 | 471, 473, 489 | Unused flashback voices and leftover cutscenes | Research only | M | Partly |
| 24 | 2448 | Older wishes: Diana's rules, C1_2 crane sniping, C1_3 vanishing knife, C4_2 jaguar and more | This line is the only place they stand | - | - |

New features not started: 223 aim down sights, 1598 zoom in the shop preview, 2707 economy, 2720 C2_2 gate hint,
3079 foggy bonus mission, 3080 wall health cabinets, 3119 rounder character models, 3120 hiding in shadows,
3134 blood on walls, 488 co-op. Parked with gun storage: 412, 2701. Standing chores: 244, 491, 493.
Not reproduced, waiting for the owner: 93, 159, 2679, 3042, 3099.

Test debt:
- test_menu_overlap: failed three times on 12-23, then passed, FLAKY on 12-24 (notes/menu-overlap-keysflake.md).
- test_foot_stance is in quarantine (question 19 in owner-decisions-1224.md).

## Done here

- Installer window: every setting has a plain name, one line of help and a group a player understands
  (tools/installer/c47rr_labels.py). The key in features.ini is unchanged, and the long notes stay there for developers.
  squid_head still works from features.ini but is not in the window, and package_nexus.py leaves it out of the players' file.
- tools/tests/test_installer_window.py (new, no game): draws the window on the hidden desktop, pictures in
  tools/test-results/installer_window. PASS, --stock FAILs.
- jungle_radio_range did nothing: build_mod.load_features read its number as "off", so it was always 500 m. Fixed.
- Help comments in features.ini that were out of date: eight corrected, the camera and number keys among them.
- tools/tests/test_features_help.py (new, no game): PASS, and --stock FAILs as it should.
- tools/detection_rig.py turned 47 upside down whenever a test gave him a facing. Fixed; the matrix is checked by the new test.
  Results in the game: see "Rig tests" below.
- tools/tests/test_playtest_level_label.py took the snapshot's save copy for the snapshot. Fixed, PASS on 12-24.
- tasks/NEXUS PAGE DRAFT.txt: the key list was from November; now it has today's keys.
- **Not checked:** the packaged installer .exe was not built with the new names file.

## Rig tests after the upright-47 fix (12-24)

No fault in the game was found. On the build with swarm-next 8382d0f9 (C47_ALONE=0) detection_arrows, foliage_camo,
jungle_root_guard, pair_death, jungle_spot_range, detection_tuning, jungle_suit_range, squid_head and dodge_cooldown PASS.

- test_detection_arrows, "A's meter filled": with the old matrix it passed, because another soldier was picked. With 47
  upright it was ColumbianSoldier_02, who turns to his partner for a chat (47 then 67 deg off his view), so his meter ran
  down. The next soldier now takes his place.
- test_jungle_spot_range: at 19 m the soldier walked off (28 m) and the only records came from past 20 m; at 25 m a patrol
  walked up to 17 m and saw him, rightly. Standing soldiers go first; the 25 m case counts only while no soldier is
  nearer than 20 m. `d2500 --stock` is red.
- test_jungle_root_guard: at the first spot the engine sends no record at all (47 6 m ahead, 0 deg off his view: something
  hides him). Up to 6 starts now. `--stock` is red.
- test_dodge_cooldown: the camera is 165 cm up and looked 10 deg over the guard's head, so the pointer was never on him
  (the upside-down 47 had it at 107 cm). The mouse now keeps it on his chest, and a new check counts the looks at him.
  With the pointer on him case 1 passes (39 looks, 28 shots, no dodge). In case 2 the same guard was killed after 9.5 s,
  with his damage factors at 0 and at 0.01; by whom is not known. Each case now has a guard of its own, as `--gog` does.
  PASS that way (12-24 23:19); `--stock` is red.
- test_detection_tuning, test_jungle_suit_range, test_squid_head: first runs in the game, PASS. Their `--stock` has only
  been tried without the game.

## Questions only the owner can answer

The full list with sources is owner-decisions-1224.md (Q numbers below). First the ones that hold up the most work.

1. May the finished extras that are off be switched on for everyone: new Silverballers, two pistols, armory, recoil,
   knives, throwing, elevator bodies, suspicion? (Q1) Recommendation: yes, after one playtest with all of them on.
2. The stun gun works, but you can only get one with the armory on: is that fine? Recommendation: yes, and switch the
   armory on with question 1.
3. Is Windows Defender told to leave the mod folders alone, and may we report the false alarm to Microsoft? (Q37)
   Recommendation: do both, because players can hit it too.
4. May a helper now fix things popping in at a distance? Recommendation: yes, measure first.
5. Blood on the bandana: none on the bandana only, or less on 47 overall? (Q24) Recommendation: the bandana only.
6. Do you want the sharper dirt, signs and C5_1 theatre walls? (Q25; pictures in tools/test-results/owner-1224)
   Recommendation: yes to the theatre walls; the other two after you have seen the pictures.
7. Switch on the four pedestrians in C1_4? (Q8) Recommendation: yes, they no longer jump.
8. How dark should the silenced Silverballer be in the shop, 70 % or 50 %? Recommendation: 70 %.
9. Which C1_1 rooftop do you snipe from? Recommendation: send one F12 snapshot from there.
10. Should a bomb in 47's hand alarm guards like a gun, and which C4_1 suit should be illegal? (Q14) Recommendation:
    yes for the bomb; name the suit.
11. Should a shot guard fall off the C1_4 garden tower? Recommendation: leave it, the parapet is real.
12. Which of the three rating-screen fonts? (Q28) Recommendation: New Rocker, your first pick.
13. Car bomb in C1_2 and Q: does it still happen, with pad or keyboard? (Q41) Recommendation: close it if not seen again.
14. Will you listen once to the low-health music and the reverb change? (Q6, Q50) Recommendation: one 15-minute session.
15. May we close the big save item and keep only its two small leftovers? (Q17) Recommendation: yes.

## For 044 (added 12-25, from the last full runs before 043)
- Branch a3-poison (d0374a27, note tasks/notes/a3-poison.md there): Tzun can survive the poison, also in 042, about 1 run in 3.
  Script fix written, not run in game. In-game tests: test_poison_cut, test_saves_poison_dinner x6, re/compile_check.py on C1_4.
- Same note: C1_2 CarArrival shows "Esc to skip" though the sequence must finish; proposal: hide the prompt and make Esc do nothing there.
- Full run 2 on 5c9d97b2 (12-25, 562 of 583). Every failure checked against 042, none is new in the game:
  - test_snapshot_stall: takes the newest *.json, which can be the save's own _save.json. Exclude it.
  - test_fp_move_snap (sneak): taps Space for 5 frames at 165 fps = 30 ms; the engine misses such taps without any plugin too (48 ms and up always register). Hold it 20 frames.
  - test_pain_voice (real fight): ends at 30.0 s, the first hit lands at 30.25 s with the window at 1280x720; at 2560x1440 the posted click turns 47 and he is shot after seconds. Aim it by angle and wait longer.
  - test_dodge_cooldown (1.2 s case), test_head_follow (120 fps), test_game_over_nuke (F5 after a restart makes no save): 042 fails them too (dodge: worse). The first two passed in run 1 with the same files, reason not found.
  - Tests that rewrite the shared scripts/h47.ini can leave 2560x1440 behind (it happened to the 042 comparison copy).
- sound.dll+0x764a crashes when a test runs with sound on (at the start or some seconds in): seen on 042 and on 043.
- Antigravity's reviews G1 / CA (branch antigravity, tasks/notes/ag-*.md): first CA-1 (firemode.rs FM_HERO race, also in 042), the frisk lists (G1-1), then sd_tick reading the shared mission clock on the worker (G1-4, heals itself by reading the code; not measured).
- saves.rs remove_path: ZTrackLinkObj +0x8e2 = id of the path request still being worked out; the answer (0xfdf8950) only counts with that id; RemovePath (0xfdf91b0) does not clear it, so a load must.

## Owner's quick look at 043 (12-25 9:14-9:17; the real playtest is 12-26)
Told to the session "C47 mod development approach", which works on all four (branch off main):
- First person, looking down while turning: better, but past an angle the world still distorts; they want full 360s looking down.
- Keyhole (K): a short flash, then 47 is back where he started. Snapshots 001/002: C1_4, big double door, 47 at
  (-512.7, 114, 921.3) yaw -88.2, game time 130 s, third person ("classic"), health 144, guards alerted.
- Killed with no save in the mission: the death cutscene is skipped very quickly.
- Wants the original game over screen's timing (wait before each line), and MISSION FAILED seen properly before the objectives screen.

Main menu > Load game (branch load-two-profiles, 12-25): two profiles, empty list after a fresh start, C4_1 saves without a mission name.
Fixed there, not merged; needs the owner's yes. The two-profile check is the same line in 042; the other two were not compared with 042.
To do: a test with two profiles in the repo (tools/scratch/two_load.py used the owner's Hitman.sav: do not commit that file).
