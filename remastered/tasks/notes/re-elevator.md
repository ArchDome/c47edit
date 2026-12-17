# Elevators: why knife throws and body drags fail there (RE, 2026-12-10)

Owner: "the game doesn't let me throw a knife out of an elevator or drag a body into an elevator (OG either)".

## How C47 elevators work (HitmanDlc, source Z:\Hitman\Bkgnd\Source\elevator.cpp)
- The car is a **ZROOM** (`.../C1-4_Elevator/LiftA01`) carrying the extension `ZGEOM_ElevatorHouse`
  (props `float Speed=1; long ShortDistance=40; ZGEOMREFTAB Doors; MSG ReqMoveTo=ElevMoveTo; MSG ReqStop=ElevStop`
  + sounds). Children of that room: `ElevatorPanel` (LiftP01), the car mesh, `StaticCam_01` (ZCAMERA_StaticActivationCamera)
  + `StaticCam_01_Box` (ZGEOM_CheckInside), `InsideBound_01` (ZBOUND), `DDoor_Invisible_00` (ZGROUP_SlidingDoor, its
  two panels Shot=0 = invisible, bullets pass). Landings: `ZGEOM_ElevatorButton` (call buttons), `ZGEOM_ElevatorTarget`
  (LevDef_* stops), `ZGEOM_ElevatorIndicator`.
- Movement (0x0fccb1a0, state machine at house+0x4c): state 2 asks every door in `Doors` GetStatus and waits until all
  are closed (3); state 1 moves the house's OWN geom: get position (geom vfunc 0x178), step towards the target
  (speed from Speed and frame time, slow inside ShortDistance), set position (vfunc 0x14c). So only what is
  **parented to the car room** rides along.
- Messages registered in the house (0x0fccaca0): MSG_ADDOBSERVER / MSG_REMOVEOBSERVER (observer list at +0x30),
  MSG_ELEVATOR_LOCATION, MSG_ELEVATOR_MOVING, MSG_CANMOVE (answers "fcmpersecond" = Speed x const; asked by actors
  via their parent, 0x0fd9e1e0). Track-link objects (NPC AI) register MSG_ELEVATOR_LOCATION at tlo+0x8b1 (0x0fdf2360).
- Probe (headless, C1_4 Shaft04 car, 47 placed inside with testcopy.place_hero): 47's chain is
  hero -> `Hero` group -> **`LiftA01`** (car room) -> `C1-4_Elevator` -> shaft room. hero+0x8e8 is WORLD (matched the
  placement). So actors change room (and parent) through the ZGATE portal system and ride as the room's children.

Levels with elevators (ElevatorHouse in the level data): C0_1, C1_1 (service lift), C1_4 (4 basement shafts:
Elevator01..04 sub-zips, mansion), C3_1 (hotel), C5_1, C5_2 (sanitarium; the CIA agent rides one).

## Body drag: the engine's block (two parts)
1. **Pressing the elevator button drops the body.** 47's action handler 0x0fddeec0: while hero byte +0x3038 is set,
   any of MSG_PUSHBUTTON (hero[0xbe], registered 0x0fd...184716 area in ZIK.cpp), MSG_DROPITEM, MSG_USEITEM,
   MSG_CANPICKUPITEM, MSG_PICKUPITEM, MSG_RELOADWEAPON -> hero vfunc 0x8c8() then **vfunc 0x934(0)** = the drag toggle
   0x0fddec70 (clears state 0x600000, MSG_DRAGEND to the body). Using the panel / call button is a PushButton.
