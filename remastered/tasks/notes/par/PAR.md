# The par rule for cleaning costs (owner, 2026-12-27) - replaces the cap, the patience doubling and the refusal
Owner, in short: no arbitrary cap. The cleaning cost scales with the EXPECTED number of guards killed in the mission (par).
At par: they take some, 47 keeps a decent profit and can buy serviceable weapons. Above par: maybe only a pistol and a knife. Way above
par: bankrupt. Scaling per difficulty: Easy always a profit, even after a massacre; Normal and Professional punish more.
And: NO civilian ever has to die, the sedative syringe is there (sedated is not a kill, SPEC_RATING). So no exception for the waiter.

x = guards killed / par. Guards' share of the job's reward on the difficulty played, in %:
- Easy          75 x / (x + 2.75)              par 20, 2x 32, 3x 39, never above 75
- Normal        30 x + 30 (x-1)^2 above par    par 30, 2x 90, 3x 210
- Professional  40 x + 50 (x-1)^2 above par    par 40, 1.5x 72, 2x 130
Numbers = coordinator's tuning, computed in par.py with the game's real shop prices (pistol + knife 600-615, usual kit 1560-3700).
Normal, 2x par in C1_2 leaves 600 of 6000: exactly the pistol and the knife.
Par (ESTIMATED from the routes; job 191 checks each): C1_2 8, C1_3 8, C1_4 15, jungle 29 as one job (C4_1 8 + C4_2 3 + C4_3 18), C3_1 8,
C2_1 14, C2_2 16. Smallest par 8 (estimates were 5 and 6: with those, few extra kills would ruin him). C1_1 has no pay: open.
Small charges beside it, % of reward each, E / N / P: body found 0.5 / 1 / 1.5, witness 0.5 / 1 / 1.5, alarm 1 / 2 / 3.
Civilian 5 / 15 / 25 % each, never discounted. Easy: at least 20 % of the reward is always left, civilians included.
Badass Assassin halves the guards' part only. One dead civilian = no Badass.
Whole campaign on paper, same play in every job, usual kit bought: Normal par ends with 46 000, 1.5x 24 000, 2x bankrupt in the last paid
job, 3x in the second; Professional par 26 000, 1.5x 4 500, 2x bankrupt in the third. Easy never.
Savings do soften it: a rich careful player survives one bad mission. Intended.
C2_1 needs the 4000 transmitter: `least` before it must stay, or he cannot play on.
Payout line: "Guards killed 12 (par 8)".

# Old gear stays on sale (owner, 2026-12-27) - what makes a sloppy run hurt without stopping him
"Imagine the rotterdam missions, you now have access to badass MP5 and WA2000, but if you've been sloppy you can't afford them and can only
buy your old gear again, the uzi and r93."
- Every weapon once unlocked in the campaign stays in all later shops. Clean shops (tier by balance): C2_1 / C2_2 sell no Uzi and no R93.
- Prices: Uzi 900, R93 1550; MP5 2200, MP5SD 2700, WA2000 9525, minigun 10750.
- The new weapon must be SEEN with its price while he cannot pay it. Today the game hides better goods below a balance (good / best); with
  par the price itself does the gating. Check: drop the hiding (then `shop`, good, best go too = leaner).
- C2_1 also needs the 4000 transmitter: after a 2x-par hotel on Normal 1200 of the pay is left. `least` must cover transmitter + pistol + knife.
