# Weapon rewards for the SA and BA tracks (owner, 2026-12-29) - PLAN, nothing built
Owner: a clear outline of the weapon on the card, and the description says a weapon is the reward. SA halfway: a sleeping gas bomb set off by
remote. BA halfway: two silenced MP5Ks (akimbo). BA complete: a silenced SPAS-12 (the game's Franchi) with its stock unfolded.
SA complete: not named this time. Earlier plan (PROPOSAL_META_PROGRESSION.md, approved 2026-12-14): SA complete = silenced minigun 47 can
sprint with, BA complete = RPG. DECIDED (owner, 12-29): SA complete = the silenced minigun stays;
the SPAS-12 is BA complete; the RPG moves to a 100 % complete profile, every challenge unlocked.

## The tracks (proposal)
- 12 missions: C4_1, C4_2 and C4_3 each count on their own (owner 12-29: "the three jungle mission still count as their own missions").
  Halfway = any 6, complete = all 12, any difficulty. profiles.rs already counts SA as n/12.
- Kept per profile, never taken back. C5_2 can still give SA and BA in one run (every death there is a target): it counts for both.
- Card: outline in the picture's place, "n of 6 / 12" with a bar, "WEAPON REWARD" and the name. Earned = the weapon in colour. cards-drawing.png.
- Reward weapons turn up on the hideout rack and in the shop of every mission (price: open).

## What each one needs (read from the files, not tried in a game)
| Reward | There already | Missing |
|---|---|---|
| Sleeping gas bomb | branch remote-bomb 107cb86e5: put down anywhere, set off by key, 11 of 12 checks green; bomb + remote models in C4_3; sedation from the syringe | gas instead of the blast (sleep, not dead, nobody hears a bang), cloud, own model, F5/F9 proof |
| Two silenced MP5Ks | two-gun poses and the [2x] box for one-hand guns; MP5 and MP5SD models | the engine refuses two SMGs (a2-buymenu.md: Hands 3; only Hands 1 pairs). Try a copy with Hands = 1. Unknown: automatic fire from both hands, poses. Own short model without stock |
| Silenced SPAS-12 | Franchi model: the folded stock is two separate parts (hi-res), so it can be swung round the hinge; the Silverballer SD shows how a silenced copy is made | silencer part, quiet shot + short hearing range, the small in-hand model checked the same way, is it held at the shoulder (Hands 8) |
| Silenced minigun | minigun in C2_2 and others | quiet shot, sprint rule |
| Rocket launcher (100 % profile) | explosions: the car bomb and the remote bomb's blast | everything else: own model (never from another Hitman game), a flying rocket, sounds, two-hand hold. The biggest job: last |
All: the item group must be copied into every mission (as rr_second_pistols.py does), otherwise the shop takes money and gives no gun.
Sleeping men are not kills: the gas bomb keeps SA. Bodies found still count against SA.

## 100 % (proposal)
- Counts every challenge that can be earned in the player's version; one that cannot be earned (Need Part / Later / More switched off, today Stowaway)
  must not count, or nobody ever gets there. SA / BA / suit marks on all difficulties are challenges too, so 100 % includes Professional.
- New challenges in a later version never take the launcher away again.
- Every reward track shows on the same page: 6 SA, 12 SA, 6 BA, 12 BA, 100 %. cards-drawing-2.png.

## Order
1 track counter + cards - 2 SPAS-12 - 3 gas bomb - 4 MP5K trial (one copy with Hands = 1, two in the hands, fire) before any model work. - 5 minigun - 6 rocket launcher.
