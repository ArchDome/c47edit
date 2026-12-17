# Lean / peek (re-weapons session, 2026-12-02)

Static RE of the local decompile (HitmanDlc at its preferred base 0x0fcc0000); nothing checked in game yet.

## The game already has a lean (verified in code)

- **Actions**: `LeanOutLeft` / `LeanOutRight` (strings 0x0fee2260 / 0x0fee2250) and `LeanOutLeftShoot` /
  `LeanOutRightShoot` (0x0fef0084 / 0x0fef0070), read with the input system's "action down" (SysInterface +0x37b1,
  vfunc 0x24(name, 0)) like every other key.
- **Bound out of the box**: stock GOG `Hitman.cfg` = Q (scan 16) / E (18); the mod's `mod/setup/Hitman.cfg` = Z (44) /
  C (46) and numpad 7 (71) / 9 (73). The keyboard needs no new keys. In the mod's set-up Q / E are taken
  (EmptyHands / DoAction), so lean stays on Z / C.
- **Hero input** 0xfdf0c60 (hero vtable 0xfec9eb4): only while `hero+0x8a1` (controls free; cleared by the
  MSG_CUILOCK lock counter `+0x8a6`, 0xfddb690 / 0xfddb730) and not `+0x3034 & 0x200`:
  - LeanOutLeft sets state bit `0x800000` and LeanOutRight sets `0x1000000` in hero `+0x3034` (= dword 0xc0d; the previous
    frame's copy is at `+0x3030`). The time the lean started is at `+0x7a4` (dword 0x1e9), taken from SysInterface `+0x37c5`.
  - LeanOut*Shoot sets `0x4000000`; with a lean held it becomes `0x2800000` / `0x3000000` (lean + shoot).
  - A ladder (`0x400`) clears the lean bits (mask 0xfe7fff87). With no lean bit set, `0x4000000` is cleared too.
- **Animations** (hero ctor around decompile line 226027, vfunc 0x690 = anim by name): `Lean_Forward` +0x21f1,
  `Lean_Backward` +0x2295, `LeanOut_L_` +0x2339, `LeanOut_R_` +0x23dd, `LeanOut_L_Shoot` +0x2481,
  `LeanOut_R_Shoot` +0x2525.
- **Double tap = step out of cover**: EngineData (action table at 0x0ff93308: LeanOutLeft -> LeanOutLeftShoot,
  LeanOutRight -> LeanOutRightShoot, FireWeapon -> Select) gives every `*Shoot` action the SAME keys as its lean action,
  flagged DoubleTap (the Hitman.cfg reader / writer also knows `<Mapping Action=".." DoubleTap="1">`; action entry byte +0x90,
  runtime state +0x95 / +0x99). Tap the lean key, then press it again and hold: the hero sets 0x4000000 and, with the
  lean bit, 0x2800000 (left) / 0x3000000 (right), and plays LeanOut_L_Shoot / LeanOut_R_Shoot. The animation clock in
  0xfde1fa0 starts from `+0x7a4` with a phase offset (constant 0x0feca880), so 47 steps out and raises the gun.
  **Timing window: not found statically.** The DoubleTap evaluation isn't in the decompiled modules' reads of +0x95, so it
  is probably in the input class behind SysInterface +0x37b1. Measure it: test_lean.py uses a 0.1 s gap; scan
  0.1-0.5 s if that fails. The controller goes through the same path: each D-pad press posts a key down and up
  (lean_action), so a D-pad double tap is a key double tap.
  For training tips: "tap the lean key twice (and hold) to step out of cover and aim; once (hold) to peek".
- **Camera**: the MouseConCam update 0xfce6f20 (and the variant 0xfcea780) reads the same actions. It eases its side
  offset `+0x5d` towards -100 / +100 cm (60 cm when `+0x92` is set), with the timer at `+0x75`, and lets it decay back
  to 0 on release. The variant uses `+0x12e` / `+0x136`.
- **First person (c47menu)**: `fp_anchor` re-places the eye's x/z on 47 every frame, which throws away that side
  slide. The FIXES "shooting through walls" note is about the third-person/stock lean: the camera slides 1 m sideways.

## Plan

1. **Stage 1 (done, compile-only)**: feature `lean`, default **off** (`[Menu] Lean=0`), in
   `plugins/c47menu/src/lean.rs`.
   - **First-person eye**: in the camera hook (`first_person.rs` fp_clamp, after fp_anchor, before the wall ray),
     while the hero's lean bit is set, the eye moves `LeanSide` (30) cm along the view's right row and `LeanDrop` (6)
     cm down. The view rolls `LeanRoll` (8) degrees round its forward row, eased over `LeanMs` (180, smoothstep).
     The existing wall ray (from over 47 to the eye, plus a margin) pulls the eye back at a wall, so you can't lean
     through one.
   - **Actions** `Lean_Left` / `Lean_Right` (`lean_action(i, down)`, `lean_action_named(b"Lean_Left", down)`,
     `lean_release()`): they hold or release the player's own LeanOutLeft / LeanOutRight key, the first key in
     Hitman.cfg, posted with `PAD_TAG` to the window, so the game's lean, animation and camera all run. Only state
     changes post anything.
   - **Exports**: `c47menu_lean(dir)` (-1 / +1 / 0 = left / right / release, anything else reads). It returns held
     bits, the hero's lean bits, on, posts and the current lean.
   - **Test**: `tools/tests/test_lean.py`. NOT RUN yet (no games on the PC during this task).
   - **For the controller branch**:
     - In `pad_game.rs`, D-pad left (0x4) / right (0x8) are quick keys 1 / 5 today. Rebind them to
       `lean_action(0|1, held)` on each press/release edge, and call `lean_release()` in `padg_release`.
     - Mind that `[Menu] Lean=0` makes these calls no-ops (they return false). Keep the quick keys reachable some other way.
2. **Stage 2 (done, compile-only): no leaning into walls = no gun through walls, ported from Hitman 2.**
   - **How Hitman 2 does it** (the Steam hitman2.exe is packed; read from the existing memory dump
     `other ioi games/_dumps/hitman2_mem.bin` -> `tools/re/pe_unmap.py` -> `_dumps/h2/hitman2.exe` -> Ghidra,
     `J:\Tools\ghidra_projects\decomp\hitman2.exe.c`; addresses are hitman2.exe's, image base 0x400000):
     - The hero's "may I enter this state" check 0x528a60, for the lean states (state bits 0x2000 / 0x4000 at
       owner +0x440), calls 0x529770. That function casts a scene ray (scene vfunc 0x2c4, mask 0x200002) from 47's
       position 75 cm along row 2 of his matrix (+75 for one bit, -75 for the other).
     - A hit refuses the lean (+0x368 = blocked, returns 0). If the ray is clear, +0x1204 = 1 / 2 records the side.
       So 47 only leans into open space, past a corner and never into the wall beside him. The gun he leans out with
       (LeanOut_*_Shoot) therefore never starts inside or behind a wall. The check runs on entry only.
     - The camera adds a 10x10 cm box sweep from 47 to itself (0x4c65b0: 0x5ca4b0 / 0x5ca570 / 0x5ca7f0), so the
       lean slide stops at walls. Ours is stage 1b's wall ray.
     - Not the shot: H2's bullet (zshotobj.cpp, step 0x485720) still flies from the muzzle (weapon +0xab =
       PosBox_MuzzleExit, set up at 0x4747e0). The double-tap table is the same as C47's (0x531750).
   - **Port** (`lean.rs` lean_wall_hook / lean_gate, `[Menu] LeanWallCheck=1`, `LeanWallDist=75`,
     `LeanWallHeight=120`; with Lean=1 only):
     - The hero input handler's two key reads, LeanOutLeft at 0xfdf0ddd and LeanOutRight at 0xfdf0e3a (each
       `push 0 ; push name ; call [eax+0x24]`, 10 bytes; the name pointer is compared rebased), become `call stub`.
       The stub makes the original call; when the key is down, it asks `lean_gate(hero, side)`.
     - lean_gate allows the lean if 47 already leaned that way last frame (`+0x3030`). Otherwise it casts a ray from
       LeanWallHeight cm over his feet (hero +0x8e8 / +0x8ec / +0x8f0), LeanWallDist cm to that side. A hit makes the
       key read as up: no lean bit, animation or camera slide, and no step-out (LeanOut*Shoot needs the lean bit).
     - The side axis is the row of 47's matrix (+0x8c4, 3x3) that lies along the camera's right row, signed by it.
       The camera hook stores that row every frame. With no camera row in the last 0.5 s the lean is allowed (stock).
     - The keyboard and the controller's Lean_Left / Lean_Right go through the same reads.
     - Export `c47menu_lean_wall(cm)`: cm > 0 sets LeanWallDist live. It returns refusals | gate reads << 16.
   - Not done: a check of the shot itself (C47's shot 0xfdb0220 starts the projectile at the gun, vfunc 0x150 at
     0xfdb0611, launch 0xfdb080a; shot.rs hooks 0xfdb07fc). With the H2 rule it shouldn't be needed. If playtests still
     show shots through walls (e.g. 47 walks into a wall while leaning), add a ray from his chest to the projectile
     there and start it at the hit.
   Stage 1b (same commit series, compile-only):
   - Stepped out (0x2000000): the first-person eye goes `LeanStepSide` (55) cm instead of 30.
   - F2 third-person views, at every distance (the hook runs in them too; KeepMouseControl=1 keeps it on):
     while 47 leans, and 1 s after, the wall ray's start moves to over 47 himself (hero +0x8e8 / +0x8f0). So the
     game's 1 m slide stops in front of a wall instead of looking through it. Classic view only with the hook on
     (KeepMouseControl=1 or DrawDistance != 100, the shipped defaults).
   - F1 first person: stage 1 above.
   **Tests to run** (`python tools/tests/run_all.py lean`, test_lean.py; none run yet):
   - lean left / right in F1 (eye > 15 cm, roll, back after release);
   - the double tap (state 0x2800000, eye < -40 cm);
   - stage 2: LeanWallDist 30 m -> lean refused, refusal counter up, gate reads > 0.
   If C1_2's start spot has a wall within 75 cm to a side, that open-space case fails by design: move 47 first.
   Still to add: a third-person wall case (put 47 against a wall, lean, check the camera's distance to the wall).
3. **Stage 3: third person**:
   - Done in stage 1b with the wall ray from over 47. A hook where 0xfce6f20 applies `+0x5d` (FUN_0fce6f20 spans
     to 0xfce7ee0 and holds our camera hook site 0xfce7ea1, esi = the camera) would let only the slide be capped.
   - Optionally tilt the upper body. That needs an analytic spine bone roll. The game's LeanOut_L_/R_ animations
     already bend him, so it's probably not needed.
4. **Stage 4: tuning from playtests**: side distance, roll, and whether to cancel the lean while running. The game
   allows it whenever the controls are free.

Open questions for the game test:
- Does LeanOut_L_ move 47's root (`hero+0x8e8`)? If it does, the eye moves twice.
- Is the camera's own slide visible in over-the-shoulder mode?
- Does the lean need FirstPersonAnchor=1? With the anchor off, the stock slide stays in, plus ours.
