# fp-re (static RE for first person: Q after a pickup, always-aim, garrote in view), 2026-12-06

## IMPLEMENTED 2026-12-06 (c47menu src/fp_hands.rs; game probes in tools/scratch/fp_queue_probe.py, fp_holster_probe.py)
- **Item 1 correction - the queue was NOT stuck.** My static read of the queue was wrong: hero+0x240 is a DERIVED ZRefTab
  (vtable 0x0fecedd0, a linked list: head node [list+0x1c], next = node+4, entry bit at node-8 / item at node-4,
  count = list+0x14 minus its free list's [list+0x24]+0x14). Read properly it empties after every pickup.
  The real bug: the stock Holster (vfunc 0x5c4) for a TWO-HANDED item (types 2/3/8: R93, rifles, Persuader) in slot B
  (+0x250) queues only 0x100000 (swap B <-> A) and decides "then put away A" from A's type BEFORE the swap (empty = 7: no),
  so the item ends alone in slot A (+0x24c); every later Holster returns at once (B empty). Not pickup-specific: a
  menu-taken R93 (quick key 6) did the same; a menu-taken Uzi (type 1) holsters fine - the pickup test just grabbed an R93.
  Fix: for 3 s after the holster key (items.rs QI_SLOT == QI_HOLSTER + 1), once the queue is empty and the item sits
  alone in A with type 2/3/8, queue 0x4000 (put away A = cb 0xfd9d640 -> vfunc 0x638(0); vfunc 0x5b0, ret 8).
  ini [Menu] HolsterTwoHanded=1. Tests: test_holster_after_pickup PASS (failed before), test_holster_key extended with the
  R93 (key 6): Uzi and R93 both holstered and still in the inventory, PASS.
- **Item 2 always-aim:** first person + gun in B (type not 0/5/6/7) + +0x8a1 + empty queue -> hero+0x2f80 = game time
  every frame; leaving that state writes now - 2 (engine blend-out). ini FirstPersonAlwaysAim=1. test_fp_always_aim
  (new, two runs on / off): aim bit 0x20 held 100 % (off run 0 %), off 0.1 s after Q, off with the wire; at
  test_suspicion's guard spot with the Uzi both runs alarm the guard the same way (reason 2, action x2.5, alarm 5.7 vs
  6.0 s): the gun in hand alarms, the pose adds nothing. test_first_person_aim (shots follow the view) still PASS.
- **Item 3 wire in view:** while byte hero+0x789 (primed) is set in first person the eye eases 35 cm back and 20 cm UP
  (FirstPersonWireBack=35, FirstPersonWireDrop=-20; ~120 ms). Screenshots (test-results/fp_wire_view, not in git):
  0/0 shows nothing, 40/0 looks through the back of his head, 35/-20 shows both hands low in the corners with the wire
  between, 30/-35 loses them. test_fp_wire_view (new) PASS. test_fp_third_person PASS. test_signatures PASS (3 new lines).

Branch fp-re, worktree J:\GameDev\C47-wt\fp-re. Static only (ReVa on HitmanDlc + the local decompile); nothing was run
in a game, so every fix below still needs one headless probe/test. Addresses at HitmanDlc's base 0x0fcc0000.
Hero vtable = 0x0fec9eb4 (as c47turn HERO_VTABLE). "slot 0xNNN" = byte offset into that vtable.

## Item 1: no item change works after a MSG_PICKUPITEM pickup

### How an item change reaches 47 (all paths go through one queue)
- Menu / quick keys / Holster: the inventory selection (FUN_0fcf55f0, CUI\InventorySelection) sends MSG_USEITEM
  (lItems, lItemType) to the hero. 47's human message handler FUN_0fda51c0 (msg ids in hero[0xbe..0xcb], registered by
  FUN_0fda5e70: +0x2f8 DROPITEM, +0x300 USEITEM, +0x304 CANPICKUPITEM, +0x308 PICKUPITEM) turns it into
  slot 0x5c4 (FUN_0fda40b0, one item), 0x5c8 (other item type) or 0x5cc (two items).
