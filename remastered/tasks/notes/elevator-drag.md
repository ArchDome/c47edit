# Elevator: ride with a dragged body (branch elevator-drag, 2026-12-10)

Plan B of tasks/notes/re-elevator.md. Feature `elevator_body_ride` (mod/features.ini, default **no**), c47menu.ini
`[Elevator] BodyRide=1`. Code: plugins/c47menu/src/elevator.rs (+ one call each in lib.rs / overlay.rs, the refusal
in saves.rs). No engine patches or hooks.

## What it does
- **Cars**: ElevatorHouse objects (vtable 0x0feb0598, +8 car room geom, +0x4c state 0 idle / 2 doors closing / 1
  moving, +0x54 target y) are NOT in the engine's object table, but each one's component record (vtable 0x0febc95c,
  +8 = the house) is. Scan once per 47 / every 3 s while none (C1_4: 5 cars).
- **Keep the drag**: the car 47 stands in (47 -> "Hero" group -> parent = car room) leaves its stop, and his drag ended
  within 1500 ms (game time) before or after that -> vfunc 0x934(body) again, once per ride. Dragged body = the dead
  character whose CRagDoll +0x50 is set (1 while dragged, 0 after MSG_DRAGEND).
- **Carry** (kinematic): at the first moving frame the particles are taken relative to the car; each moving frame they are SET to that pose at the car height (pos fields alike, velocity zero). First tried rg_shift(dy) per frame: stuck at the old stop height in 2 of 4 down rides (a static collider pushed it back up, then the leash ended the drag).
  Going up the pose is set one frame ahead (+dy): with the plain lag the rising floor overlapped it every frame and it
  fell down the shaft in 1 of 2 up rides. A body further than 300 cm from 47 when the car starts is not carried.
  "Re-parenting" was not needed: the ragdoll is world-space particles; its group's parent does not move it
  (probe: group parent LiftA01, car went down 1010 cm, particles stayed).
