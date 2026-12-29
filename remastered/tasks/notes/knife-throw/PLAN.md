# Knife throw, new (owner 2026-12-29) - PLAN; only the flight numbers and the drawing exist
Owner: snappy; try an overhand throw; a skillful system; the knife has weight and flies in a realistic, predictable way; aiming easy; movement stays fluid.
## Why today's throw feels slow (read in throw_any.rs, not measured again)
0.2 s wait (tap or hold?) + up to 0.6 s more for full power + 0.40-0.43 s until the stock DROP lets go of the knife + 12 m/s at most, gravity 1620.
About 1.7 s to a guard 6 m away. The move is the first frames of the STAB, slowed to a quarter; power by holding = every throw flies differently;
it leaves along 47's body, not the camera's aim point; full power reaches 7 m on the level.
## New
- Input: right mouse = aim with the knife (the aim camera we have), left mouse = throw. Left mouse alone stays the stab. G: tap = drop, hold = other items
  as today. Pad: left trigger aims, right trigger throws. No charging. Throw again as soon as the next knife is in hand.
- Move: overhand, own clip on the upper-body bones only (as RR_Stab_UB), so 47 walks and runs on. Aim = hand up behind the ear; click = arm over, the
  knife leaves 0.15 s later; 0.25 s follow-through that any other action may cut. Own keys, nothing from another game.
- Flight: always 20 m/s, gravity 981, no drag, from the hand to the camera's aim point; sighted at 8 m (5.7 deg up). flight.py has it.
  +20 cm at 4 m, 0 at 8 m, -59 cm at 12 m, -1.3 m at 15 m. 47's own walking speed is not added (predictable). Same path at 30, 60, 165 fps:
  position from the TIME since release, never from frames.
- Look: the real knife model, visibly spinning, always blade first when it hits.
- Hits as today: head / torso kills, arm / leg hurts. In a wall: sticks (wood, plaster) or clatters off; can be picked up again.
- Help: Mom and Easy a small dot where it will land while aiming; Normal and Professional only the crosshair.
## How
New file knife_throw.rs with its own switch (knife_overhand). throw_any.rs is unlocked since 2026-12-29 (owner): share its hit test, sticking and
noise instead of copying them; every other item keeps the old throw.
1 The knife must leave without the 0.43 s drop. Find out which way works: own flying picture of the knife moved by us each frame, real item placed at
  the end; or the stock drop function called directly. This is the one real unknown.
2 pure flight file + units (the numbers above; 30 / 60 / 165 fps equal). 3 clip, looked at from the side and behind. 4 aim, click, pad. 5 hits, sticking.
Done when: click to release <= 0.18 s; dummies at 4, 8, 12 m hit where the numbers say; thrown while walking and running without a stop; a load in mid
flight is clean; seen in a film. Off by default.
## Style: inspired by Blood Money's overhand throw (owner 2026-12-29)
Read in its program (bm-throw.md), not seen: a separate raise for knives, held while the button is down; one release forward and a second one downwards when
the camera looks steeply down; upper body only, legs walk on; the knife leaves part-way through the release, not at its end.
Take over: raise and hold, two releases (level, down), legs free. Leave out: more power by holding.
OUR OWN KEYS: its clips are not converted, copied or traced frame by frame. Watch the move in gameplay videos for posture, weight and rhythm, write down in
words what makes it look good, then build ours: hip and shoulder turn first, elbow leads, wrist last, the arm swings through past the knee side.
Show the owner ours alone, from the side and from behind.
