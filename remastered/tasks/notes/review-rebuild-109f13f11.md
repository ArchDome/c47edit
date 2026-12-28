# Review before the rebuild: 8095a9e38..109f13f11, plus 109f13f11..2026f6dc3 (plugins)

A second reviewer, reading only. No game was run. Addresses are at HitmanDlc's preferred base 0x0fcc0000. The disassembly
comes from the clean HitmanDlc.dlc, read locally with capstone.

## Findings, worst first

1. **The late sweep hides any item that a man drops in the first 10 s after a load near a body** (saves.rs:3881-3884 and
   3893 at 2026f6dc3). A candidate is any item lying there now that was not lying there at the restore, is not 47's, and
   is within 6 m of a man who was dead or asleep at the restore. "Dead" means +0x76e != 0, so sleepers count too
   (saves.rs:3847). late_hide hides every candidate that no saved item takes.
   Scene: save during a firefight in C1_2, then press F9. Guards gather at the replay's bodies. 47 shoots one of them in
   the first 10 s. The gun he drops, or any item he carried (a key or a pickup that the save had no spare of), gets flag
   0x400 within 1 s, so the dead man drops nothing. A gun shot out of a living guard's hand (disarm.rs) beside a body is
   hidden the same way, because the plugin's own non-47 drops are not in WI_MINE. The note lists the gun case as a
   "known edge". It is not rare: guards stand over bodies after a load. It also covers every item, not only guns.

2. **Levels with more than 96 lying items: guns that lay there all along get hidden** (saves.rs:3632, 3718, 3863).
   AllWorldItems is off by default, so the restore and every late round list only the first 96 items in table order.
   The restore's wi_hide (3752), the made copy and the late guns all shift that window. Items past the 96th then come
   into the list, are not in WI_SEEN, and are counted as new. The dead guards' guns lie at their bodies, so they become
   candidates. The save never held them (it holds only 96), so late_hide hides them.
   Scene: C5_1 or C4_3 after about 30 kills (58 / 68 pickups plus the guns). F5, then F9: some guns that lay beside
   bodies before the save are gone after the load. Before e18ec57c3 they stayed.

3. **The sweep can outlive a restart** (saves.rs:1999, 2010, 2141). Only sv_load_from clears SV_LATE_AT (1127). The
   rounds check only that hero() is the same pointer as SV_AFTER_47. If 47 comes back at the same address after a mission
   restart (restart.rs or secure_gun.rs say this can happen), the remaining rounds run on the new copy. They use WI_DEAD
   and WI_SEEN pointers from the old copy and the old SV_LOAD_ITEMS list.
   Scene: F9, then a restart within 10 s. In the fresh level, items that lie near characters at the old body addresses
   can be hidden. Lower confidence: this depends on the allocator reusing those addresses.

4. **Second wind counts a kill made by anyone after 47's head hit that did not kill** (sw_pure.rs:55 and 78-90,
   second_wind.rs:314 at 109f13f11). hit() ignores bullets that are not 47's (no wipe). Knives and thrown items never
   reach sw_hit (badass.rs:89). kills() then counts any death within KILL_MS = 1500 game ms. At the window's 25 %
   speed that is 6 s of real time.
   Scene: 47 hits Zun in the head and Zun lives. Within 1.5 game s a guard's stray bullet kills him, or 47 throws a knife
   into him. The kill counts as 47's headshot kill. The note's leniency covers only 47's own bullet within 300 ms.

## The focus areas

- **second-wind-heads:** the wiring is correct. sd_hit_hook is installed once and ba_hit runs before the builder, so the
  deadly bullet sees dead = 0. One blast's pellets share SW_SHOT. Only item 4 above.
- **carry-scans: clean.** All callers run on the game thread inside one ov_swap: st_frame (stages.rs:492), then
  sg_frame, sh_frame and hc_frame. drawn_tick runs at the top of ov_swap, so a nested swap or load changes the key.
  Between the callers the engine does not run. Our own hc_take and put_down only re-parent existing items (rm_rigid
  removes a component, not an item). hero() is stable within the frame (the cache keeps the same pointer, also for a
  dead 47). An item cannot be freed and a man cannot die between two callers. Each consumer re-checks vtable and
  ok(0xe0) per item.
- **stages-restore: clean.** keys_of and pick_key give the same keys as key_of (the same hash, ok(nm,1), dead men
  counted, nth & 15). The list is copied before the restore calls refill chars_list. alive is still read per key.
  hand_carry keys_now matches its own key_of (ok(nm,64), the same key formula).
- **dummy-safe (hero slot 0x920): clean.** The entry saves ecx around a cdecl call with one argument. It leaves through
  `jmp [next]` with the game's return address still at [esp], so second wind and the respawn item still see the caller.
  When it catches, it does `xor eax,eax; ret 4`, the same as second wind's catch. Init runs after sw_init and ri_init,
  and only accepts the stock function or one of the two known entries.
