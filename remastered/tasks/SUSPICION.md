# The suspicion memo (owner asked for it 2026-12-27) - LOCKED by the owner 2026-12-27; only the owner changes it
Every decision about what guards notice and how they react defers to this page. Not covered here = ask the owner, add the answer here, then build.
Owner: "In World of Assassination I liked how there was guard escalation in stages." The ladder below is that idea in our own way;
the comparison with that game is from general knowledge, nothing was measured or taken from it.

## 1. The ladder: one per guard
| Stage | What he does | What the player can do |
|---|---|---|
| 0 Calm | his post, his round | |
| 1 Notices | head, then shoulders turn to 47; he goes on with what he does | stop it or leave his sight: nothing happened |
| 2 Wonders | stands still, hand on the chin, a few steps closer | the same; he looks after 47 for a moment, then goes back |
| 3 Challenges | walks up and says what he wants: leave, put it away | obey in time: he watches, then stage W |
| 4 Threatens | gun out, not firing; last warning or escort; the nearest colleague looks over | obey at once: escorted out or let go, then stage W |
| 5 Attacks | fires, calls the others | fight, or break his sight |
| 6 Hunts | last place he saw 47, then a search in pairs | hide, new outfit, leave |
| W Wary | back at his post, but looks round more; the next time he starts at stage 2 and is faster | wait it out (Easy short, Professional long) |

## 2. Four kinds of reason: where he starts, how far it goes
| Kind | Examples | Starts | Goes to |
|---|---|---|---|
| A Odd | looked at closely in a disguise, a noise, an open suitcase | 1 | 2; a colleague in the same outfit: 3 and on |
| B Not allowed | forbidden place, a detonator in the hand (Professional) | 1 | 5, through every stage |
| C Dangerous | a gun in the hand, dragging a body, standing by a fresh body | 2, fast | 5, through 4: he threatens before he fires |
| D Attack | shooting, aiming at somebody, a killing he sees, pressing the detonator in front of him | 5 | 6 |
No reason: walking, running, opening doors in a public place (owner 12-25: ordinary movement is not punished).
Two reasons at once: the worse kind decides the stage, the other one only makes it faster.

## 3. Rules that always hold
1. **No jumps.** One stage after the other; only kind D goes straight to 5.
2. **Seen before it hurts.** The player can tell every stage from the guard's body and voice, and has time to answer it. (Owner,
   playtest 045: always clear BEFORE you are detected.) The bar and the small reason icons say the same as his body, never more.
3. **Every stage has a way back,** and the challenge says what it is.
4. **What he sees counts, not what the game knows.** Distance, light, angle, cover and time in sight. No hidden second count.
5. **News travels by people.** Others know because he shouts, points or walks over, not by magic.
6. **The outfit is asked first.** An outfit that may carry a gun or be in that place gets no challenge for it from strangers. For
   something it may not have (a detonator) it doubles the time, no more. Colleagues in the same outfit look closer.
7. **Every reason has its own path.** Never borrow another reason's switch because it happens to end in the right animation.
8. **Difficulty changes time, distance and help on the screen, not the order of the stages.** Which things count as a reason may
   differ (the detonator: Professional only). Professional: one challenge, no second one.
