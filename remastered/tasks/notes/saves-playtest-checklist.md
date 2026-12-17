# Saves playtest checklist (owner) - branch saves / main 9eadb6e+

Keys: F5 = quicksave, F9 = quickload (load restarts the mission behind the loading curtain, then puts everything back). Saves are refused
during dialogs, cut sequences and in C1_2 until the passengers left the car (~30 s): "Cannot save now" is expected there; try again later.
Expect a short curtain ("Loading") on every load. Do not expect the ragdoll pose to be restored (SavesRagdollPose is off).

## Fixed since the last playtest - please try these
1. C4_1 (brothel): F5 anywhere, F9 after 10-60 s. Patrol groups must walk again (officer + soldiers); nobody frozen. Wait ~1 min once.
2. C1_2: wait ~35 s (limo passengers gone), F5, F9. LimoDriver / guards / negotiator carry on; no one stuck in the car state.
3. C1_4: F5 anywhere, F9. The waiters, chef and herbalist must walk their routes again (they stood still before); the Madam / patrol guard
   too. Try F9 twice in a row (A2's double-load inventory bug) - inventory must stay the same.
4. Alarms counter and score: F5, raise an alarm, F9 -> alarms back to the saved count.
5. Bodies and items: drop / kill, F5, move, F9 -> bodies and items where they were. Health after a death restart; Uzi drop after "giveall" then F9.
6. Loading curtain is on by default (LoadScreen=1).

## Per level F5 / F9 (ROADMAP 1.7): C1_1 C1_2 C1_3 C1_4 C2_1 C2_2 C3_1 C4_1 C4_2 C5_2 pass in the automatic matrix.
Report for each: 47 back at the saved spot, alive/dead characters as saved, nobody frozen after ~1 min, game keeps running.

## Known open - do not be surprised
- C0_1 (training): F9 stalls (load error 7). Under investigation / saves may be disabled there.
- C4_3: F5 refused for ~60 s (intro), later ignored in the automated test (standing 47 dies there); try a real F5 after the intro.
- TribeMember6_2 (IndianPairedGuard) is eating after a load - probably his normal state.
