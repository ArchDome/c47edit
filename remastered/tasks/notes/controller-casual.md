# Controller for the most casual player (owner, 2026-12-27 03:25)
Owner: "Let's consider the most casual player. With a controller I think the default should be the camera is unlocked but if the right stick isn't being used then
the camera will follow 47s back and turn smoothly with character movement. Aiming in and even "hip fire" should have auto aim and bullet magnetism on easy difficulty."

## Today (read in the code, next-046)
- pad_game.rs: right stick -> mouse accumulators, RT fires, LT = Sneak (there is NO aim button on the pad). View held 0.4 s = unlocked camera on / off.
- c47turn camera.rs: unlocked = its own world heading CH; the left stick already walks him relative to the camera. Nothing ever brings the camera back behind him.
- cursor_aim.rs ca_proj: a proven place where a bullet of 47's gets another direction on its first step (muzzle -> a point). aim-lock 12bdb816: the aiming camera.
- shot.rs: first shot exact, later shots spread. No aim help of any kind.

## 1. Camera (all difficulties, only while the pad was the last device; mouse and keyboard stay as they are)
- Pad used in a mission = unlocked camera; back to the player's own mode when mouse / keyboard take over. An option row "Controller camera: Free, follows 47 / As with the mouse".
- The right stick always wins, at once. Let go of it and he walks: after 0.8 s the camera swings behind his back.
- Smooth: the turn speed rises from 0 over about 0.5 s, at most about 100 deg/s running, 60 walking, 40 sneaking, ends softly (no overshoot).
- Walking TOWARDS the camera (more than about 135 deg round): do not swing, or S would become an endless circle. Sideways: gently, so a held left stick makes a wide curve.
- Standing: never moves by itself. A look he chose stays until he walks.
- The up / down tilt eases to level the same way, slower.
- Off while aiming, in first person, scope, strangling, dragging, ladders, dialogue, laptop map, peek at a corner.
- Everything in real time per second, not per frame (slow motion must not make it crawl or race).

## 2. Aim button
LT = aim (aiming camera B of aim-lock, back snap), RT = fire, as in nearly every game since. Sneak moves from LT to a click on the left stick (toggle). Players who changed their
buttons keep theirs. The options page and the hints show the new ones.

## 3. Aim help (pad only)
| | Mom | Easy | Normal | Professional |
|---|---|---|---|---|
| LT snaps to the nearest target near the middle | 12 deg | 10 deg | off | off |
| The stick slows down over a target | 50 % | 45 % | 25 % | off |
| The aim stays with a walking target | yes | yes | off | off |
| Bullet magnetism, aiming | 4 deg | 3 deg | off | off |
| Bullet magnetism, from the hip | 7 deg | 6 deg | off | off |
(The owner asked for Easy. Mom a little more, Normal only the slow-down: my reading, first numbers, tune by playing.) An option "Aim help: by difficulty / off".
Rules:
- WHO it may choose: people who are a danger first (weapon out, attacking), then the mission's target. NEVER an innocent, nor a guard who has noticed nothing, unless
  the crosshair is really on them: help must not cost Silent Assassin.
- Snap and magnetism go to the CHEST; the head only when the aim is already at head height. Headshots stay his own work - second wind needs them: there the head counts when he is
  within 2 deg on Easy and Mom.
- Never through walls or glass that stops the shot: a clear line from the muzzle (the ray ca_pick uses). Not beyond the weapon's useful range, not with the scope.
- The bullet bends at the muzzle only, never in flight. Spread is taken away only when the magnetism has taken a target.
- The crosshair turns red over a danger while help is on.
- first-shot (076f36ed) corrects a first shot too: one place decides a bullet's direction, in the order cursor aim, magnetism, first shot, stock.

## Order and proof
A camera (c47turn + pad_game), B aim button, C magnetism (a pure module for the choice with unit tests), D stick slow-down and snap.
Played with the fake pad (c47menu_fake_pad / fake_pad2): walk a square with the right stick untouched = the camera ends behind him, no jump over 3 deg a frame; walk towards the
camera = it stays; stick during the swing = it obeys at once; on Easy a shot 5 deg beside a guard from the hip hits, on Professional it misses; an innocent beside
the guard is never hit; a wall between = no help; mouse = never any help. A clip for the owner. He judges the feel with a real controller.
Switches: pad_follow_cam, pad_aim_button, pad_aim_help, off until played.
