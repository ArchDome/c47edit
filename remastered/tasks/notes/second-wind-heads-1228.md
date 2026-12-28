# Second wind: 2 heads in 80 shots (2026-12-28). Test or mod?

Read only: logs, saved pictures, code, decompile by address, bone names in the clean levels. No game was run.
Paths are relative to `C47-wt/join-11e`. Log = `C47-wt/join-9e1-a3/tools/test-results/g11e3/x1_second_wind_real.log`,
pictures `second_wind_shotNN.png` one folder up.

**Short:** the red run is mostly the test: it does not aim at the head, and a third of its presses had an empty gun. No row
shows a headshot of 47's being dropped. Shot 20 is a real mod fault the other way: a man most likely killed by a guard's
bullet was counted for 47. Reading the code for this found **three ways a player's clean headshot can fail to count**. The
test is blind to the first two and never stages the third.

## What the numbers measure
- "head results" = how often the hooked function 0x57c returned 6 (second_wind.rs:218-219, export 16). It counts everybody's
  bullets into everybody, 47 and bodies included. It is calls, not hits:
  - 47's bullet into a living man's head = 3 (blood, badass.rs:100-102 which only asks for 47's bullets, damage)
  - a guard's bullet into a living man's head = 2; into 47's own head = 1; into a body's head = 1 (blood only)
- "counted" = SW_HEADS: the man's last hit was bone 6, and his dead flag (+0x76e) came within 1.5 s of game time (sw_pure.rs).
  **Who fired is never asked** (second_wind.rs:221-227).
- "men who fell" = dead flags new since just before the press, among the 6 nearest men (test :106, :108).

## 1. The 80 shots
| Kind | Shots | How sure |
|---|---|---|
| No bullet: empty gun / reload in slow motion | 27: 12-20, 36-44, 60-68 | 90 % (exact edges inferred) |
| 47's deadly head hit, counted | 1: shot 57 (3 results) | 97 % |
| Fired, no head result: a miss or another body part | 52 | 95 % |
| Head hit that did not kill | 0 seen | 90 % |
| Deadly head hit the counter dropped | 0 seen, but see "blind" below | 85 % |

- Clip and total in the pictures: shot 1 10/1009, 7 4/1003, 13 and 19 0/999, 25 10/994, 31 4/988, 37 and 43 0/984, 49 10/979,
  55 4/973, 61 and 67 0/969, 73 10/964, 79 4/958. That is 15 bullets, then about 9 dead presses, again and again: about 53 bullets.
- The night run's pictures show the same clip numbers, so this is the test's rhythm, not this build.
- In all 8 pictures of shots that fired (1, 7, 25, 31, 49, 55, 73, 79) the crosshair is on a wall or the street beside or above
  the man. The picture is taken 0.6 s of frames after the press, so it is strong but not exact proof.
- Why: the test (:103-104) puts 47 1.4 m from where the man was, waits, then sweeps the view with a sine. It never looks up
  where the head is and never checks the gun is loaded.
- Miss or body cannot be told apart: the test prints nothing but the head (exports 10-17 are bones 0-7, not zones). Two chest hits
  (3 x 4 = 12 each, 20 health) should kill, and nobody fell that way, so body hits were few (inference).

## 2. The odd rows
**Rows with head results 1, counted 0 (shots 6, 33, 72): 47 himself was hit in the head.** One call is what 47's own handler makes;
a living man gives 2 or 3. All three rows also say "a bullet hit 47". Nothing was dropped. 95 %. (The 12-27 run on join-1227 has
such rows on dry presses too, shots 19-21.) The pairing the owner should fear, 2 or 3 results with a man fallen and counted 0,
is in none of the logs found.

**Shot 20 (results 0, counted 1, fell 1):**
1. 47's gun is empty from shot 12 on (picture 19: clip 0).
2. While the test places 47 for shot 20, RedDragonMember#door0 is hit in the head. The hit is before the counters are read,
   so shot 20 shows 0 results; it is after shot 19's reading, which was 0 too.
3. The dead flag is not up yet when the test reads it (:106). The game stands still between that reading and the press.
4. He dies in the frames after it, and the counter gives 47 the head.
- Fact: hit and dead flag came in **different frames**. Fact: the counter does not ask who fired.
- Inference (about 90 %): a guard fired it, at 47 standing 1.4 m from the man. The one doubt: a press kept through the reload.
- So "wrong [(20, 0, 1)]" is half right: the test's reading was too late for the hit, and the credit itself was wrong.

## 3. Would a player meet a headshot that does not count?
Not proven in a game; all from code.

**A. Hits in the neck (most likely one).** 85 % that the fault is real.
- 0x57c returns the nearest **bone number**, not a zone. The game turns it into a zone with 0x69c(1 << bone), inside 0x6c0
  (0x0fd9c130). Its head zone is two bones, **Neck and Head** (masks built near 0x0fda82a0's data, names read from the DLC).
- The usual skeleton has Neck = 5, Head = 6. second_wind.rs:25 compares the bone number with 6, which is right for Head by luck.
- A neck hit does head damage (3 x 10 = 30 against 20 health), kills, and the rating counts a headshot kill
  (badass.rs uses 0x6c0). Second wind sees "another place", does not count it, and also forgets an earlier head hit.
- When: any gun, a shot at the throat, nape or under the chin. How often: unknown. The neck box is roughly half the head box's
  height or less and the head wins where they overlap, so a minority of headshots (guess: 1 in 20 to 1 in 5).

**B. The cook (AsianChef, C1_3 and C1_4).** 85 %. His skeleton lists Head as bone 16; bone 6 is his left collarbone. A shot in his
head never counts; a deadly one in the left collarbone does. Found by reading the bone names of the clean levels' skins. 140 skins
(the far / nude versions) carry no names, so there may be others.

**C. A second hit elsewhere before he is down.** 75 % for shotguns, 60 % for automatic fire.
- The dead flag comes at least a frame after the hit (shot 20). Any hit on another bone in that gap wipes the head hit
  (sw_pure.rs hit_at): another pellet of the same blast, the next bullet of a burst, or a guard's bullet in the back.
- The rating keeps a head among one shot's pellets (badass.rs `dup_head`); second wind does not.
- Shotgun at close range: likely whenever some pellets hit the neck or chest after the head. Pistol: rare.

**By design, not a fault:** a man who survives the hit. Zun's head factor is 0.15, so about 4 of 20 health per pistol hit.
**Not a cause:** dispersion, first shot, crouch or armour change where or how hard a bullet hits, not whether a kill counts.

A single pistol shot in the face of an ordinary guard counts: every such kill in the logs found did.

## 4. What changed since the runs that worked
- Not the counting: sw_pure.rs is identical in `next` and join-11e, and so is test_lure.py's aim.
- Who stands nearest at the start. The Linux, laptop and death-045 runs start on RegularAsianMale_1 and got 2 heads by shot 6.
  Runs starting on RedDragonMember#door0: 3 in 34 (all-on), 0 in 45 (join-1227, window ran out), 2 in 80 (today).
- Today's shots 1-15 are line for line those of the join-1227 run of 12-27, which was red too. So the scene repeats, and this
  staging was already bad then. What picks the start scene is not known.
- The test's change of today (3a190e649) steps frame by frame and only changes reading. It makes the window's wall clock run
  faster against the game (43 shots took about 5 s in the night run, about 23 s now), not the aim.
- The green runs were lucky, not proof of aim: 3 heads in 21 to 48 presses.

## 5. Smallest cures
**Mod (one change cures A, B, C and shot 20):** let badass.rs `ba_hit` tell second wind about the hit, instead of the 0x57c hook. It
already knows that 47 fired, uses the game's own zone (0x6c0) and keeps a head among one shot's pellets.
- Install that hit hook when second wind is on, also with the rating off (lib.rs:924).
- For bursts: a head hit that was deadly should not be wiped by a later bullet while he is still falling. Judge "deadly" by
  the first hit after which he dies, or simply let the head win within the few frames before the flag. Keep the rule for Zun.
- For the owner to decide: a man shot in the head by a guard's stray bullet no longer counts. "Headshot kills" suggests so.

**Test (stricter, not softer):**
- Before each press: read the clip, wait for the reload; read the head bone's place, turn until the view points at it, press only then.
- Print the shot counter (`c47menu_shots`) and the game's own zone (0x6c0, 1-6) per shot, so a miss, a body hit and a dry press are told apart.
- Read the counters before 47 is placed, not after, so nothing falls between two shots.
- Judge by the game's own zone and by who fired, not by the same bone number the mod uses. Today a neck kill reads
  "results 0, counted 0, fell 1" and passes (:112, `want`).
- Add cases: a neck hit, the cook, a shotgun blast, a guard's bullet killing a man (must count 0).

## Not known
- Who fired the bullet of shot 20 (the shooter is not logged). A, B and C have not been seen in a game.
- `next`'s night run kept only its last 12 lines, so its earlier rows could not be checked.
