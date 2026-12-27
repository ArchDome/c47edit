# Time bonus (owner, 2026-12-27 02:45)
Owner: "How about missions give you a bonus depending on how long it took to beat?"
PROPOSAL (not yet confirmed by the owner):
- A bonus on top of the pay, NEVER a penalty: a slow, patient player gets the full pay as now.
- Up to 20 % of the mission's pay. Full at the mission's fast time, sliding to 0 at its relaxed time. Pay on Normal: C1_2 6000, C1_3 7500, C1_4 8000, jungle 19500, C3_1 12000, C2_1 14000, C2_2 18000 = 85000, so at most 17000 in a whole campaign.
- Must be clean: an alarm, a found body or a dead civilian = no bonus. Otherwise running through shooting would be the best plan.
- The jungle is one job: one clock over C4_1 + C4_2 + C4_3. Missions without pay (C1_1, C5_1, C5_2) have none.
- Clock: the mission's own time (clock.rs: menus and pause do not count; cutscenes neither); a save keeps it, loading goes back to the save's time.
- No clock on the screen during the mission (it would push the player). On the pay page: "Time 14:20, bonus $1,150", best time per mission and difficulty kept. The newspaper may say "gone within minutes".
- Times per mission: from the walkthrough runs (fastest possible) and the owner's own playtests (real), never guessed; scripted waits count in.
- The retirement goal (118000 / 85000 / 65000) must be recalculated in economy_model.py, or Italy gets too easy.