- Those do NOT act. They queue ACTION BITS with slot 0x5b0 = FUN_0fd9b030(bit, item) (thiscall, ret 8):
  0x4000 put gun away R, 0x8000 put away L, 0x100000 swap hands, 0x20000 take the item, 0x40000 / 0x80000, and
  MSG_PICKUPITEM queues 0x1000 (pickup, item type 1) or 0x2000 + 0x100000 (type 6) - the 0x2000 key c47menu's fpq_note sees.
- The queue: hero+0x240 = a ZRefTab list (vtable 0x0feced10; count at list+0x14; first block at list+4;
  block: +0 prev, +4 next, +8 used dwords, +0xc entries of 4 dwords; entry = [bit, item ref, -, -]).
  HEAD = [[list+4]+0xc] (bit), [[list+4]+0x10] (item ref). Removing an entry copies the LAST entry into the hole.
- Start: slot 0x5b8 = FUN_0fd9c4c0 (thiscall ecx = hero, no stack args): takes the head; runs it ONLY IF
  (head bit & hero+0x75e) == 0, then sets that bit in hero+0x75e and starts it (0x2000 -> FUN_0fd9ed90, 0x1000 ->
  FUN_0fd9e8e0, 0x4000/0x8000/0x100000 -> anim + IK blend, 0x20000 -> FUN_0fd9dbf0, 0x10000 -> FUN_0fd9d720 ...).
- Done: slot 0x5b4 = FUN_0fd9c450(bit) (thiscall, ret 4): if the head is that bit -> clear it in +0x75e and remove it;
  then ALWAYS calls 0x5b8 (start the next).
- FUN_0fd9b030 calls 0x5b8 only when the push made the count 1. So **if the head entry never gets its 0x5b4, every
  later push (Holster, menu pick, anything) sits behind it forever**. That is exactly the symptom: all changes refused,
  walking doesn't help, and a menu-taken Uzi (which never queued a pickup) still holsters fine.
- Completion callbacks are vtable thunks (0x0fdaae40.. "mov eax,[ecx]; jmp [eax+N]") fired when an arm IK blend
  ends: 0x744 = FUN_0fda0490 (R arm, +0x75e bit 2), 0x748 = FUN_0fda07e0 (L arm, bit 4), 0x74c/0x750 blend out.
  The blend timer runs on game time (sysinterface+0x37c5) and is checked per frame by FUN_0fda0770 / FUN_0fda0ad0
  -> slot 0x630 -> FUN_0fd9ad50 / 0xfd9af10, which call the stored callback once the blend reaches 0 or 1.
  - 0x1000 pickup: blend cb 0x5e8 = FUN_0fd9ea90 -> pops 0x1000 directly (item kind 0x10006d) or via cb 0x5f0 = FUN_0fd9ed60.
  - 0x2000 pickup: cb 0x5ec = FUN_0fd9ef40 -> pops 0x2000 (several branches; bomb case / suitcase too) or cb 0x5f4 = FUN_0fd9f3e0.
  - 0x100000 swap: cb 0x608 = FUN_0fd9f410 -> pops 0x100000.
  - 0x4000 / 0x8000: cb 0x600 / 0x604 = FUN_0fd9d640 / FUN_0fd9d6b0.
- Pending-pickup refs: hero+0x254 (0x1000 running) and hero+0x258 (0x2000 running), cleared by those callbacks;
  FUN_0fda51c0 refuses a NEW pickup while either is non-zero. A stuck one shows here.
- Hand items: right = hero+0x250 valid while +0x75e & 0x100 (set by slot 0x7c4 FUN_0fd9ca00, read by 0x78c
  FUN_0fd9c800), left = hero+0x24c while & 0x200 (0x638 FUN_0fd9c8a0 / 0x788 FUN_0fd9c7e0). Types: 0x790 / 0x794 =
  item info +0xd9 of the right / left item. 0x7c8 = FUN_0fd9b100(mask): any non-head entry in the queue with a bit in mask.

