# Second Wind + midair-weapon trophy (rating branch, 2026-12-03)

## Second Wind (feature `second_wind`, default off) - plugins/c47menu/src/second_wind.rs
A fatal gunshot opens a window (c47menu.ini `[SecondWind]`: Enabled, Seconds=10, Headshots=3, TimeScalePercent=25,
ReviveHealth=25, RedPercent=55): time slows (ZSysInterface +0x398d, like the weapon wheel; left alone if fast-forward /
bullet time is on), a red quad fades in over the window, a hint "HEADSHOTS [X][ ][ ]  7 s" shows. 3 headshots on NPCs =
back to normal speed, health = ReviveHealth, once per mission (re-armed by a new mission / load). Time out, or any
further fatal hit during the window = the normal death (the same die slot, so respawn / death screen are unchanged).

Hooks (vtable slots, version-checked): hero class 0x0fec9eb4 slot 0x920 (0x0fddb7d0, the hero dies; the bullet handler
0x0fddf965 sets health 0 then calls it) -> kept alive (health 1) when a shot was fired in the last 0.5 s (shot.rs
SHOT_ANY), no restart/respawn is running and the window is unused. Slot 0x57c (0x0fdb4d90, shared by the hero and
track-link classes) = the hit-zone function of the damage code, found via the hit animation chooser 0x0fd9c1f0 (zones
1 L shoulder, 2 R shoulder, 3 L leg, 4 R leg, 5 torso, 6 head; 0x0fd9c3d0 = the per-zone damage multiplier): a zone-6
result for an NPC during the window = a headshot (once per NPC per 150 ms).

**Not verified in the game:** that 0x57c runs once per bullet hit and only for hits (it is also used by the reaction
animation; the 150 ms dedupe covers a double call, not a per-frame call). Tip for the playtest: enable it, get shot to
death near a guard and watch the counter; `c47menu_sw` export shows state | heads << 8. If heads jump without hits,
move the hook to the damage handler instead. Also unseen: the red fade and the hint on screen, the slow-motion feel.

Test: `tools/tests/test_second_wind.py` (PASS): window opens at a forced "gunshot" death, 3 (injected) headshots revive at
25, second fatal hit dies (once per mission), non-gunshot death is not intercepted, a timeout dies normally.
Tests to run: `second_wind`, `death_wait`, `saves_respawn`, `rating_targets`, `rating_stats`, `compile_check` (build_mod
writes the ini section). By hand: feature on, die to a guard, shoot 3 heads (NPC headshot count), time-out case.

## Trophy "Midair Grab" (kill a guard, take his weapon before it lands) - implemented, plugins/c47menu/src/trophy_air.rs
Feature `midair_trophy` (default no), ini `[Trophies] MidairGrab=1 MidairMs=900`. No engine hook: item wrappers are watched from the
outside. Measured headless (tools/tests/test_midair_trophy.py, PASS): a held weapon's wrapper has the character's GROUP (the object
named like the character, parent of his track-link object, NOT the TLO) as parent; at his death (Die native) it is re-parented to the
level group after only ~0.13 s and the wrapper's world position then moves (67 cm in the fall), i.e. a gun is "in the air" for well
under a second. 47's pickup (MSG_PICKUPITEM) re-parents it to Hero. Award = taken within MidairMs of the release, or 47's pickup request
(key 0x2000, first_person.rs c47menu_pq[4]) in that window (the real pickup may re-parent only after its animation: unverified, MidairMs
widens it). Stored per profile: trophies.ini [Trophies] MidairGrab (count); rating screen line "Trophy: Midair Grab". Exports
c47menu_air / c47menu_air_test. Test: MSG_PICKUPITEM at release = trophy; after 3 s on the ground = none.

## Second Wind: what was and was not verified (2026-12-03, later)
Added counters to the zone hook (c47menu_sw_test 4 = zone calls on the hero, 10+z = results seen). A real run (47 3 m from an unalerted
Blue Lotus guard, invisible off, 60 s) produced no shots at all, so the zone hook's real behaviour is STILL unverified; a real
test needs aimed shots (tests/test_lure.py aim) at an NPC head. On a playtest read c47menu_sw (heads) while shooting guards.
