# fp-third-person (first person -> third person during pickup / ladders)

## 2026-12-02 PICKUP DONE (ladders next)
- first_person.rs: hook on the item queue 0xfd9b030 (`this` = 47, arg1 = key; key 0x2000 = pickup; fires once for BOTH the
  action key and MSG_PICKUPITEM). The worker (fp3_tick, 10 ms) leaves first person with camera.rs cam_apply(true) (keeps
  the F2 mode / V distance / H shoulder) and returns with fp_set(2) after ini `ThirdPersonPickupMs` (default 2000) ms.
  Only if first person was on; F1 meanwhile cancels the return. ini `FirstPersonThirdPerson=0` switches it off.
- Test: tools/tests/test_fp_third_person.py (PASS; left first person at once, back after the timer; F2/V/H slots
  unchanged; in third person a pickup changes nothing; `--stock` = no plugin = FAIL). Also passes test_first_person_run.
- End signal: none found. State word hero+0x3034 bit 0x20000000 comes on ~25 frames after a pickup and STAYS; hero+0x8a1 /
  0x8a6 never change. So a timer. TODO tune: the clips are Pick_Up_RightHand / Pick_Up_LeftHand (records exist in 47's
  set, frames at +0x60/+0x64, fps +0x6c) - read the length instead of the 2000 ms constant if the owner finds it off.
- Play-animation 0xfdb54c0 (thiscall, ret 0x18, arg3 = track index, arg4 = clip object) only showed a burst of track
  set-up calls at the pickup (indexes 7..13, 20..28), no per-clip names: dropped.
- Ladder clips: Climb_Ladder_Start / Climb_Ladder / Climb_Ladder_Off, Climb_Wall, Climb_TableOn.
- Probes: tools/scratch/fp3_probe.py, fp3_anim.py, fp3_pq.py, fp3_names.py (not committed).

## Ladders: NOT DONE - could not get 47 onto a ladder headless
- Ladder objects: C1_2 and C1_4 each have `Ladder_01` / `Ladder_02` / `BoxLadder` / `T1Guide_SewerLadder_01` script objects
  (vtables 0xfec46c8 / 0xfec2c38 / 0xfec3998); their +8 positions are in a parent frame (C1_4 BoxLadder (3122, 802, 4250),
  Ladder_01 (3145, 1135, 4250) and (4204, 605, 4250), Ladder_02 (475, -846, 7230)); +0x8e8 is not a world position for them.
- Teleporting 47 (tc.move) to those points: in C1_2 he fell into the void (-5000); in C1_4 he stood still (no state
  change, forward/action did nothing - y 714 / 1139 / 609 constant), so those are not walkable ladder bottoms.
- Next: get a real ladder position (a save next to a ladder, or the owner's "back escape ladder" in the Lee Hong
  restaurant roof area), walk into it with forward/action, dump hero+0x3034 and the 0xfd9b030 queue key (c47menu_pq[2]) on
  grab; the Climb_Ladder_Start / Climb_Ladder / Climb_Ladder_Off clips exist in 47's set. Then reuse fp3_tick: start on the
  grab, end when the state bit clears (or a timer + cap).
- Probes: tools/scratch/fp3_ladder_find.py, fp3_ladder.py, fp3_ladder2.py.

## Ladders, coordinator's two routes tried (2026-12-02) - no signal; stopped
- Route 1 (world position from the parent chain, tools/scratch/fp3_ladder_chain.py, fp3_ladder3.py): C1_1 has only fire-stair
  ladder MESHES (Build01a_Ladder4_*, no ladder trigger objects at all). C1_4 backyard ladder: Ladder_01 world (4204, 605, 4250)
  (parent C1-4_Backyard at 0), rooftop Ladder_01 (3146, 1135, 4250), BoxLadder trigger (3122, 803, 4251) (parent chain
  BoxLadder -> CheckInsideBoxes -> ROOT). Placing 47 in 8 headings 70 cm from (4204, y, 4250) (ground there is y -28, the
  roof 714; forward at yaw 0 walks to -x): no state change at all (0x100 <-> 0x1 walking only), never grabbed. The ladder is
  probably grabbed from a spot/heading I did not hit, or needs the BoxLadder volume (CheckInsideBoxes) - not found.
- Route 2 (the scripted CutSeq_Ladder via lei_cutseq_probe.py, now prints 47's state): during the sequence the state word
  stays 0x100 (0x2000 for 0.5 s at the teleport, y 14 -> 1207 at +1.6 s): no climb bits - the cutscene drives him with its own
  animation, so it is no model for the player's ladder.
- So ladders need an owner position (F12 snapshot at a ladder bottom in a playtest build) or ReVa on the ladder grab
  (search xrefs of the BoxLadder vtable 0xfec2c38 / the CheckInsideBoxes class). fp3_tick is ready: start it on the grab and
  end it on the exit; the Climb_Ladder_Start / Climb_Ladder / Climb_Ladder_Off clips exist in 47's set.

## 2026-12-02 LADDER: signal found by reading the decompile (no ReVa tools in this session; local decomp grep)
- 47's state word [hero+0x3034] bit 0x400 = "Climbing Ladder": FUN_0fdefc10 (0x0fdefc10, builds the debug state text for 47)
  tests `& 0x400` and loads the string "Climbing Ladder " (0xfef0b70); 0x2000 there is the falling text. The ladder clips are
  looked up at 0xfdde0ae/0xfdde0bd (Climb_Ladder / Climb_Ladder_Off). No hook needed: fp3_tick polls the bit (rising edge ->
  cam_apply(true), falling edge -> fp_set(2)); a pickup timer pending when the ladder starts is taken over by the ladder.
- NOT verified on a real ladder (still no headless way onto one; the cutscene ladder does not use the bit). The test
  tools/tests/test_fp_third_person.py sets 0x400 itself and checks the switch + return. If the owner finds that the climb
  leaves 0x400 clear at the start or end (e.g. at Climb_Ladder_Start / _Off), the F12 snapshot at a ladder would show it.
