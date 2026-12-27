# C1_4: in through Lei Ling's gate (switch `lei_gate`)

Picture: `plan.png` (not in git: `python tools/scratch/lei_gate/mk.py`, then `plan_map.py`; left the original, right the plan; drawn from the level's own solid faces, not in the game).
Nothing here has been seen in a running game yet. [D] = read from the level data, [C] = calculated, [G] = guess, the game must show it.

## The way
47's start -> side street -> right at the junction -> 25 m of street -> the gate -> the backyard -> either
- the kitchen's back doors (never locked in the mod: `kitchen_doors_open`), or
- the fire ladder -> stairs over the roof -> roof ladder -> the roof terrace.

From the terrace: the brothel's back door (locked for 47 until Lei Ling has talked to him in her room, as now) and the roof with the
helipad and the guards' quarters. He skips the restaurant's front door guards, the bar and the pimp's search. [D]

## Who can see him (all already there)
- The backyard guard (Red Dragon, gun drawn) walks 1-2-3-4, 75 m, and turns 3 m from the gate. [D] 62 s a round, without a stop. [C]
- The gate is iron bars: he sees through it, and 47 can watch him from the street and go in behind his back when he leaves point 4.
- The whole backyard is a forbidden zone already, starting at the gate: in a suit he is a trespasser at once. [D]
- On the roof: two patrols and the bodyguard near the brothel door, and three more forbidden zones. [D]

So it is no free pass and needs no new guard.

## Sneaking in in the suit [C]
Model: he sees 140 x 90 degrees, 30 m, and not through what blocks sight in the level; 47 sneaks at 1.33 m/s, the guard walks 1.21; every
spot must be out of his view from 3 s before to 3 s after 47 is there, and 2 m away from him. (`tools/scratch/lei_gate/sneak.py`, `route.py`)

| | stock round, 62 s | with 8 s stops at points 2 and 4, 78 s |
|---|---|---|
| in to the ladder, start after he leaves point 4 | 3-8 s, by a detour, only if 47 climbs 1 m/s | 3-17 s, 28 s to the ladder's foot |
| ladder and stairs (0.6 / 1 m/s climbing) | 22 / 17 s | 22 / 17 s |
| in to the kitchen doors / freezer | 3-8 s | 3-17 s; 35 and 41 s / 38 s |
| back out, start at the top of the stairs | never | 20-57 s; 58 s and more, most of it behind cover |

So the switch gives him the two stops (`STOPS` in `rr_lei_gate.py`). Cover: the container near (4700, 3000), the big blocks in the
east, the crates inside the gate. On the roof the patrol by the brothel leaves the roof ladder unseen for about half of his round.
Seen at the gate from the street does no harm (no forbidden zone there). Guards ignore door noise.

## What changes
1. Roadblock: sawhorses, sand, hole and the invisible wall go 30 m east, just behind the backyard's mouth. The road piece with the hole
   swaps with a plain one. The invisible wall gets a second piece for a slit behind the houses. 47 cannot get out, also not with a
   body 40 cm wide. [C]
2. Agent Smith runs west; nothing on his way changes (all object positions compared). Lei Ling runs east after her goodbye: one sawhorse stands 2 m further back, a
   gap of 1.6 m (Smith's is 99 cm), and she is led through it. [C]
3. Gate: both wings become doors like the level's others (action key, both sides, shut themselves, metal door sounds). The right wing
   opens 68 degrees, or it would stand in the crates.
4. Ladder: guide and rungs down to the ground. Works without the cutscene.
5. Lei's ladder cutscene also started from a box right behind the gate, if she was waiting at the ladder: now only when 47 is up there.
6. People's path grid joined at the gate and at the old roadblock, so guards can follow 47 out into the street.

## Faults found in the data
- A: a solid sheet nobody sees (the roof's backdrop, x 3200, from 12 m up) stands between the top of the stairs and the roof ladder.
  Nobody can walk through there, only the cutscene goes over it. Taken out of the collision.
- B: behind the roof's north railing, at its west end and above the stairs the camera is in no room: nothing is drawn. Ten boxes fill it.
- D, E: the slit and the hole, see above.

## Not sure until the game runs
- BackdropBox_01: plain sheets ended the view at x 5826 and across the yard's mouth. They are moved 30 m back / aside; how the street's end looks now is to be seen.
- The stairs over the roof are 70 cm wide between the rails: 47 may be too wide for them.
- Seams in the baked light where the two road pieces changed places.
- Whether an open gate wing is in the way of the goodbye cutscene, which moves the right wing itself.
