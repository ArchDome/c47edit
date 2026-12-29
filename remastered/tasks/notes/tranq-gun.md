# Tranquilizer rifle + fee for animals (owner 2026-12-29) - PLAN, nothing built
Owner: "Animals actually kills incur a small fee ... a tranquilizer dart gun, not like a tribe made it, an actual modern one. Maybe a random guard has it on the C4_2 mission. So the
only way to take out an animal in an SA way is with the tranq gun."
## Animals (replaces "pigs and dogs are free", jaguar-fine.md)
| | killed by 47 | put to sleep |
|---|---|---|
| pig, dog | small fee (100 / 150 / 200, first numbers), Silent Assassin lost | free, SA kept |
| jaguar | the big fine 80 / 100 / 150 % of pay, SA lost | free, SA kept; asleep = safe tunnel |
Killed by somebody else: nothing. Animals never count as guards, for Badass or in the paper. Leading the jaguar to its food stays the way without any gun.
To check: Silent Assassin in C2_1 / C2_2 must be possible past the 6 and 9 dogs without touching them, since the rifle is only found later (C4_2) on a first campaign.
## The gun
Modelled on today's CO2 dart rifles for vets: slim, about 1 m, 2.9 kg, long thin smooth barrel, big gas cylinder and pressure gauge under it, small scope, dart with a bright
tuft of wool on its tail. Real ones: aimed at 20 m, used from 1 to 40 m. Our own mesh and texture, no maker's name or logo. In the shop list: "Tranquilizer rifle".
- One dart at a time, slow reload (2.5 s), a soft puff (as quiet as our silenced pistols), three darts with it. The dart drops with distance: past 25 m aim higher.
- An animal hit does not fall at once: it is angry for about 5 s, then lies down. So: distance, a tree, or run. Sleeps for the rest of the mission.
- The dart stays visible in the animal.
## Where
C4_2: one of the 9 soldiers, picked by chance at each start and kept in the save. He carries it on his back, so it can be SEEN from far. Clues only (owner's rule): two soldiers talk about the
animal that took a man; an empty cage and a box of darts in the camp. No text tells what it is for. Once taken out of the level it is owned like every weapon (the shop, later the rack) and
counts for the challenge "find the weapons".
## Built on
rr_sleep.py / sedative.rs (syringe): state RRSedated sits in being.sdl, which animals use too. Item: copy the blowpipe's group (single darts, no recoil) with its own mesh, sound and pose (UB_Aim_Rifle
fits: barrel height as a rifle). Animals need a lying pose: death pose without the death, as the syringe does with men.
OPEN, asked: what a dart does to a person. Proposal: the dose is for a big cat, so it kills a man after some seconds and counts as a kill; the syringe stays the only way to spare people.
Order: animal fee now (one table), rifle after the hideout.
Sources: a retailer's data for a vet's CO2 rifle (length, weight, range), its manual (aimed at 20 m).