2. **The body never belongs to the car.** A ragdoll is a particle system (Engine\Dynamics\particle.cpp handler
   0x0fe56ee0: MSG_DRAGSTART sets +0x50 dragged, MSG_DRAGEND starts 1000 frames of settling). Its group's parent
   never changes while dragged (HEADLESS.md: the ragdoll root [geom+8] does not follow the body), so it is not
   re-parented into LiftA01 and the house's set-position does not move it. The car leaves; the body stays (a
   settled body, +0x43, hangs in the air; a simulating one falls down the shaft or is shoved by the floor).
   Also the leash: 0x0fe59660 ends the drag (hero 0x934(0)) when 47's LHand is more than sqrt(40000) = 200 cm from
   the dragged particle (constant 0x0fec9340, double 40000) - a body snagged on the car sill / door breaks it.
   Further drag-ends: 0x0fdf13e0 (a 30x90x30 box test in 47's room via scene vfunc 0x468 while moving), 0x0fdf0c60
   (state bits 0x1800119; "DropBody" key), 0x0fde6f70.
   Not tested in a headless repro (needs a killed NPC in front of a car); the above is from the decompile.

## Knife throw (ours, throw_any.rs): not refused - the knife does not leave the car
Probe (same run, [Throw] Enabled, knife in hand, G held 1.5 s; doors of the resting car open, shaft wall 140 cm out):
- every throw was accepted (dbg[1] +1, dbg[2] refused +0, dbg[48] 0). Camera pitch read 0 (c47menu_fpview not fed by
  the elevator's static camera), elevation 12 deg = LiftDeg; so the camera is NOT the cause here.
- towards the side walls: trace hit a wall at 40-55 cm, as it should.
- towards the open door (-x): our trace planned a landing 275 cm out (x -5140, past the door line at -5000), but the
  knife came to rest INSIDE the car (car-local (2, -1, -48)), i.e. it never crossed the doorway.
- the dropped knife is a child of `LiftA01` (MSG_DROPITEM re-parents to hero vfunc 0x10c(0) = 47's room, 0x0fd9e516).
Most likely causes (not yet split by a probe): the invisible car doors / InsideBound_01 collide with rigid bodies but
not with our trace ray (mask 2; their panels are Shot=0), or a rigid body cannot leave its parent room (no portal
crossing for items). Either way the block is the engine's physics/room model; our code only lacks a check for it.
Side risk of ours: a knife that does get out stays parented to the car room, so it moves with the car later.

## Fix plan (sizes)
A. Knife (S-M, throw_any.rs only): after the drop, if the item's parent is a room with ZGEOM_ElevatorHouse (or simply
   != the landing spot's room), re-parent it to the room at the spot (the same group vfunc 0x43c(item,0,0) the drop
   uses, called on the target room) before waking the rigid body / in fly_frame; first confirm with a probe which
   of the two causes it is (throw with the car's DDoor_Invisible group opened/hidden). Test: C1_4 Shaft04, throw out
   of the door, knife rests > 150 cm from the car; car then moves, knife stays. ~60-100 lines + 1 test.
B. Drag into the car (M-L, c47menu new module + c47turn): (1) while dragging, let a PushButton through without
   letting go: patch the 0xbe compare in 0x0fddeec0 (skip MSG_PUSHBUTTON only while the elevator panel is the
   target), or press the button for him and re-grab (DRAGSTART again) after; (2) carry the body: while the car
   moves (house state +0x4c == 1, or MSG_ELEVATOR_MOVING), each frame add the car's position delta to every
   particle of a dead body whose position is inside the car's InsideBound, and wake it (clear +0x43) so it does not
   hang; at the stop let it settle. Needs the particle array layout (CPS +0xf, count +0x28, re-h2-ragdoll.md).
   ~200 lines + 2 tests (body rides up; body left outside stays).
Risks: body jitter / falling through the moving floor (move particles BEFORE the house moves the floor, same frame);
saves: a body saved mid-ride is restored at its world spot but the car at its stop -> refuse saving while a car
moves (saves-refuse-edge-cases rule) - S; guards' body-found checks use room membership, a body in the car stays
"in" the corridor room (cosmetic). Knife: a knife left parented to a car moves with it (fixed by the re-parent).
Probe script: tools/scratch/elev_probe.py (not in the repo); screenshots tools/test-results/elev_probe_*.png.
