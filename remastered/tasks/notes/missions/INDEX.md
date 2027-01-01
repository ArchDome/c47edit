# Mission ways: index (one line per mission, in play order)

Written 2027-01-01 on base a2-b11-join12 (1e9a35071). Paper only: no game was run for these notes.
One file per mission in this folder: targets, the ways to win with steps and clues, played or read only per way, and the
switches that touch the level (values as mod/features.ini ships them in this base).

How a way is counted:
- played = a game test has walked it with real keys and a note records the run. "in part" = only some steps, or with
  shortcuts the test takes (47 put somewhere).
- read only = from the guides, the 12 walkthrough notes and the level scripts. A test may be written for it but no game
  result was found in the notes.

| Mission | Ways (S = suit only, D = disguise, L = loud, B = buy nothing, O = other) | Played |
|---|---|---|
| C1_1 Kowloon Triads | S roof rifle + fire escape; S/L pistol from the south road; D (no gain); L park fight; B world Beretta (switch off) | 1 of 5, in part (roof: test_fire_escape.py, 3 of 3) |
| C1_2 Wang Fou | D driver's suit + car bomb; S bomb (fails in stock); L street fight; B knife + R93 | 0 of 4 |
| C1_3 Cheung Chau | D Red Dragon suit + toilet gun; S window way; L; B kitchen knife + toilet Beretta | 0 of 4 |
| C1_4 Lee Hong | D poison soup; S gate / basement coin / house rounds / rocks; L; B people give code, jade, poison; O skip poison, wait in his room | 2 of 6, in part (poison: test_saves_walkthrough_c1_4.py to the Madame; suit: test_lei_gate.py 15 of 15, test_garden_sneak.py) |
| C4_1 U'wa Tribe | D officer suit + snipe the bridge; S (needs a change); L; B crate guns + tower R93 | 0 of 4 |
| C4_2 Jungle God | S pig for the god; D/quiet body for the god; S straight round; L kill the jaguar; B M16 + knife | 0 of 5 |
| C4_3 Little Friend | quiet rifle from the north; D soldier / officer suit; S (needs changes); L storm / minigun; B camp guns | 0 of 5 |
| C3_1 Traditions | S balcony 201 to 202 (may fail: room box); D bellboy / police; L casino / roses shotgun; B sauna + knives | 0 of 4 |
| C2_1 Gunrunner | D gang suit + dancer + warehouse; S (not possible yet); L crane snipe; B knife + back-room Beretta | 0 of 4 |
| C2_2 Plutonium | D merc + sailor suits; S mod's quiet way (switches off, tried 12-27, red); L car bomb; B pier knife + truck guns | 0 of 4 |
| C5_1 The Setup | D syringe + Kovacs's suit + antidote; S agent first; L fight the SWAT; B (starts with nothing anyway) | 0 of 4 |
| C5_2 Meet Your Brother | minigun + clone in the scanner; quiet / suit (planned); L shotgun / minigun; B guns on the way | 0 of 4 |

Training (C0_1) has no ways to win: it is one course of lessons. No file for it.

## In short
- Played: 3 ways in 2 missions, all only in part. No mission has been won end to end by a test on a way a player would take.
- Every mission has a cheat-free walk written (tools/re/walk_<level>.py and
  tools/tests/walkthrough/test_saves_walkthrough_<level>.py). Only C1_4's has run, and only to the Madame.
- Buy nothing: no mission has been won with nothing bought. C1_1 and C2_1 cannot be won with nothing bought while
  world_weapons is off (it ships off in this base).

## Sources
tasks/notes/walkthroughs.md, tasks/notes/walkthrough-c1_1.md .. walkthrough-c5_2.md (the 12 path notes),
tasks/notes/fire-escape.md, tasks/notes/garden-route.md, tasks/notes/pt-1226.md, tasks/notes/c2-2-suit/STATE.md,
tasks/notes/osp-11h/NOTE.md, tasks/notes/syringe-shop.md, the job 191 mission pages (commit acdeae9d5 on branch
a2-mission-pages, not in this base), mod/features.ini, and the game tests in tools/tests.
The level scripts were not re-read for this job: their facts come from the walkthrough notes, which read them.