- **epilogue-start: clean.** OPEN_UNKNOWN = 13 is used only by list_last (0) and is_open (i < open, the same as
  LEVELS). list_row(13,12,13) = 12 and list_row(2,12,13) = 1, so a C5_2 save loads from a 12-row list.

## a2-crash-1489b0 (geom_guard.rs at 2026f6dc3): the jump at 0x0fe07eac

**Q1: are the registers and the stack right? Yes** (geom_guard.rs:230-238).
- The proc's prologue is `push ebp; mov ebp,esp; push ebx; push esi; ...; push edi`
  (0x0fe07af0-0x0fe07afe). At 0x0fe07eac nothing else has been pushed. So the exit at 0x0fe07b99
  (`pop edi; pop esi; xor eax,eax; pop ebx; pop ebp; ret`) pops exactly what the prologue pushed. The stock exits of the
  same proc reach it from the same depth (0x0fe07e90, 0x0fe07dfc, 0x0fe07e5b).
- The stub's own work leaves no trace. pushad/popad bracket the call. The 3 pushes are popped by ag_note, which is
  stdcall (ret 0xc). [ebp+8] is the proc's first argument (the owner) and esi is the record ([ebp+0xc]).
- The return is a plain `ret`, as in the make branch (0x0fe07f12). The make branch returned the handler's eax. The
  handler's paths return 0 (0x0fe09144, 0x0fe0915f), and the stub returns eax = 0. No jump lands inside the patched
  5 bytes: the nearby branches go to 0x0fe07ec0 and 0x0fe07f18.
- The stub writes nothing to the record, so +8 stays 0. The next code 1 (0x0fe07cb9) makes the object and calls
  slot 8 with the real owner. The new code cannot leave an owner pointing at an old geom.
- The stock branch is the one that did that. Code 6 (0x0fe07dd7 / 0x0fe07dda) frees the object back to the pool and
  clears record +8, but the freed block keeps its old +8 (the owner). The make branch then takes a pool block of the
  same size (0x55), so its +8 is a previous owner, which can be a geom freed by the respawn.

**Q2: is a message lost that stock handled well? No scene found. It is not proven that none exists.**
What stock did with a message to an event whose object was never made (the make branch, then handler 0x0fe09110):
- The GetActionList id ([0x0ff05e84]): the made object has +0x48 = 0, so the handler takes the jump at 0x0fe09131 and
  returns no list. The guard also gives no list. The only difference: stock left an object with no owner in the record.
- Id [0x0ff05e88]: slot 0x34 on the fresh object. This does nothing for the geom.
- Any other id: the outcome depends on two leftover bytes in the pool block, +0x14 (0x0fe09187) and +0x4c (0x0fe09195),
  and on the leftover owner. The late set-up (0x0fe08a99) uses the leftover +8. That is right only when the block is the
  same geom's own Action object, freed just before by code 6, which means a message after that event was destroyed.
  With +0x14 != 0 and +0x4c != 0, the handler goes on (0x0fe091a0) using only the message's own object ([rec+0x28]).
  That path does not touch the owner, and the guard now drops those messages too. I could not tie this to a scene.
- Not settled: if a geom's Action record never gets code 1 after such a drop, every later message to it is dropped too.
  In stock it could have worked by luck. c47menu_action_guard (drops) on an ordinary level start, with no load and no
  respawn, would show whether drops happen in normal play.

## a2-uzi-double: can it drop nothing, or drop twice?
- **Twice: no.** Suppose the made Uzi is still in 47's inventory when a round runs. The late gun is then the only one
  lying there and is kept. witems_verify later drops the made Uzi and adds it to WI_MINE (saves.rs, in witems_verify).
  The next round matches the saved Uzi with that non-candidate and hides the late gun. verify ends by +4.5 s and the
  rounds go on to +10 s, so they settle on one.
- **Nothing: yes, see findings 1-3.** For the gun of the re-killed man alone it does not happen: the made Uzi is 47's,
  never a candidate, and is matched first.

## a2-head-kill-2 (d466ba042..31c0badbe): the cure of finding 4

No new findings. What I checked (line numbers at 31c0badbe):
- **The rule holds.** Only 47's gun bullet into the head records a head hit (`head = h.mine && h.zone == ZONE_HEAD`,
  sw_pure.rs:61). Any other hit more than GRACE_MS later wipes it (sw_pure.rs:65): a guard's bullet, 47's own body shot,
  a knife, a thrown item. The one exception is another pellet of 47's same blast. Hits with no hit info or no shooter now
  reach sw_hit as mine = false, zone 0, with dead read from +0x76e (badass.rs:93-94, after the ok(tlo, 0x900) check at
  88). They return before the rating, so the rating counts exactly as before (d(0) as before, the same early returns).
