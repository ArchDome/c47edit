# Voiced conversations no script plays: status 2026-12-19

Source: FIXES.md "Voiced conversations no script plays" (stale), tasks/notes/re-cutcontent.md (P5 table), line text from
Setup/locale.zip. Effort = re-cutcontent.md's rating.

| Set | Status | Where / test | Line text (locale.zip) | Effort (re-cutcontent) |
|---|---|---|---|---|
| C4_1 Guard/1-4 (GA/GB chats) | RESTORED | rr_guard_chat.py (`guard_chat`), tests/test_guard_chat.py | two-guard chats | medium |
| C4_1 Guard/5 (Spanish curses) | RESTORED | rr_guard_curses.py (`guard_curses`) | 1G-12G | low |
| C4_1 Guard/6-7 | SKIPPED on purpose | tasks/notes/c4_1-guard-banter.md (idol lines, needs idol logic) | "found the idol, back to the bridge" | high / low value |
| C5_2 Clone/4-7 | RESTORED | rr_clone_orders.py (`clone_orders`), tests/test_dialog_variants.py | "Come, my son - make me proud." / "I will not let you down." ... | low |
| C5_2 Clone/1-3 | NOT RESTORED (mostly deprecated text) | - | 1H "You might be ready, willing and able - I'm telling you it's not enough."; rest "RESOURCE DEPRECATED!" except 3/2C-3H | low value |
| C5_2 Professor/5,6,8 | RESTORED (1P only; 2H deprecated) | rr_dialog_variants.py (`dialog_variants`) | - | trivial |
| C5_1 SwatOfficer Walkie 1-3 | RESTORED now | rr_cut_chats.py (`cut_chats`), tests/test_cut_chats.py | "Suspect is a bald male Caucasian, 5 foot 10', late twenties, dressed in a black suit." / "Tango 6 - 3 Delta - 1 Yankee. ..." / "Secure a perimeter - take out target on sight..." | medium |
| C5_1 SwatOfficer ShowID 1-4, Yell 1-3 | NOT RESTORED | needs per-officer challenge / kill-confirm logic in SwatMember.sdl | "Freeze - let me see some ID!..." / "Take him down!", "Threat neutralized.", "GIVE YOURSELF UP..." | medium |
| C5_1 Doctor/1-2 | NOT RESTORED (first two lines deprecated) | - | alternate takes of Doctor/3 | low value |
| C5_1 CIAAgent/GiveDoteCut | RESTORED | rr_small_lines.py (`small_lines`) | - | - |
| C3_1 Dentist/2,3 | RESTORED | rr_dialog_variants.py | sauna chats | trivial |
| C3_1 Dentist/6 | NOT RESTORED (3D deprecated, casino alt of /5) | - | "They should open the tables..." | low |
| C3_1 Dentist/4, /8 | NOT RESTORED (fully / mostly deprecated) | - | - | low |
| C3_1 TerroristGuard/4 | RESTORED | rr_small_lines.py | "And stay out!" | - |
| C3_1 Bartender/1 | RESTORED now | rr_cut_chats.py | 1B "Hello there. What's your poison?" 2H "Arsenic, but Scotch will do." | not rated |
| C3_1 BellboyReceptionist/1 | NOT RESTORED | needs a two-NPC scene (bellboy asks the receptionist for the master key) | "But I need the master key to get into the rooms." / "It is lying next to the vacuum cleaner - now go to work." | not rated |
| C2_1 Ivan/2-5 | RESTORED | rr_ivan.py (`ivan_lines`), tests/test_ivan.py | - | low |
| C4_2 Jaguar/1 | NOT RESTORED (all 4 lines deprecated text) | - | "RESOURCE DEPRECATED!" | low |
| C1_4 Waiter/WaiterWaiter | RESTORED | rr_waiter_chat.py, tests/test_waiter_chat.py | - | low |
| C1_4 Lei/KilledMadame | NOT RESTORED (all 3 deprecated) | - | - | low |
| C1_4 Bartender/Brothel1 | NOT RESTORED (voice only, no text; likely an early take of Brothel3/4) | - | - | low |
| C1_4 Hitman/1 | RESTORED | rr_small_lines.py | "This soup needs something and it ain't salt." | - |
| C1_4 Hitman/2 | NOT RESTORED (no known trigger) | - | "Sshh!" | - |
| AllLevels Hitman/IntroSpeak/1 | NOT RESTORED (owner decision on where it plays: tasks/notes/cutcontent-owner-checklist.md) | - | "I'm a killer, and I always have been..." (29.5 s) | - |
| AllLevels Flashbacks/C1_4 | NOT RESTORED | no trigger identified | - | - |

