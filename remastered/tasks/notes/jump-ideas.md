# Jump ideas (owner, 2026-12-25 ~02:00) - write-up only, nothing built, not for 043

Owner: tease the jump in the level design; keep horizontal speed in the air ("he can only fall straight down"); stretch:
after a certain drop 47 ragdolls / flails. Garden route: garden-route/PLAN.md.

## Order (do the inertia first: rock and ledge gaps depend on how far 47 jumps)
1. Air speed. Hero update 0x0fde9c60 (gravity, landing), move-and-slide vfunc 0x830 = 0x0fde5920 (npc-collision.md). Now:
   2.34 m up, 1.1-2 m forward running (jump-key.md). Idea: remember the ground velocity at take-off / leaving a ledge, feed
   it through the engine's own move-and-slide while state 0x2000. Check walls, slopes, stairs, saves mid-air, 30-300 fps.
2. C1_1 fire escape. 3. C1_4 garden route. 4. Falling.

## C1_1 (cm, playtest 042's level zip)
- Lift roofs: north (-340, 5573), west (-3760, 2160), east (3640, 1860). NONE has a fire escape.
- Fire escapes: FireStairs_01 (660..805, -1970..-1690) and _02 (-340..-195, -3770..-3490), both on south-road buildings
  WITHOUT a lift. So one must be copied to a lift building (same Build01 kit). Two LOD groups each.
- Roof y 1900, parapet top 2000 (1 m), landing top y 1885, 1.4 m wide, 3 m flights, ladder ends y 260.
- Not checked: whether the stairs are solid and walkable for 47, NoWalk / Edge boxes at the parapet.
- Lift ambush: the Blue negotiator's alarm already wakes the helicopter (HelicopterController; walkthrough-c1_1.md). The
  same alarm could send 2-3 guards to the foot of the lift 47 used. Needs a cue (radio line) so it feels fair.

## Falling
Engine: a drop over 5 m kills on touch-down (unless _DisableFallDie_). Flail in the air when the drop will be deadly,
ragdoll on impact. Not checked: whether 47 himself can ragdoll as guards do. No get-up from a ragdoll exists, so survivable falls
keep the landing clip.

## Other spots by object names only (not looked at in game)
C1_3 fire stairs on many buildings; C1_4 backyard / rooftop fire stairs; C2_1 crates, cranes, train wagons; C2_2 deck cargo and
catwalks; C3_1 hotel balconies (about 85 balcony objects); C4 rivers' rocks, C4_3 camp towers.
