# Vanishing blood, late first shot, bloody footprints, bloody outfit (owner, 2026-12-27 00:35, playtest 045)

## 1. Wall blood visible only from the side
Pictures: Feedback 043_C1_3_002830 (from the side: three stains right of the pillar, edges broken into dots) and 044_C1_3_002833 (from the front: the stains are gone, the BULLET HOLE beside one of them is still there).
- Cause (strong, not yet proven in a game): wall_blood.rs puts the stain exactly into the wall's plane (measured: within 0.1 cm), as a plain object. The renderer has no glPolygonOffset at all; bullet holes have a draw mode of their own ("bullethole", graphics-research.md). Equal depth = rounding decides, by angle.
- Our tests looked from one place, close, without c47gfx.
- Cure: (a) use the bullet hole's draw mode if the object or its picture can be given it; else (b) lift the stain 0.4 cm off the surface along its normal. follow() copies the surface's place each frame and moved() compares the two: both must know the lift, and on a turning door the lift turns with it. Floor stains the same. Look at how the blood pool 0x0fdfdb20 avoids it (pools do not vanish).
- Test: one stain, pictures from 12 angles (0 to 80 degrees) x 1.5 / 4 / 10 m, with c47gfx loaded and without; count red pixels against the expected area; old build must be red.

## 2. First shot does not go where the crosshair points
Owner: "there's a little delay where your aimed weapon catches up with where you're actually aiming", in slow motion most of all (the turn of the arm runs in game time, so 10 times longer for the player).
- FirstShotAccurate (shot.rs) only takes the SPREAD away; the direction is still the gun's.
- The cure exists for the cinematic camera: cursor_aim.rs ca_proj bends a new bullet to the point under the cursor (scene ray). Do the same for the normal aiming cameras with the crosshair's point (screen middle; shoulder camera and first person: where the crosshair is really drawn), for 47's own shots only.
- Limits: at most about 35 degrees between barrel and wanted line (more = the gun is not up yet: hold the shot back until it is, do not fire sideways); never through a wall the muzzle stands behind (ray from the muzzle too); spread of the follow-up shots is added after; darts, knives and the sniper scope stay. Own switch.
- Measure first: angle between bullet and crosshair at the first shot after a fast 90 degree turn, at speed 1 and in slow motion, both views.

## 3. Bloody footprints
Anyone (47, guards, civilians, dogs perhaps later) who steps into a blood pool leaves prints: left and right foot in turn, about 12 steps, each fainter. On top of blood-trail (its marks, saves, napkin and guards following a trail). A guard follows prints to their maker or back to the body. 47's own prints lead to 47. Prints of guards do not alarm.

## 4. Bloody outfit
- 47's outfit gets bloody: his own wounds (by body part), later perhaps close kills with a blade and carrying a bleeding body (my idea, ask).
- Seen by a guard = suspicion rises faster, one more reason, shown as little red markers beside the detection icons.
- Another outfit covers what it covers. A wound on a part the new outfit leaves bare (head, neck, hands, by outfit arms) stays visible and stays suspicious. A table per outfit is needed: which parts are bare.
- Wounds are known from marks.rs (blood on people) / the hit zone. Healing or the napkin cleaning a wound: open.
- The outfit he left behind stays bloody: a found bloody outfit alarms (open).