### Other gates checked (not the cause per the 015/016 probe numbers)
- CUI (FUN_0fcf26f0 is the CUI object, CUI\CUI.cpp, not the inventory): item KEYS (DropItemInHand, EmptyHands,
  Binoculars, SelectNext/Prev) are read only while CUI+0x54 == 0 (MSG_CUILOCK / MSG_CUIUNLOCK counter) and CUI+0x50 > 0
  (EnableCUI / DisableCUI counter). 47 locks it with slot 0x6a8 FUN_0fddb690 (hero+0x8a6 counter, +0x8a1 = 0,
  +0x3034 |= 0x200) and unlocks with 0x6ac FUN_0fddb730. Callers: action 0x10000 (FUN_0fd9d720 / cb 0x5dc
  FUN_0fd9d950), ladders, cutscenes. fp-look measured +0x8a1/+0x8a6 unchanged by the pickup, so not this - but the
  probe below logs it anyway.
- hero+0x3034 bit 0x20000000 (fp-look) is recomputed every frame (FUN_0fdf0c60): not a lock.

### Which head is stuck: one probe run decides (not done here, no game runs in this lane)
Read, every 0.5 s around test_holster_after_pickup's MSG_PICKUPITEM and the Q press:
`list=[hero+0x240]; count=[list+0x14]; head=[[list+4]+0xc]; item=[[list+4]+0x10]; +0x75e; +0x254; +0x258; +0x8a6`.
Expected after the pickup with the bug: count >= 1 and growing with each Q / menu pick; head = 0x1000, 0x2000 or 0x100000.
- If (head & +0x75e) != 0: the action started but its blend callback never fired (first person: the IK blends for the
  hands are driven from 47's per-frame update - check that it still runs, and that +0x75e bit 2/4 is set with a target).
- If (head & +0x75e) == 0: the head's bit was cleared without removing it (e.g. a blend-out callback cleared it), so nothing
  restarts it.
- The test's direct MSG_PICKUPITEM skips MSG_CANPICKUPITEM / the walk-up; check one natural pickup too (owner's case).

### Fix plan (plugin, c47menu items.rs or first_person.rs tick; small)
Watchdog on the hero's action queue, only for the player (vtable check):
1. count > 0 and (head & +0x75e) == 0 for > 2 frames -> call slot 0x5b8 (thiscall ecx = hero, no args) to start it.
2. count > 0, head bit set in +0x75e, head is a pickup / swap (0x1000, 0x2000, 0x100000) and it has been head for
   > 3 s of game time (sysinterface+0x37c5) -> call slot 0x5b4(head) (thiscall, 1 arg, ret 4): pops it and starts
   the next. For 0x1000 / 0x2000 also zero +0x254 / +0x258 (else the next pickup is refused).
3. Safer variant of 2 if the probe shows the item is already in hand (+0x75e & 0x100 and +0x250 = the item): pop only.
- Calls go through the vtable read from the hero (no fixed fn addresses); add both to test_signatures.py
  (0xfd9c4c0 ret 0 - check its ret, 0xfd9c450 ret 4).