- **Mid-ride drop**: the engine itself lets go during the ride now and then: 0x0fdf13e0 drops the drag while 47 counts
  as moving (vfunc 0x704 != 0) and a 30x90x30 box at him meets scene geometry (the shaft's landings pass through it).
  The kinematic carry needs no drag, and at the stop 47 takes the body again (elev[7]) unless the player pressed the
  drag key (keys.rs c47menu_keys[0]) during the ride.
- **Saves**: sv_save refuses while any car is in state 1 or 2 (feature on only): "Can't save while the elevator is
  moving" (MSG 18), autosave retries every second like the falling refusal.

## Findings (probes in tools/scratch/elev_*.py, not committed)
- Stock repro (C1_4 Shaft04, body killed in the car, drag, then drop + move-to): 47 rides down 1010 cm, the body's
  particles stay at y 724 (hanging).
- House move-to = 0x0fccb620 (thiscall, target ElevatorTarget geom; used by the tests to press for 47).
- Headless 47 is not offered the car panel's floor entries: the action list near LiftP01 shows only the landing door's
  OpenDoor / CloseDoor (wheel scroll too, doors open or closed). So the tests emulate the press with the engine's two
  calls (hero 0x934(0) = the handler's drop, house 0x0fccb620).
- Teleporting 47 (tc.move) while dragging leaves the body (the drag pulls only while walking); a walk right after a
  teleport lurches ~60 cm in one frame and the drag ends (state 0x200100 -> 0x5). So the ride test kills the body
  inside the car. **Not covered headless: dragging a body in over the car sill.** The notes' leash (200 cm, 0x0fe59660)
  and box test (0x0fdf13e0) may end a drag at the sill in real play - owner to check.
- A body moved into the car with tc.move gets its group re-parented to the car room (LiftA01); one killed on the
  landing stays in C1-4_GuardLobby. A guard whose group was in ROOT went NaN when killed (test pins GuardQ1Ptrl).
- g.shot() once crashed the game while dragging (first probe run); tests take no screenshots.

## Tests
- tools/tests/test_elevator_body_ride.py (private C1_4 copy): ride down to the lowest stop then back up, each:
  arrives with 47, still dragged, carried > 50 frames, stays on the floor after letting go. --stock = FAIL.
- tools/tests/test_elevator_no_save.py (real route, RUN_ALONE): F5 at rest saves, mid-ride refused (msg 18, no file),
  after arrival saves. --stock = FAIL.
- test_signatures: hero 0x934 + TLO 0x240 lines for elevator.rs.

## Results (2026-12-10, branch elevator-drag)
- test_elevator_body_ride: 4 / 4 PASS (down 1010 cm and back up 1000 cm; body arrives within ~20 cm of 47's floor
  height, still dragged, stays after letting go). --stock FAIL as expected (body left at y 721).
- test_elevator_no_save: 2 / 2 PASS (rest F5 saves, riding F5 -> msg 18 no file, arrived F5 saves). --stock FAIL.
- Earlier iterations: per-frame rg_shift(dy) failed 3 of 4 (stuck at the stop / fell through going up); a fixed
  arrival pose without the 5 cm lift fell through once after an up ride.

## Open / risks
- Over-the-sill drag (above). Bodies dropped in the car long before the press still hang (only the dragged / just-
  dropped body rides). NPC riders (C5_1 CIA agent) are not carried by us (they ride as room children already).
- Saves never stored car positions: a save AFTER a ride reloads the car at its level-start stop (pre-existing).
- One game crash during the ride test's SETUP (teleporting the guard into the car, before any ride; read error 299),
  not seen again in 8 runs with C47_CRASHLOG=1. The test now restarts on setup flakes (guard in ROOT, 47 through
  the floor at the start - 2 of ~16 runs), never after a feature check.
- Once (old build) 47 himself did not ride for the first ~4 s of an up ride (stayed at the bottom, then snapped into
  the car): engine room/gate behaviour after a teleport, not seen since.
- Only C1_4 Shaft04 was tested; C0_1, C1_1, C3_1, C5_1, C5_2 untested.

# Plan A: a knife thrown out of a car (feature elevator_knife_exit, 2026-12-10)
## Cause (probe tools/scratch/elev_knife_probe.py, not in the repo)
- Not the car's invisible doors and not the room boundary. 47's drop 0x0fd9e2a0 re-parents the item into his room
  (0x0fd9e516: hero vfunc 0x10c(0) -> room vfunc 0x43c(item, 0, 0)) and then, when hero vfunc 0x704 != 0 (true in a
  car: his room can move), only lays the item flat on the floor under the drop point (scene vfunc 0x3c0, 300 cm
  down) and RETURNS before the rigid-body path (0x248 QRigidBody, events 1 / 2, Activate, SetSndInfo). So no body,
  throw_any's drop hook never fires (dbg[46] +0), fly_frame sends no SetVelocity: the knife lies at 47's feet.
- Probe variants, all with the body woken by us: knife left in the car room -> it flies out of the door and the engine
  moves it into the landing room itself (rests in C1-4_GuardLobby); re-parented to the shaft group -> same; re-
  parented to the lobby by hand -> frozen in the air at the launch point. Woken while still lying on the car floor
  and re-parented to the shaft group -> fell through the car floor down the shaft (so: start it at the launch point).
## Fix (elevator.rs el_knife_out, called from throw_any fly_frame)
- The first frame the thrown item is out of his hand and no body was woken for it: if its parent is a car room
  (house found through its component record, as scan_cars), the car is at rest (state 0) and the throw's planned spot
  is more than 160 cm from the car's middle (room vfunc 0x190), set the item back at the launch point (0x160) and wake
  its body as the drop's other path does; fly_frame sends the SetVelocity on the NEXT frame (sent the same frame it
  was lost: the knife only crept 50 cm). Once per throw. Throws at the car's walls stay stock (lie in the car, ride).
- ini [Elevator] KnifeExit (features.ini elevator_knife_exit, default no; needs throw_any). Counters c47menu_elev[8]
  sent out, [9] left stock, [10] last spot distance squared.
## Test
- tools/tests/test_elevator_knife_exit.py (private C1_4 copy): back-wall throw stays in the car; door throw rests
  past the door line > 150 cm from the car's middle on the landing floor, not in the car room; car sent down 1010 cm:
  the door knife stays, the wall knife rides down. --stock (KnifeExit=0) = FAIL.
- test_signatures: Item 0x4a0, Item 0x248, ZROOM 0x190 lines.
## Open / risks
- Only C1_4 Shaft04 (door facing -x) tested. A throw out of the door that hits the landing door frame and bounces back
  in leaves an awake knife in the car room (not seen; the stock path never wakes one there).
- A knife thrown while the car is moving / closing stays stock (lies in the car).

# Over the sill (playtest 022 owner: "an invisible barrier stops bodies from being dragged into elevators")
## Cause (probe tools/scratch/elev_sill_probe.py, not in the repo; C1_4 Shaft04, 47 placed on the landing at
## (-5120, 1800) by testcopy.place_hero - no teleport, so the walk does not lurch - walking BACKWARDS into the car)
1. The drag ends the frame 47's room becomes the car room (LiftA01): hero vfunc 0x820 = 0x0fdf13e0, a 30x90x30 box
   test at him (scene vfunc 0x468) that lets go (0x934(0)) when it meets geometry and vfunc 0x704 != 0 (his room can
   move = any car). Same function as the mid-ride drops. It does nothing but drop the drag.
2. With it skipped (its je at 0x0fdf147b -> jmp), the drag survives but the body's particles never pass x -5011,
   the landing's gate (Gate12 at x -5005, lobby <-> shaft room); 47 walks on, and the 200 cm leash drops it.
   Moving the body's group into the car room alone did not let the particles through. A knife's rigid body crosses
   the same line. Not found: what in the particle system stops them (left for later RE; not needed for the fix).
## Fix (elevator.rs, feature elevator_body_ride)
- box_switch: while the feature is on, 0x0fdf147b `je` (0x74) -> `jmp` (0xeb); put back when it is switched off.
- sill(): 47 dragging, standing in a car room at rest, the body's group not in that room and its middle more than
  165 cm behind him: once per drag every particle moves towards him by the body's length along that line + 20 cm (its
  front sat on the line, so its back lands just past it), to his floor + 5 cm, at rest; its group goes into the car
  room (room vfunc 0x43c). It is a visible ~1.5 m snap of the body at the door.
## Test
- tools/tests/test_elevator_sill.py: walk in backwards 5 s; 47 still drags in the car, lifted once, group in the car
  room, all particles past the door line and within 160 cm of the car's middle; then the ride down (ride() of
  test_elevator_body_ride). --stock FAIL. test_signatures: ZROOM 0x43c line.
## For the owner (next playtest)
- Drag a body backwards into a car (C1_4 basement lifts, C3_1 hotel, C5_x): the body should jump over the door line
  once (a short snap) and stay dragged; walking forwards into the car (pushing) was not tested headless.
- Check the snap looks acceptable and the body does not end up inside a car wall on other cars (only Shaft04 tested).
