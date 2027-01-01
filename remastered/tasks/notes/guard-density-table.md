# Guard density: today's guards against the three plans, per level and difficulty (Coordinator's row 8)

Branch a2-guard-table, on a2-b11-join13 75fae6995. Paper only: no game, no build, no level changed.

## The three plans
- **Owner plan**: C47-comms/guard-density.md (owner, 2026-12-26). It gives rules, not men: Easy = today; Normal = about a third
  more men on patrol; Professional = about double, some in twos. It also gives its own "today" counts.
- **Clone plan**: tools/rr_guard_density.py + tasks/notes/guard-density-clone.md + tasks/notes/a2-fix-guard-density.md
  (pc/guard-density 5b69895e, a2-fix-guard-density 4c81e346b; both in join13). C4_2 only. Switch `guard_density`
  (off) adds N_BUILD = 1 new man, RRGuard1, on every difficulty. Tried in the game with 1 and with 10 men (5 loops).
  There is no split by difficulty yet: only a proposal (question 4 in the clone note).
- **Level papers**: branch a2-papers 69eb1d941, folder tasks/notes/a2-guard-density/ (C2_1 from a2-guard-density-c21
  6f724ccd8, C4_1 from c41 644e3e010, C4_2 from c42 155c2e0b7, C4_3 and C2_2 from c43 47834f201). Numbers per level
  and difficulty. Not merged into join13.

## How "today" was counted
- Tool: `tools/re/guard_table_count.py` (new, read only). It reads the clean level zips (C47_GAME_FRESH) with
  tools/levelmap.py `characters()` and `routes()`. Output: tools/test-results/guard_table_count.txt, and per script in
  `today.tsv` (this folder).
- The clean files are what the mod ships today in these five levels. No switch that is on by default adds, removes or
  moves a man there. In mod/features.ini these are off: `guard_density`, `c2_1_fixes`, the four C2_2 quiet-way switches
  (`ship_guard_shift` etc.) and `world_weapons`. rr_c21_suit.py is not called by build_mod.py. The switches that are on
  (e.g. `jungle_suit_hostile`) change how men act, not how many there are or where they stand.
- People = characters with a script. Armed = everyone except dogs, animals (pigs, jaguar) and "other" (targets,
  civilians, natives, U'wa, ship's captain and machine crew, Boris, Ivan).
- Walking = armed men on a patrol list, plus men whose own script walks posts (C2_1 gang men 03 and 04; C4_2
  PatrolGuardA, B and B_Follower). Not counted as walking: C4_1's Delegation (walks once to the wreck, then stands),
  the river helicopter's man (rides), and C4_2's two square guards (a 6 x 6 m square on a temple top: a post).
- The same men stand there on every difficulty. No stock script reads the difficulty (clone note, question 4), and no
  mod step removes men by difficulty. So "today" is the same number in Easy, Normal and Professional.
- The owner's rule column is worked out from today's walking men: Normal = round(walking x 4/3), Professional = walking x 2.

Today, all difficulties:

| Level | People | Armed | Walking | Standing | Dogs | Animals | Other |
|---|---|---|---|---|---|---|---|
| C2_1 | 24 | 15 | 5 | 10 | 6 | 0 | 3 |
| C2_2 | 74 | 58 | 29 | 29 (8 of them snipers) | 9 | 0 | 7 |
| C4_1 | 82 | 67 | 12 | 55 | 0 | 0 | 15 |
| C4_2 | 26 | 9 | 3 | 6 | 0 | 4 | 13 |
| C4_3 | 97 | 96 | 36 | 60 | 0 | 0 | 1 |

The armed counts for C4_1 (67), C4_2 (9) and C4_3 (96) match economy_model.py KILLABLE, which was counted another way
(DNA codes).

## The table
"Walking" = armed men who walk rounds. "new" = men added to the level. "start walking" = standing men given a round.
Differences are against today (walking).

### C2_1 (par 14 in mod/economy.txt and PAR.md; job 191's route count gives 6)
| Difficulty | Today armed / walking | Owner rule: walking | Papers: armed / walking (new, start walking) | Clone | Papers vs today | Papers vs rule | Most armed men 47 can kill / par |
|---|---|---|---|---|---|---|---|
| Easy | 15 / 5 | 5 | 15 / 5 (0, 0) | - | 0 | 0 | 15 / 14 = 1.07 |
| Normal | 15 / 5 | 7 | 16 / 7 (1 hall round, fire man G03 walks) | - | +1 armed, +2 walking | 0 | 16 / 14 = 1.14 |
| Professional | 15 / 5 | 10 | 20 / 11 (5: hall round, 2 in the hall, a pair between the halls; G03) | - | +5 armed, +6 walking | +1 | 20 / 14 = 1.43 |