9. **Loading a save keeps his stage and his warnings.** Pause and menus stop his clock.
10. **The level may be stricter, and says so:** marked hostile ground (jungle camp, Lee Hong's office) starts at 4. A manhunt starts every guard at 2.

## 4. Before anything new is called done
- Which kind (A to D)? Which outfits are excused? Which difficulties?
- Tried in the game: each stage reached; put away or left at 1, 2, 3 and 4 and he really goes back; near and far; from behind; two
  guards at once; in an allowed outfit, a forbidden one and the suit; F5 / F9 in the middle; all difficulties; the thing switched off.
- A test that only checks "he draws his gun" proves nothing about the way there.
- Then one whole mission where it matters, played through: still fair? Is the quiet way still open?

## 5. Where we stand (from our code and notes, not all replayed)
| Reason | Today | Missing |
|---|---|---|
| Forbidden place | bar, warnings, escort, attack; only with some guard families | plain guards never warn; stage 4 |
| Gun in the hand | bar fills in 0.3 s (2 m) to 6 s (30 m), then he fires | 3 and 4 |
| Body beside him | the same, faster | 3 and 4 |
| Disguise seen through | bar, then attack | 3 and 4 |
| Detonator, Professional | first version (87735ffb): bar, then attack, by the disguise's path (breaks rules 1, 6 and 7) | everything between; not to be joined |
| Stages 1 and 2 on his body | built (suspicion-gestures), last fixes not looked at in the game | that look; walking closer |
| 6 Hunts, manhunt | built (guards-045, target-manhunt) | - |
| W Wary | alert levels for the whole place | one guard's own memory |

## 6. Order of building
1. Stages 3, 4 and W once, as one shared part for all guards, with the reason handed in; the trespass warnings move onto it.
2. The detonator as the first new reason, trial in C1_2 (car bomb). 3. Disguise. 4. Body. 5. Gun, last: it changes the game most (rule in section 7).

## 7. Decided by the owner
- 2026-12-27, a gun in 47's hand: "guards warn 47 first with a gun out but attack when 47 aims at them."
  - Gun in the hand, not aimed: stage 4. The guard draws, holds 47 at gunpoint and warns; he does not fire. the way out is to DROP it (below).
  - Still in the hand after the warning: he attacks (rule of the ladder). A second warning only below Professional.
  - 47 aims at a guard, or at somebody he can see: attack at once, no warning.
  - Aiming = the aiming stance with the gun pointing at the person, not the crosshair brushing past him in a turn (a short moment on him, to be tuned in play).
  - An outfit that may carry a gun: no warning for carrying it (rule 6); aiming at people counts there too.
- 2026-12-27, later: "If a guard yells at you to drop your gun and you obey, then things de escalate and the guard grabs your gun to put away. But if you
  holster the gun instead, guards still yell at you and will shoot if you don't drop the gun."
  - From the yell on only a DROPPED gun ends it. Holstering does not: he has seen the gun, keeps 47 at gunpoint, says it again and the time runs on; at its end he fires.
  - Dropped: his gun comes down, he walks over, takes the gun and carries it to the guards' secure place (parts we have: rr_secure.py, guards-clean-up).
    47 may walk away; that guard is wary (W). The gun is lost unless 47 fetches it back; taking it in front of a guard is stage 4 again.
  - One guard fetches, the others who saw it calm down with him. If the fetching guard is stopped on the way, the gun lies where he fell.
  Our reading, the owner may correct it:
  - Before the yell (stages 1, 2) putting it away is still enough, he was not sure yet.
  - Running out of his sight during the yell = stage 6, he hunts an armed man.
  - He only knows the gun he saw: other hidden guns stay with 47. Taking out another one = attack.
  - A gun thrown AT him is an attack, not obeying. The normal drop key (tap G) is the way to obey; the picture tells it, no new text.
  - The same holds for a detonator: the yell is "put it down", so from stage 4 on he must drop it and may lose it. At stage 3 putting it away is enough.
- 2026-12-27, epilogue: "48 can see through any disguise that's a good rule."
  - Agent 48 only (the last mission). He knows 47 in any clothes, but he must still SEE him: walls, darkness and distance work as for everyone.
  Our reading, the owner may correct it: he does not climb the ladder and does not yell; he tells no other policeman, so the disguise still works on all the others.
- 2026-12-27, stage 2's gesture: "What if its a random animation that plays for variety? We can be inspired by both the rubbing the back of the head and the hand on chin"
  - Stage 2 (Wonders) shows one of two gestures, picked at random: hand on the chin, or rubbing the back of the head. Both mean the same; the stage, its time and its way back do not change.
- 2026-12-28, who a manhunt puts on alert (rule 10 with rule 5): "when a manhunt starts only guards who hear the news. Some kind of proximity based propigagtion I suppose"
  - Only a guard who has heard starts at stage 2; the others go on as before. So "every guard" in rule 10 means every guard who has heard. The news goes from man to man, to those near enough.
