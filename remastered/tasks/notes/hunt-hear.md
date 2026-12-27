# hunt-hear: searching guards no longer drop the search for their own side's shots (12-25)

With sound on, test_hunt_ai in C4_1 was red (hear-tests.md, 7599c570). Measured with the real sounds: every sound logged where the
game hands it to a character (HitmanDlc 0xfdfd9f9), every state of every guard, frame by frame.

## Who left the search, on what (before)
| run (--sound) | left HuntTarget on a sound | sound | from |
|---|---|---|---|
| fight (live) | 4 | shot, 20-32 m | their own side (all 4) |
| hearing | 4, in one frame | shot, 3-14 m | their own side (all 4) |
| hearing | 1 | footstep, 7 m | 47, running: he goes after him (stock, right) |

Every shot of their own side told to a searching man took him off (8 of 8). A footstep of their own side never did (12 told). Why: the stock main
handler (Guard.sdl, Msg_Sound, case 1) never asks who fired: HeardCreepySound -> StandDown, the second shot within 8 s ->
ApproachCrimeScene. HuntTarget's own handler only keeps bullet impacts from him.

## The rule (tools/rr_hunt_ai.py own_shots; seven marked lines in Guard.sdl, all 13 levels)
In HuntTarget a shot that is not 47's leaves a word (iRROwnShot); the main handler notes the shot as always and leaves him in his
search. Nothing else changed: 47's shots and steps, cries, a death, a strangling, a radio call, being hit.
The shot must still be noted: a first version kept it from the main handler, and 47's first shot in a fight then made a searcher stand down
instead of going to look (his own side's shots count for the 8 s).
The word lasts for that one shot (review): cleared after the shot case and in StandDown, and his own shot leaves none. Left over it would swallow
a shot he hears later at his post.

## The other side (plugins/c47menu/src/hunt.rs call_again / other_side)
With the rule alone the fight still came from one side (8 degrees apart, deaf 174). Not a searching man's fault: Patrol_03, 42-47 m off, stops at the
fight's first shot. When the hunt call goes out (1.6 s later), all four answer "I don't know 47 yet" (printed by the script in a probe level). The stock
alarm (Ctrl.BroadCastTarget, ZActionArbiter in HitmanDlc 0xfd91620) tells only men close by at once and everybody else some seconds later, and never if the man
who raised it is dead by then: the player's chance to stop an alarm. Deaf, two of Patrol_03 walk on, see 47 themselves and tell their patrol.
Now the caller calls again every 2 s for [Hunt] AgainS (8) s while he is searching himself (dead, fighting, standing down: no more): for free flank
places, and when every searcher is within 60 degrees of his own side of the spot, for the one man farthest round it, over Allies if need be. The alarm
itself is untouched: a man who has not been told still does not come. AgainS=0 = the old single call (not run). No ini line needed (default in the code).
Tried first: only calling again. Not enough when three men of the near patrol have the places already (11 degrees).

## How to see it
- `test_hunt_hear.py`: one searching man, one sound at a time told by the test, no Sound.dll needed. `--unfix` = without the rule: FAIL.
- `test_hunt_ai.py --shot`: the whole fight deaf, only the first shot told: shows the other side in a minute, without sound.
- `test_hunt_ai.py --sound [--noise]`: the real thing.
- hearing.py is hear-tests efe4dc36's. test_hunt_ai.py started from hear-tests 7599c570: on a merge conflict there take this branch's version.
- test_hunt_ai changed: with --sound a searcher who goes after 47's running steps (stock PersueRunningSuspect) counts as drawn (hearing c), and d is not
  judged once they have found him; the direction check is new (below).

The direction check (coordinator, 12-26): two men from sides >= 60 degrees apart, each nearer than 6.5 m and at least 20 s within 10 m of the spot.
`--seed N` starts the fight 1.7 s x N later. Before that it was one distance (4 m, then 6 m), which seed 0 passed by 30 cm.

## After (C4_1, 492db4ec)
"old" = the plugin from before 5ef092d9, both with the script rule. Sound on:
| seed | new plugin | old plugin |
|---|---|---|
| 0 | 177 degrees, PASS | 0 degrees, FAIL (far-side man 7.9 m, 13 s there) |
| 1 | 177 degrees; one other line red (below) | 89 degrees, passes the check; same other line red |
| 2 | 82 degrees, PASS | 82 degrees, PASS (nobody extra came because of the change) |

So the hunt.rs change brings a man round where nobody would come (seed 0), widens seed 1 and does nothing at seed 2. The check tells old from new
only at seed 0: keep that one as the regression run.

| other runs | result |
|---|---|
| test_hunt_hear | PASS; version before the review fix: at his post he misses the next shot; --unfix: 2 checks red |
| test_hunt_ai deaf | PASS, 174 degrees |
| test_hunt_ai --shot | PASS, 175 degrees |
| test_hunt_ai --sound --noise | PASS, 177 degrees (with the 6 m measure, not rerun with the last check) |
| test_jungle_radio, test_hunt_move, test_jungle_chase | PASS |
| test_hunt_walls | FAIL, only the stand rule (1434 ms), the same with the old plugin; in QUARANTINE.txt since 12-24 |

Hearing d was not judged in any run with sound: they had found 47 by then. It is green deaf.
Seed 1's red line, both plugins: "every hunter has given up 40 s after he left" (4 of 6, old 3 of 5). With the new plugin (--verbose): the two men left
joined the second hunt call at 23 s and got to its spot at 58 and 62 s; the others gave up 16-23 s after arriving, the test ends at about 70 s. So most likely the test's
time is too short for a second call. Not checked with a longer one; the check is unchanged.

## Not proven / seen on the way
- Live only in C4_1. The other 12 levels: the script lines go in and come out clean, no more.
- The shipped levels need a build_mod run; here the rule was put into the TEST install's C4_1 by hand.
- "Not 47's" means anybody else: a rival gang's shots do not take a searching man off his search either.
- 47's first shot, unseen, still makes a searcher stand down (HeardCreepySound); the second within 8 s sends him to look. Stock, unchanged.
- In the long fights with sound soldiers shoot each other dead (Patrol_03 mostly). Not touched.
- Save and load during the 8 s of calling again: the plugin forgets the call (clock goes back). Not run.

## For the full build: garden crossing + mansion route + hunt-hear
Not run by me (no build has the three together). From the tools folder of the worktree that made the build (its own plugins and TEST install; do not set
C47_GAME to another one), Git Bash, one after the other:
```
export C47_LOW_PRIO=1 C47_ALONE=0 C47_REMOTE=0 C47_SLOTS=4
python -c "import zipfile,re,sys; sys.path[:0]=['re','.']; import headless, rr_hunt_ai as H; z=zipfile.ZipFile(headless.GAME+'/C1_HongKong/C1_4.zip'); print('own-side lines in C1_4 (7):', [z.read(n).decode('latin-1').count(H.OWN_NOTE) for n in z.namelist() if n.lower().replace(chr(92),'/').split('/')[-1]=='guard.sdl'])"
python tests/test_garden_sneak.py round drain right caught --sound
python tests/test_garden_route.py drain right
python tests/test_mansion_patrols.py
python tests/test_mansion_patrols_saves.py
```
Expected: 7, then PASS four times. Only `caught` makes the guards fight; the others show that nothing changed for an unseen 47. What none of them
looks at: a hunt under the mansion after 47 got away (does the man called from the other side leave the dock, and does he find back to his round).