- **No real 47 headshot kill is newly lost:**
  - A deadly head bullet with no shooter was already dropped before this change (badass.rs returned on sref == 0).
  - A ricochet or a second bullet of 47's burst was already a wipe after 300 ms before; for those nothing changed.
  - At 25 % speed, GRACE_MS and KILL_MS are measured on the Clock (game ms = real ms x 0.25, capped at 100 real ms a
    frame). So the grace is 1.2 s of real time there, and a guard's second bullet 0.5 s real later (125 game ms) does not
    wipe. Below 10 fps the cap makes the grace longer, never shorter.
  - Hits on a man already flagged dead return early and never wipe. The syringe's finishing hit on a sleeper is one of them.
- **Still possible, not shown (no scene to name):** if the engine set the dead flag more than 300 game ms after a deadly
  head bullet, any other hit in that gap now wipes the kill. That includes a guard's bullet, or an info-less message to
  the falling man if the engine sends one. Before the change only 47's own bullets could. Export 32 (head hit to death,
  game ms) in test_second_wind_real measures that lag.
- **Nothing else in second wind changed,** except the test ring and counter. c47menu_sw_test 29 and 40-75 now also list
  knife, thrown and shooterless hits (mine 0, zone 0). test_second_wind_real.py:383-390 only counts entries with
  mine and zone == 6, so it still reads correctly.

## a2-uzi-double-2 (d466ba042..1cc75fcfe): the late sweep by identity

Verdict: FINDING, low and conditional. Otherwise GO. Line numbers at 1cc75fcfe.

- **Finding (conditional): a reused address can take a later man's gun** (saves.rs:3918-3920, 3940; wi_pure.rs:120).
  A noted item is recognised only by its address, its vtable and its kind name. Suppose the engine frees a dead man's
  holstered wrapper when his gun falls and makes a new world object, which is the case the note leaves open. Then that
  address can be given to the next Item made.
  Scene (C1_2, every Blue Lotus guard carries an Uzi): F9. SE4's Uzi falls as a new object (not noted, so the double
  stays). Then 47 kills a guard who was alive at the restore. His dropped Uzi is made at SE4's old address, so it reads
  as SE4's noted item: it lies, SE4 is still dead, and the count is met. It is hidden.
  The hide sits in the 10 s window only, and only if the engine re-makes wrappers on a drop. The run shows it:
  c47menu_sv_wi_late shows "noted lying" > 0 together with a hide whose distance to its owner (low 16 bits) is large.
- **No crash found.**
  - Every read of a noted pointer is guarded: ok(w, 0x74) and the vtable come before kind_of (the && stops early), and
    the owner needs ok(t, 0x900) and VT_TLO. wi_hide and axe::spot run only for items that passed both checks.
  - The arrays stay in range: oth and names are bounded by WI_ALL = 256, notes and kinds by WI_NOTE_N = 128.
  - sv_tick calling hero() on the worker was already done there. wi_late_forget racing a round only shortens the list;
    the static entries stay.
  - No owner is written anywhere (unlike the Action make branch's leftover +8).
- **Findings 1-4 of the first review:**
  - 1 (the man shot after the load, a gun shot out of a hand, a sleeper's gun): cured. Only men dead at the restore and
    not asleep are noted.
  - 2 (the 96 window): cured. Items are looked up by identity, and nothing is hidden when the save may be cut short.
  - 3 (a restart): cured. sv_tick clears the sweep when there is no living 47 (saves.rs:2453), and a round needs the same
    47 and the same Items_Group (3902).
  - 4: not touched here (a2-head-kill-2).

## e44050aac..f88823d93: a noted gun is hidden only within 300 cm of its owner's body

Verdict: GO. Line numbers at f88823d93.
- **It closes finding 1 (the reused address), except the case left open on purpose.** A later man's gun at the old
  address lies by his own body, not by the noted owner's, so `near` is false and it is not hidden. Still open by design:
  that man was killed within 3 m of the first one.
- **No crash.** `near` is worked out only when `lying && owner_dead` (saves.rs:3923).
  - `lying` needs `same` (the item readable and still an Item) before axe::spot calls its vfunc 0x190.
  - `owner_dead` needs ok(t, 0x900) and VT_TLO before sedative::world_spot. world_spot checks the vtable range (0x194)
    and its fallback's readability. Both reads return None for a value that is not finite or is larger than 1e7.
- **"Place unknown = not hidden" holds on every path.** Either None gives `_ => false`. `near` is set nowhere else, and
  late_ids' `may` requires it (wi_pure.rs:115).
- **The units match.** Both points come from the same vfunc 0x190 world position, in cm, the same as SG_PICKUP and the
  other cm distances in the codebase. The distance is 3D, so height counts too: a stricter test, never a looser one.
- **Two things only a game run shows; neither takes a gun away:**
  - If the falling gun rolls more than 3 m (a slope; secure_gun's note saw a rigid body roll 5 m), the double stays.
  - world_spot's fallback is the group's +8, which is in parent space. If the vfunc ever fails for a man in a turned room,
    `near` can be wrong. That fallback is rare.
  - The first hides' "cm to owner" in c47menu_sv_wi_late (1..8) shows how far the guns land.
