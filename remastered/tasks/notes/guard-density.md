# Guard density per mission and difficulty (owner, 2026-12-26, about 22:20)
"Let's start considering guard density per every mission difficulty. So, for example, I think that in the jungle, there should be a lot more guards just on patrol, out and about. And same thing with
C2_2. I mean 1. There could be just a lot more guards outside and inside the warehouse."
Read as: C4_1 to C4_3 many more patrols; C2_2 more too; "I mean 1" = C2_1: more guards outside and inside the warehouse. All of it by difficulty.

## What stands there now (counted in the stock level files, tools/scratch/guard_count.py; people with a script)
| Level | People | Of these armed men who walk rounds / stand | Remark |
|---|---|---|---|
| C2_1 | 24 | 3 / 12 + 6 dogs | very empty; the map is 300 x 300 m |
| C2_2 | 74 | 22 / 26 + 8 snipers + 9 dogs | already full, big ship and harbour |
| C4_1 | 81 | 12 / about 54 (40 of them in pairs that chat) | few walk, many stand |
| C4_2 | 26 | 2 or 3 / about 6 | nearly empty |
| C4_3 | 97 | 36 / about 60 | full |
| C1_4 | 109 | the fullest level: so the engine carries about 110 people | upper mark for now |
(roles taken from script names, not watched in the game)

## Two steps
1. **No new men: let standing men walk.** C4_1: some of the 20 chatting pairs become two-man patrols. Method known (rr_mansion_patrols.py). No change to ids, saves or speed.
2. **New men.** A whole guard has never been added to a level by us. To prove first with ONE man in C4_2: c47spk.clone_subtree on a patrol guard + own GuardPointList; does he walk, see, fight, die, drop his gun, get dragged, count in
   the rating, survive save / load; what do old saves of the level do (object ids shift)? Then 10, then the frame rate on the laptop (C4_1 was the slow level: perf-c4-1.md).

## Rules for the numbers
- Easy = today's men. Normal = about a third more on patrol. Professional = about double the patrols, some in twos. Same men, same rounds on every try: what he learns stays true (the one-life mode mixes them).
- A level holds the men of Professional; at the start those above the chosen difficulty are taken out before 47 can see it (find the engine's own way: hide + no AI, or remove).
- **More men must not close the quiet way.** Each new round has a gap 47 can read; the suit-only plans (C2_1, C2_2, C4_x) are computed again with them, on Professional too.
- They walk where he goes (trails, fords, the yard between the halls), not beside empty hills. Never within 40 m of the start. Hearing: a shot must not bring all of them; cap on helpers.
- C2_1: a round outside round each hall, two men inside the hall of the deal, one pair between the halls; the men stand at all three halls or only the real one? (today the dogs give the real one away: keep that clue or not).
- Every gun on a man is also a gun and ammunition for 47, and for the money rule more bodies to pay for: run economy_model again.
- Switch `guard_density`, off by default until he has seen it.