- Risks: popping a real in-progress action skips its end (item not attached / still in the hand bone): keep the 3 s
  limit well above the longest pickup anim; never touch 0x10000 (it holds the CUI lock: popping it without the unlock
  leaves the CUI locked - use slot 0x5dc's path instead if ever needed).
- Test: test_holster_after_pickup (fails today) must pass; test_holster_key, test_quick_items, test_pickup_head_follow.

## Item 2: first person "always aim"

### How the engine aims (no aim key in C47: aim = "recently fired")
- Per-frame weapon update = slot 0x88c FUN_0fde6f70 (hero). After the fire handling it does:
  - if double hero+0x2f80 == 0 -> nothing (no aim);
  - else if now - hero+0x2f80 <= 1.5 s -> aim at the crosshair point (crosshair object +0x106/+0x10a/+0x10e, the object
    from sysinterface+0x37e5) with slot 0x758 = FUN_0fda22c0 -> 0x754 FUN_0fda22f0 (AimAt: sets +0x75e bit 0x20,
    target pos hero+0x228..0x230, target ref +0x428); while +0x2f7f (fire latch) is 0 it also puts the gun item in
    state 0xc (item vfunc 0x4a8(0xc), the ready state);
  - else -> slot 0x75c FUN_0fda2550(0.6 s) blend the aim out and zero +0x2f80.
- hero+0x2f80 (double, game time) is set by slot 0x818 FUN_0fde3030 = "weapon fired" (also clears +0x2f7e).
- Aim is dropped at once (0x75c(0)) when: no right-hand item, hero+0x3034 & 0x10000000, or double +0x2e91 is
  set and < 2 s old. A pending shot list (hero+0x2f88, count != 0) while not aiming flushes and zeroes +0x2f80.
- The pose: slot 0x67c FUN_0fda27c0 (aim update, runs while bit 0x20 / 0x4000000) picks the anim by item type
  (0x790): hero[0xb5] = "*Aim_Gun" (+0x2d4), two-handed types 2/3/8 -> hero[0xb4] "*Aim_Two*" (+0x2d0) or
  hero[0xb3] "*Aim_Rifle" (+0x2cc), hero[0xb6] "*Aim*MiniGun*" (+0x2d8) (handles loaded by FUN_0fda5b20).
  +0x75e bit 0x40000000 (slot 0x760 FUN_0fda2500) = aim frozen on the stored point.
- Item types (right-hand info +0xd9) seen in the fire code: 0 = remote / non-weapon, 5 = fibre wire (slot 0x8b8),
  6 = knife-style melee (slot 0x8a8, three stab anims), the rest go through the shot queue (guns).

### Fix plan (plugin, first_person.rs tick; one write a frame)
- While first person is on, 47 is controllable (+0x8a1 != 0), right-hand item present (+0x75e & 0x100, +0x250 != 0)
  and its type (slot 0x790, or [[item]+0x4c0()]+0xd9) is not 0 / 5 / 6 / binoculars: write hero+0x2f80 = game time
  (copy the 8 bytes from sysinterface+0x37c5). The engine then aims at the crosshair every frame with its own pose.
- Release (melee, holster, items, leaving first person): stop writing; to drop at once write hero+0x2f80 = now - 2.0
  (next frame blends out over 0.6 s and zeroes it) - don't write 0 (that skips the blend-out and leaves bit 0x20 on).
- Check: the crosshair point must be the view centre in first person (cursor_aim / CinematicCursor own that);
  firing still works (the shot list +0x2f88 drains; shots go out through the AimAt callback path); reload
  (slot 0x6dc) and ToggleWeaponMode still play; the weapon is inside the near plane with FirstPersonBack /
  FieldOfView (rifle stocks may clip the eye: eye back a few cm while aiming if so).
- Risk: guards react to a raised gun? (aim bit 0x20 may be what AI reads as "47 aims at me") - check suspicion
  in one level before shipping; if so gate it to "gun out" situations only or offer a switch FirstPersonAlwaysAim.

### Fibre wire prime state (for showing it in first person)
- Fire pressed with the wire (type 5) -> slot 0x8b8 FUN_0fde8280: only if byte hero+0x78a == 0: wire item states 5
  then 0xc, hero+0x78b = 1 (attack armed), double hero+0x781 = now, hero+0x789 = 1 (PRIMED, held), hero+0x78a = 1
  (wire busy); plays hero+0x1669 (prime pose) or hero+0x1521 + timer cb 0x0fdf2240 when a target is in reach
  (FUN_0fe81e50 != 0).
- Fire released -> FUN_0fde6f70 calls slot 0x8b4 FUN_0fde7db0 when +0x789 != 0: strangle if +0x78b
  ("NOTIFY: Garrot turn to free direction failed"), clears +0x789. Cancel = FUN_0fde7d70 (clears +0x789,
  +0x3034 &= ~0x8000000). Per frame FUN_0fde28f0: +0x78a drops a fixed time after release (+0x781 + the double at 0x0feb0a10, not read), and the wire mesh is
  stretched between the hands by MSGALIGNPIANOWIRE to the item when its info flags have 0x200000.
- So "wire primed" = byte hero+0x789 != 0 (and +0x78a). Plan: while it is set in first person, ease the eye back /
  pitch down a few degrees (as FirstPersonDownForward does) so the hands and the aligned wire are in view; release when
  +0x789 clears. No engine call needed.

## Tools used (scratchpad, easy to rewrite)
vtfind.py (find a pointer value in the DLL's sections -> vtable slot), vtslots.py (read vtable slots).

## Beretta slide missing until the first shot (owner playtest 017), 2026-12-07
- **Cause (data, not the plugin):** the engine draws the separate `<gun>_Slide` object only after the gun has fired; at rest the
  slide is part of the FRAME mesh (the stock frame carries it). Probes in first person, C1_2, Beretta 92SD, before any shot:
  stock = slide visible; stock frame + hi-res slide = visible; hi-res frame + stock slide = NOT visible; stock slide with the
  frame mesh emptied = NOT visible (so the Slide object itself is not drawn at rest); all hi-res = not visible until a shot, then
  visible for good. Not p[14] (set to the stock value: no change), not geometry (slide bbox fits the frame).
  Hardballer unaffected (its hand-made frame has a slide). c47menu (first_person.rs / fp_hands.rs) is not involved.
- **Fix:** `c47_transplant.transplant(bake_slide=True)` merges the donor's `<name>_Slide` mesh into the Beretta92 / Beretta92Silenced
  frames (Items/Gun*). Used by c47_handmade_split.apply (hires_weapons) and build_mod's pistol set when `silverballer = no`
  (the Silverballer's own base is built by c47_glb / the C1_3 import and is untouched). Side effect: while firing, the baked
  slide stays put as in stock; the animated Slide object moves on top.
- Tests: `tools/tests/test_fp_slide.py` (new: built frames hold all slide vertices; game draws the 92SD in first person and saves
  before/after shots to test-results/fp_slide - the pixel difference is not a usable check, look at the pictures);
  test_gun_choice updated (SD frame = hand-made frame + slide). test_first_person PASS.

## All pistols: slide missing until the first shot (owner playtest 031), 2026-12-16
- Same cause as the Beretta (above), but also true of the Hardballer, the Silverballer + SD (the final-model base is built WITHOUT
  its slide), their clones and hidden 2nd copies, and the hi-res Desert Eagle (incl. the golden one): the separate `<name>_Slide`
  object is only drawn after the first shot. Third person and NPC-held guns use the same item meshes (not separately screenshotted).
- Fix: `c47_transplant.bake_all_slides(zip)` (feature `bake_pistol_slides`, default yes; build_mod patch_level after dual_pistols)
  merges the slide into every Items/Gun* frame whose slide vertices are not in it yet. Frames with quads / lit faces (the stock low-res
  Desert Eagle in C1_1 / C2_1 / C2_2, which the engine draws fine) are skipped. Side effect as for the Beretta: the baked slide
  stays put while firing, the moving slide goes over it.
- Tests: test_fp_slide (data: every pair in every built mission; game: all six pistols in first person), test_gun_choice and
  test_silverballer_sd_model updated for frame + baked slide.
- Superseded (playtest 035, the baked slide doubled the moving one): tasks/notes/pistol-slides.md - the moving
  slide now draws from the start, bake_pistol_slides = no.
