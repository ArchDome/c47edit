# 47 holds the blowpipe wrong (owner, playtest 045 screenshot 045_C4_2_014140.png, 2026-12-29) - measured, nothing built
Seen from above: the pipe is only in his right hand and runs off to the left; the left hand is closed on air beside it.
Why (level data + poses, computed, no game): the pipe has no pose of its own. Hands 2 = the rifle poses (UB_Hold_Rifle, UB_Aim_Rifle) made for a barrel about 7.7 cm above
the right hand's axis (AK103). The pipe lies at 0.5 cm, so it runs under the left hand: palm to pipe about 3 cm carrying, 6 cm aiming. And 42 of its 155 cm stick out BEHIND the
right hand: aiming, the mouthpiece goes past his head on the right, about 11 cm from the middle, instead of ending at his mouth. The original's low-poly pipe lies the same way: a fault of the 2000 game, the
natives have the same item (so they should gain too: look).
Cure: 1 own poses from our own keys, made as tools/anm_axe.py does (its left_on_handle puts the left palm on the handle):
  RR_Pipe_Hold carry: slanting across the chest, both hands round it. RR_Pipe_Aim: mouthpiece at the mouth, right hand close behind it, left about 30 cm further, pipe along the look.
2 slide the mesh in its group so the right hand is about 10 cm from the mouthpiece (muzzle PosBox moves with it: the dart must still leave the tip).
Check: palms within 2 cm of the pipe, mouthpiece within 4 cm of the mouth looking up, level and down; pictures side / front / above; dart hits where aimed; natives; first person.
