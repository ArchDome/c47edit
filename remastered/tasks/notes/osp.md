# On-site procurement (OSP), the miser, tower binoculars, jungle stashes

## THE OWNER'S WORDS (2026-12-27, evening), as rules
1. Every guard in a watchtower carries binoculars in his inventory.
2. The lead man of a jungle patrol, the officer, also carries a compass.
3. The miser playstyle: EVERY mission can be beaten with nothing bought in the laptop shop.
3a. (later the same evening) "Lets have the GPS tracker be the only exception, thats the only thing you need to buy to beat the game. No car bomb the
   player can find tho in the mission, you have to buy it." So: the GPS transmitter (C2_1) stays in the shop at its price, no copy in the world, not
   given for free. The car bomb exists only in the shop, and C1_2 must still be beatable without it (another way: knife, rifle, disguise).
4. Every mission has weapons in the world that 47 can pick up, and among them at least one melee weapon.
5. The placements that exist stay; we add to them, in places that make logical sense.
6. Jungle: the crashed ammo stashes also hold weapons. The harder a stash is to reach, the stronger what is in it may be
   (a sneak peek at a later weapon).
7. Jungle: given time, guard patrols find these stashes and recover them: they carry them across the bridge.

## WHAT THE STOCK GAME HAS (read from the level files, 2026-12-27; loose items only, not what people carry)
| Mission | Guns lying about | Melee lying about |
|---|---|---|
| C1_1 | none | none |
| C1_2 | 1 item called "Sniper" | none |
| C1_3 | none | KitchenKnife |
| C1_4 | 3 AK47, 2 R93, GunHardBaller | none |
| C2_1 | none (Binoculars, Suitcase) | none |
| C2_2 | group "ExtraItems": Beretta92, silenced Beretta92, Franchi, Hardballer, silenced MP5, MiniGun, WA2000, CarBomb | none |
| C3_1 | FrantzFuchsLuger | 3 kitchen knives, 1 meat cleaver |
| C4_1 | crate 03: 2 Berettas; crate 07: M16A2; crate 09: 2 M60; tower: R93 | none |
| C4_2 | M16A2 | none |
| C4_3 | 2 AK103, 2 M60 (+ Items/M60), 2 M16A2, MiniGun, 2 SilencedGun, R93 | 5 Pentagon knives at the start crate |
| C5_1 | 2 Franchi, WA2000, 2 Uzi, 2 shotguns, M16, HardBaller | none (poison injections) |
| C5_2 | MP5, MiniGun, shotgun (+ the training course's guns) | 4 Pentagon knives + Pianostring on the course |

- No loose melee weapon: C1_1, C1_2, C1_4, C2_1, C2_2, C4_1, C4_2, C5_1.
- No loose gun: C1_1, C1_3, C2_1.
- C4_1 has nine crates. 01, 02, 04, 05, 06 and 08 hold ammo only; 03, 07 and 09 have guns.
- Compass and Binoculars exist as items (`Items/Compass`, `Items/Binoculars`) in the mission files; Compass is in all but C0_1.
- Tower men found by name: C1_4 RedDragonMemberTower1/2 and GardenTower1/2; C4_1 TowerSoldierFront/Back;
  C4_3 group TowerGuards. The C4_3 script count says 16 tower men.
- NOT checked: whether 47 can reach C2_2's ExtraItems, whether what our build adds changes this table, and what each
  mission's goals need (car bomb, rifle, wire).

## MY PROPOSALS (Claude's, open to the owner)
- Melee where it belongs: restaurant and kitchen = cleaver or knife; harbour and ship = crowbar or fire axe only if the
  model exists; jungle = knife in a crate or stuck in a post; asylum = knife in the kitchen or workshop. Items the game
  already has first; a new model is a separate job.
- A goal item that only the shop sells (such as a car bomb) gets one copy in the world, or a second way to reach the goal.
- Found weapons cost nothing. Whether they may be kept for the hideout follows the existing rule for weapons brought home.
- Stash contents by difficulty of reach: easy = Beretta + ammo; middle = M16 or AK; hard = R93 or M60. One sneak peek per
  jungle level at most.
- Recovery: a patrol that passes near a stash stops, the officer looks at his compass, two men pick up what is left, and
  the patrol walks it over the bridge to the camp. First stash about 6 minutes in, one at a time, nearest to a patrol
  first. What 47 took is gone; what they carry drops when they die; delivered weapons lie in the camp, still to be stolen.
  Times are tuned in play. If 47 is seen, the recovery stops and the normal alarm rules (SUSPICION.md) hold.
- Works for C4_1 to C4_3 as one big mission: what is recovered in one level is found in the next level's camp (later step).

## DONE MEANS
- A list per mission: every goal, and how it is done with nothing bought. Each "impossible" gets a fix, not a note.
- Every mission: at least one gun and one melee weapon that 47 can really pick up, seen in the game.
- Tower men and officers searched in the game: binoculars and compass are there and can be taken.
- One recovery watched from start to bridge in the game, with a clip.

## State 2026-12-28 00:56 (A3's reading of join 10c)
Winnable with nothing bought, on paper: C4_1, C4_2, C4_3, C5_1, C5_2. Not without world_weapons = yes: C1_1 (no weapon at all), C2_1 (none until Ivan comes).
Open even then: C1_2 (no honest way without the bomb shown yet), C1_4, C1_3 / C3_1 (knife against the door search), C2_2 (330 m to the truck).
No melee weapon even with the switch on: C2_2, C4_1, C4_2, C5_1 (at A2). Next: A3 tries the five placed weapons in the game; proven = the switch goes to yes.