### C2_2 (par 16 in mod/economy.txt and PAR.md; job 191's route count gives 10)
| Difficulty | Today armed / walking | Owner rule: walking | Papers: people / armed / walking (new) | Clone | Papers vs today | Papers vs rule | Most armed men / par |
|---|---|---|---|---|---|---|---|
| Easy | 58 / 29 | 29 | 74 / 58 / 29 (0) | - | 0 | 0 | 58 / 16 = 3.6 |
| Normal | 58 / 29 | 39 | 84 / 68 / 39 (10: five harbour pairs) | - | +10 / +10 | 0 | 68 / 16 = 4.3 |
| Professional | 58 / 29 | 58 | 101 / 85 / 56 (27: ten pairs, one team of three) | - | +27 / +27 | -2 | 85 / 16 = 5.3 |

### C4_1 (par 8)
| Difficulty | Today armed / walking | Owner rule: walking | Papers: people / armed / walking (new, start walking) | Clone | Papers vs today | Papers vs rule |
|---|---|---|---|---|---|---|
| Easy | 67 / 12 | 12 | 82 / 67 / 12 (0, 0) | - | 0 | 0 |
| Normal | 67 / 12 | 16 | 82 / 67 / 16 (0; 2 chatting pairs walk) | - | 0 / +4 | 0 |
| Professional | 67 / 12 | 24 | 86 / 71 / 24 (4 new; 4 pairs walk) | - | +4 / +12 | 0 |

### C4_2 (par 3)
| Difficulty | Today armed / walking | Owner rule: walking | Papers: soldiers / walking (new, start walking) | Clone (switch on) | Papers vs today | Papers vs rule |
|---|---|---|---|---|---|---|
| Easy | 9 / 3 | 3 | 9 / 3 (0, 0) | 10 / 4 | 0 | 0 |
| Normal | 9 / 3 | 4 | 9 / 4 (0; PigWatchingGuard walks) | 10 / 4 | 0 / +1 | 0 |
| Professional | 9 / 3 | 6 | 10 / 7 (RRGuard1 new; TalkingGuard1 + 2 walk) | 10 / 4 (10 men tried: 19 / 13) | +1 / +4 | +1 |

### C4_3 (par 18)
| Difficulty | Today armed / walking | Owner rule: walking | Papers: people / armed / walking (new, start walking) | Clone | Papers vs today | Papers vs rule |
|---|---|---|---|---|---|---|
| Easy | 96 / 36 | 36 | 97 / 96 / 37 (0, 1: the c4-3-suit kitchen man) | - | 0 / +1 (*) | +1 (*) |
| Normal | 96 / 36 | 48 | 103 / 102 / 49 (6 new, 6 start) | - | +6 / +13 | +1 |
| Professional | 96 / 36 | 72 | 110 / 109 / 61 (13 new, 11 start) | - | +13 / +25 | -11 |

(*) The papers' Easy takes in the c4-3-suit plan's changes (the kitchen man walks, towers turn). build_mod.py does not
ship them, so today's walkers are 36, not 37.

