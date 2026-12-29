# Challenge: sword fight with Lee Hong (owner, 2026-12-29) - PLAN, nothing built
Owner: "a challenge where you kill Lee Hong in a sword fight. Have to replay the mission after having unlocked his sword."
Card (C1_4, fits the card's two lines): **"Two Swords"** - "Kill Lee Hong in a sword fight. Bring his own sword."

Flow: first run: kill him, take his sword, win with it = unlocked (armory). Replay: buy it in the C1_4 shop, find him, fight.
## In the game already (C1_4_LeeHong.sdl, read)
State AttackHitman: he draws his sword and attacks by distance: HitClose to 1.8 m, HitLong to 2.5, SwingLong to 3.8, else he runs up and rolls forward;
our taunts play in the fight. CloseCombatChineseSword: HeroCanPickup 0, our `armory` switch makes it pickable and gives it the shop's blank row,
preview included. The front door's frisk takes it off 47 (C1_4_Pimp.sdl): he must come in another way. Good, keep that.
## Counts when (proposal)
- the blow that kills him is 47's with CloseCombatChineseSword in hand, bought or carried in at the start (not just picked up in this run);
- Lee Hong is in the fight (AttackHitman, sword drawn): a stab in the back while he knows nothing does not count;
- nothing else of 47's hurt him in this run: no bullet, no thrown thing, no poison.
## To find out in a game
1 can 47 pick it up from the body and win with it (armory test exists for the row, not for this). 2 how 47 swings it (same item class as the knives),
reach against Hong's 3.8 m. 3 length: our knives kill in 2-3 stabs from the front (damage x4). If the sword does too, the duel is over at once:
then more life for Hong against blades only, sized for about 20-30 s. 4 guards run in: allowed, part of the risk.
