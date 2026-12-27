# The payout screen after a mission (owner, 2026-12-27 14:10)
Owner: "The presentation of the post mission payout screen is gonna be important. I think first the player should see the mission reward, a nice sum! And then every mission deduction one by one taking a cut out of your paycheck."

## Today
Debriefing laptop, page 1: the stock page types the objectives and about 10 s of text; our rows (economy.rs) are a plain list that is
simply there: Mission reward, Expenses, Cleaners (one sum), Income. Only the bankrupt page splits the cleaners' bill by kind.

## The scene (coordinator's plan; owner's order: reward first, then the cuts one by one)
1. **The reward, alone and big.** "MISSION REWARD  $12,000" in the middle, about 1.2 s with nothing beside it. He has earned it.
2. **Bonuses, if any**, go on top at once (time bonus, clean scene): the sum climbs to its highest point.
3. **The cuts, one by one.** Each line appears, then its amount leaves the big sum, which drops where the player looks. One line per cause, with its count
   ("2 witnesses  -$3,000", "4 casings left  -$200"), never one lump "Cleaners". Order: what was chosen first (equipment), then the mistakes from small to big.
   The worst mistake comes last. About 0.7 s each, a short stop before the last one. More than 8 causes: the small ones join in one line "Other mess".
4. **What is left:** "YOU KEEP  $7,450", then the new balance, smaller. Below zero the sum turns red: that is the bankrupt ending, already built.
5. **A clean mission:** the same stop where the cuts would come. Nothing comes. "No deductions." Then the full sum. The silence is the reward.
- Sound: one small sound of the game's own laptop per line; a duller one for a mistake; no music sting.
- Space / Enter / A once: everything at once with the right end sum. Again: goes on. Holding Esc skips the end run as built.
- The numbers shown must add up exactly to what is booked, and are booked once, also when skipped, loaded or closed in the middle.
- Easy / Mom: causes that cost nothing are listed with "-" so that a new player learns them.
- Then the Mission Rating page (money first, rating second). Objectives: one short line at the top, no 10 s of typing.
- Causes that are not built yet (casings, damage) get their line when they exist; no empty placeholders.
