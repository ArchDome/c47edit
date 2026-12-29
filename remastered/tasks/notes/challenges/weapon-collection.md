# Challenges: find the weapon (owner, 2026-12-29) - PLAN, nothing built
Owner: every mission with weapons in it has a challenge to find each one, as a hint that there is something to collect. A weapon counts for all
missions at once: the Derringer found in C1_4 is also done in C3_1.

## Rule (proposal)
- 26 weapons = 26 challenges, ONE each for the profile, shown on every mission where that weapon can be found.
- Done = the mission is won with the weapon on 47, and he FOUND it there (floor or a dead man). A bought one does not count.
  Same moment as the armory's unlock (armory.rs ar_mission_done), which today also counts bought ones: keep the shop's purchase list to tell them apart.
- They count for the 100 % profile. Never taken back.
- Page: not 10 more cards a mission: one row "Weapons to find: 3 of 8" of outlines (track-rewards look). Found = picture in colour + name;
  not found = outline + a short hint, no name for the secret ones.
- Store: its own list of 26 per profile (stats_pure CHN is 24 slots a mission: no room, and these are shared).

## Where (osp-audit.md, re-armory.md; * = only with our switches world_weapons / armory)
| Mission | Weapons |
|---|---|
| C1_1 | Uzi, Beretta 92, M60 (helicopter gunner: can 47 get it?), Oyabun knife* |
| C1_2 | R93, Uzi, Persuader, Beretta 92, Oyabun knife* |
| C1_3 | Kitchen knife, sawn-off, Beretta 92 |
| C1_4 | Derringer, Chinese sword*, Desert Eagle, Hardballer, AK47, R93, Uzi, Beretta 92, meat cleaver, kitchen knife* |
| C4_1 | Blowpipe*, R93, M60, M16, AK47, AK103, Beretta 92, Pentagon knife* |
| C4_2 | Blowpipe*, M16, AK47, Pentagon knife* |
| C4_3 | Minigun, silenced Beretta, R93, M60, M16, AK103, Pentagon knife |
| C3_1 | Luger, Derringer, Desert Eagle, Persuader (flower box: to check), Beretta 92, kitchen knife, meat cleaver |
| C2_1 | Uzi, Beretta 92*, Pentagon knife* |
| C2_2 | Franchi, WA2000, minigun, MP5, MP5 SD, silenced Beretta, Hardballer, M16, Beretta 92, Pentagon knife* |
| C5_1 | Stun gun*, WA2000, Franchi, Persuader, M16, Uzi, Hardballer |
| C5_2 | Stun gun*, minigun, MP5, MP5 SD, Persuader, Hardballer |
Only one mission has it: Luger (C3_1), Chinese sword (C1_4), sawn-off (C1_3). Read from the files, not picked up in a game: each needs one try;
a weapon nobody can reach comes off the list. Never on the list: the silencer Silverballers, fibre wire, syringe (shop).
