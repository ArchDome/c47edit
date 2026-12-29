# C2_1: opening film, 47 comes by boat (owner 2026-12-29) - PLAN, nothing built
Owner: "Lets create one where 47 is approaching the mission by boat, lands at a dock and climbs up a ladder, with that intro dialogue playing."
Today: no film; HitmanStartDialog.sdl plays C2_1/Dialog/Hitman/1/1H (107068 bytes, about 9.6 s) 0.2 s after the start. 47 starts at (211, 30) m on a pier with water on three sides; its north end is
DECIDED by the owner 2026-12-29: 47 comes ALONE, steers the boat himself and ties it up; it stays below the pier.
about 6 m from him, water surface 4.1 m below the quay (WaterTop_01, y -4.1). No boat, no quay ladder in the level's object list; nearest guard more than 40 m away. Map: c2_1-boat-intro.jpg.
## Shots (about 20 s)
1. 0-6 s: dark harbour, cranes against the sky, a small motor boat comes towards us, 47 alone at the tiller, suit, motor sound.
2. 6-12 s: behind his head (barcode), pier growing in front. The line begins here ("Rotterdam harbour"), 9.6 s, so it ends on the ladder.
3. 12-15 s: motor off, the boat touches the wall; he takes the ladder.
4. 15-20 s: from above, his hands and head come over the edge, he stands up, straightens his tie, looks to the crane: camera glides into the game camera, he stands exactly at today's start point.
Boat stays tied up below, empty: 47's way in is a real thing in the level (later maybe a place for the ICA box: notes/ica-box.md, better than "among the containers").
## Parts
- Boat: C1_4 has 47's exit boat with moving parts (Boat_Anim, group HitmanExit_Boat in C1_4_Boat.zip) from the player's own copy; own small boat if it looks wrong in Rotterdam. Same boat both times would fit: his own.
- Ladder + small landing: like C2_2's pier (Ladder6_00, PierPlatform6_00, T1Guide_Stairs_01), about 4 m high; climb clips Climb_Ladder_Start / Climb_Ladder / Climb_Ladder_Off exist. With its guide shape the player can climb it too.
- The film as a sequence like C3_1's; Esc / Space skips to the start point; the line moves from the start script INTO the film (never twice; film skipped = line stops).
- Mission clock and guards start after the film. Saves refused during it. F11 restart: film can be skipped at once.
- Clothes and weapons: whatever he bought must be on him afterwards.
Test: full film, skip at each shot, load and restart, 30 / 60 / 165 fps, the ladder both ways, water death still works beside the boat.
Order: after the hideout week; the same tools as the epilogue's stairs film (ending_film), so do them together.