## Where the plans disagree
1. **Today's numbers.**
   - C2_1: the owner plan says 3 walk / 12 stand. The count (and the C2_1 paper) says 5 / 10: gang men 03 and 04 walk
     rings in the hall of the deal.
   - C2_2: the owner plan says 22 walk / 26 stand. The count (and the paper) says 29 / 21, plus 8 snipers. The 8 ship
     crew with GuardPointLists walk, and PatrolA stands.
   - C4_1: the owner plan says 81 people, the count says 82 (the river helicopter's man).
   - C4_2: the paper says 14 natives, the count says 13 (7 walking natives + 6 on ledges; 26 people in all).
   - C4_3: the paper says 59 standing, the count says 60.
2. **C4_2, where the new man goes.**
   - The clone's RRGuard1 walks a 3-point triangle on open ground north of the camp (48900..50800, 6200..9200).
   - The paper's RRGuard1 walks a 4-point loop on the west trail south of the pig pen (41165, -1460 ...).
   - Same name, different round. The clone's loop 4 circles the talking guards' hang-out, where the paper makes those
     two guards walk instead.
3. **C4_2, on which difficulty.** The switch adds the clone's man on every difficulty. The owner plan and the paper
   want Easy unchanged and the new man on Professional only.
4. **C4_2, how many.** The clone proved 10 new men in the game (the PC: 137 -> 132 fps). The paper adds 1 new man and
   gets the rest by making standing men walk. The owner rule needs only 6 walking.
5. **C4_3, Professional.** The owner rule gives 72 walking. The paper stops at 61 because of the 110-people mark
   (the owner plan's "upper mark for now", from C1_4's 109). The other standing men are needed at the towers, the
   house, the lab and the gates.
6. **C2_2, Professional.** The paper has 56 walking against the rule's 58 (two short). It dropped H1 and H6, which
   closed 47's way on the west quay.
7. **Rounds of more than 4 points.**
   - The clone note says up to 4: the C4_2 donor caches only 4 paths.
   - The C4_3 paper uses the PatrolGuard donor, which caches every leg, and has rounds of 5 to 8 points.
   - The C4_1 paper's N1 has 7 anchors. The C4_1 donor never caches paths, and its stock lists have 11 to 22 points.
   - C2_2's rounds stay at 4 points or fewer.
8. **C2_1's halls.** The owner plan asks for "a round outside round each hall" and asks whether men stand at all three
   halls. The paper answers: men only at the hall of the deal (as the stock dogs and gang men do), with a set of posts
   for each hall.
9. **Stops.** The papers' rounds have stops: C2_1's hall round stops 24 s to keep in step with dog 2, and the C4_1
   pairs stop 20 s at each end. The clone recipe and the stock list donors never stop, so stops need a new script.
   Without stops the computed gaps change.
10. **Long legs.** The clone proved legs up to 35 m. The C2_1 pair has legs up to 80 m (split to 25 m in its json),
    and C4_3 has legs of 37 to 48 m.
11. **The second man.** The clone's route() puts a second man on the same loop half a loop ahead. The C4_1 and C4_3
    papers put him 2 m / 3 s behind. C2_2's second pairs run half a lap behind, like the clone.
12. **Taking men out by difficulty.** All three plans agree that one level holds the Professional men and the extras
    are removed at the start. Only the clone note has a design (a scene int RR_Diff + a Hide() script). Nothing is built.

## Pars (C2_1, C2_2 and the jungle)
- The shipped pars in mod/economy.txt are the same as C47-comms/PAR.md and par.py: C2_1 14, C2_2 16, C4_1 8, C4_2 3,
  C4_3 18. economy_model.py PARS["191"] has the route counts: C2_1 6, C2_2 10, C4_1 9, C4_2 2, C4_3 8.
- **C2_1:** par 14 is about every armed man there is (par-floor.md: 15 armed). Even with Professional's 20 men, 47 can
  reach only 1.43x par by killing armed men, so the 2x and 3x steps of the par rule cannot happen. Dogs are billed as
  animal fees, not as guards (economy_model ANIMALS_IN).
- **C2_2:** par 16 against 58 armed men today (85 on Professional): the par rule works there on every difficulty.
- The par is one number per level, not one per difficulty. More men on Normal and Professional make a loud run cost
  more: more men can see 47 and fight him.
- economy_model.py KILLABLE (67 / 9 / 96) holds today's jungle men. With the papers' Professional men it would be
  71 / 10 / 109. With the clone switch on, C4_2 has 10.

## Proven / not proven
- Proven (read in the files): today's people, armed men, walkers and standing men in the five clean levels
  (guard_table_count.py); that no switch on by default changes them; each plan's numbers as written in its own files;
  the pars in economy.txt, PAR.md and par.py.
- Proven by others in the game: the clone's new C4_2 man walks, sees, fights, dies, drops his gun, can be dragged,
  counts in the rating and survives saves. Ten such men run.
- Not proven: any plan's Normal or Professional men in the game; which men count as "walking" for the owner's
  "a third more" (this table uses patrol lists plus scripted rings); the planned rounds and their gaps (computed sight
  only); how to take men out by difficulty (not built); whether the game bills C2_1's dogs as guards.
- Only a game can show: the new rounds walking as planned, the frame rate with the Professional men (above all on the
  laptop), and whether the quiet ways stay open.
