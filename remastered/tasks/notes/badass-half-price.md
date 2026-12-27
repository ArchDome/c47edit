# Badass Assassin: the cleaners work for half (owner, 2026-12-27)
Owner: "The way we've balanced cleaning costs makes the Badass Assassin playstyle much harder. Perhaps Cleaning costs are cut in half
if you achieve badass assassin?"

Example, C1_2 Normal, 12 guards (all headshots), 5 bodies found, 4 witnesses, 3 alarms, no civilians:
base 4390, beyond patience +1390, x 66 % = 3.815 of a reward of 6.000 -> keeps 2.185. At half: 1.907 -> keeps 4.093 (before expenses).

Rule (first version):
- When the mission ends as Badass Assassin (badass.rs, the title really given on the rating page), the finished bill counts 50 %
  (mod/economy.txt [rule] badass = 50; 100 = off). After the doubling, BEFORE the bankruptcy check.
- Civilians stay full price: their part of the bill is not halved. (Proposal, open to the owner.)
- THE CATCH: on Normal and Professional more than 18 dead = the cleaners refuse = bankrupt at once. Half price does not help there.
  Proposal: with Badass Assassin they never refuse. OPEN: owner's answer; until then built as its own number (badass_refuse), default as today.
- The jungle is one job of three levels: the title counts per level, the halving too.
- Payout page: every cut at full price first, then as the LAST line, in the good green: "Badass Assassin: half price  +1.907", the sum
  counts UP. The worst mistake then comes second to last.

# OWNER DECIDED (2026-12-27, second message) - replaces the proposals above where they differ
"Cleaners should never refuse the job no matter how many people are killed. However civilians deaths should be heavily penalized and it
also disqualifies you from BA." And: "I don't want to punish the players too harshly" (C4_3 named).
1. NO REFUSAL, on any difficulty: refuse = 0 0 0, then take the rule out of econ_pure / economy.rs / the shop text / the model (lean).
2. ONE dead civilian = no Badass Assassin (SPEC_RATING section 6 and badass()). C1_4's waiter: the known quiet route calls him the only
   unavoidable innocent. Find out which routes force a civilian and which DNA code he has; report, no silent exception.
3. Civilians cost a lot, always full price, never under a cap or a discount.
Why the 18 was wrong: it came with the money rule of 12-26 as a GUESS (average player = 4 guards in EVERY mission). Not the owner's.
Kills per job, average player, ESTIMATED from the routes (not measured): C1_2 6, C1_3 5, C1_4 15, jungle 29 (C4_1 8, C4_2 3, C4_3 18),
C3_1 6, C2_1 14, C2_2 16. Owner's logs in 045 (highest value seen, free play): C1_4 29 dead, C1_3 11.
PROPOSED numbers (the owner has not said yes to these):
- cap on guards + bodies + witnesses + alarms together: 50 / 50 / 70 % of the job's reward (today 50 / none / none). Without it an
  average jungle run still costs 120 % of its pay on Normal and 215 % on Professional, refusal or not.
- one civilian about 5 / 15 / 25 % of the reward (units 600 / 1350 / 1700; today 200 / 450 / 700 = 1 / 4 / 10 %).
- Badass Assassin halves the capped part. Bankrupt stays possible: through civilians and through spending too much.