## Restored in this pass (switch `cut_chats`, tools/rr_cut_chats.py, hooked in build_mod.py before dog_lines)
- C3_1 Bartender.sdl: between two idle animations the casino barman says 1B in-world when 47 is within 3.5 m and nobody
  else is speaking; 47 answers 2H (Dialog.OneLiner). Once per mission.
- C5_1 SwatActivate.sdl: after the SWAT cut sequence ends and both go codes are sent, Walkie 1S-3S play one after the
  other via Dialog.OneLiner (6.5 / 7.0 / 6.5 s guessed gaps).

## Tests
tools/tests/test_cut_chats.py: static (lines present, no PSCR entry) + live boot of C3_1 and C5_1 headless sound=False,
no script errors: PASS 2 of 2 (C47_LOW_PRIO=1). The build's script recompile also accepted both scripts.
LIMIT: in a plain headless boot neither host script runs (Bartender is in the area-gated 2nd-floor casino, SwatActivator
is not instantiated in 60 s of game time), so no RRSAY was observed. Requests are checked only with env CUT_EXPECT=1
once 47 is teleported near the bar / SWAT area (coordinates not found: world_positions gives 0 for these objects).

## Listen for (sound check pending)
Playtest: walk up to the casino bar on the 2nd floor in C3_1 (within ~3.5 m): barman greets, 47 answers; check the
2H line is not cut off. C5_1: when the SWAT teams are sent in, three radio lines in a row: check the gaps (guessed) fit
the audio. Both are subtitled. Command for a sound run: `C47_LOW_PRIO=1 python tools/tests/test_cut_chats.py` with
sound=True in headless.Game (not run; the owner is playing).

## Live-proof attempt (coordinator's follow-up, 2026-12-19) - NOT achieved
- C3_1: at level start the barman ("SleazyBartender", found by name via g.characters()) sits at (8,-80,0) and his script
  constructor has not run (SetAbsoluteLocation("dummy","2ndFloor\Casino\BehindBar") not applied) - his area is not
  live yet. A running script (DentistReceptionist test copy) resolving that ref location also gets (0,0,0). 47 starts at
  (-2820,-66,-984). The casino's world coordinates are in the 2nd-floor area zips (C3_1_2ndFloor_West.zip), not
  recoverable from the level's own object tree (all positions read 0), so I could not teleport 47 next to the bar.
- C5_1: 47 is in an intro cut sequence for ~25 s (hero reads 0,0,0), then at (-6,-142,-6395). SwatActivator is the script
  of the ZGEOM_CheckInside object Mission/Triggers/Floor2/TriggerSwat (SwatActivate.sdl, PSCR + object data confirm):
  stock play starts the SWAT raid when 47 enters that trigger box (CheckInsideEnter) or when ProfAssistant dies
  (OnDead sends ActivateSwats). So the Walkie lines CAN play in a normal mission, but I found neither the box's
  coordinates nor a headless way to kill the assistant; a 400 cm grid of teleports (x -1600..3400, z -800..4000, y 520)
  produced no activation. Note: ctor/first-state prints happen before capture_log, so "no print" proves nothing.
- Test-copy gotcha: a scratch copy must drop the PSCR entry of every script it edits (testcopy.make drop=...), else the
  precompiled stock script runs.
