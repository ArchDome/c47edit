# c14-all: Lee Hong's mission, all branches joined (2026-12-25)

Trial branch from main 8b68703e. Not for main.

## State 12-25, 19:20 (for pt-1226). No full build of this commit yet: the games ran on the first build with C1_4 patched in place and new plugins.
Passed in the game: own_car_exit (car, boat, after a save and a load); test_saves_c1_4 and test_saves_waiters on this plugin; escort over a load.
Switched off in features.ini, not proven:
- lei_gate: mended 20:30 and proven, see its commit (the switch goes on with it).
- basement_shift, basement_way: the change itself runs. With the coin only one man had turned when 47 went in, he was seen. With one man dead the test
  fails too. The way in and a save during a change have not run.
- house_stays_open: mended (67f561d7: nobody locks the house at all), test_house_open passes. F5 wrote no save there because the guards had shot 47.
- garden_route, mansion_patrols, dual_pistols, coin, wall_blood: their game tests have not run on this branch.
End screen: 91cce340 (Enter after a save, F5/F6/F9 over it, a dead 47); test_end_screen_shot passes as a whole (shot, dead, save, late).
No switch, open: world-spot, frisk-new-guns, bodies-room and
  a3-agfix changes: their game tests have not run here.
Left out for good: fbbc2e94 (loads, every character in every level). Smith alone is mended instead (smith-wake): his waiting state sleeps in
  quarter seconds, was one Sleep(100). After a load on his run he is off after 0.5 s (was 92 s), out of the front door after 28 s.
  The NaN position in test_saves_waiters was not fbbc2e94's fault but the test's: tc.move gave a living man bytes that are no rotation (+0x8c4).
  With fbbc2e94 0 of 3 runs, without it 1 of 3 had it; without any load, placed that way, both waiters had it within a few tries. tc.move mended.

Merge order (tips): owner-1225 e0382420, dual-2x 0297c1c3, coin-shop 087b28fa, wall-blood 155e1102, footstep-turn 0abeae97,
mansion-patrols c22c00f4, garden-route 37166dbe, world-spot 47cc342a, lei-gate 6a0c61b8, basement-shift ffb8b332,
then a3-agfix da186669, owner-1225 03958d47, cut-door-notice 5045ad68,
frisk-new-guns e8646dfc, scene-refs 242faad1 (test_plugin_units.py: both lists kept), bodies-room 3baae384. disarm-room is left out: the owner's A/B pick first.

## Clashes
- dual_buy.rs `entry` (dual-2x, coin-shop): dual-2x's version, it has the export coin-shop needs and the live-page check.
- test_plugin_units.py (docstring, FILES), test_signatures.py: every branch's entries kept.
- gsc_check.py joined by itself; both new rules work (test_script_refs has one more plant: an expression as an argument).
- a3-agfix: dual_buy.rs keeps dual-2x's side (a3's reset is in a hand-over function that dual-2x took out; its page build and close already
  start each laptop clean); playtest.rs keeps world-spot's line (the same reading); test_plugin_units.py keeps both lists.

## What the merge does not show
1. Done: footstep-turn 0abeae97 has RRPatrol and RRWay on its list, wall-blood 155e1102 the label. Every calm state of the rounds is
   there (Guard, RunRoute, RRPatrol, RRWay, Patrol, Idle); RRShift is left out on purpose.
2. The engine hangs a character, 47 too, under the room he stands in; the group's +8 is his spot in that room. Rooms off the origin: C3_1 120,
   C5_1 55, C1_4 26, C2_1 20, C5_2 10, C4_3 7. a3-agfix has the change for coin, knives, radio (one place) and secure_gun; hunt.rs and
   the second place in radio.rs are in 56f1a77f here (picks onto world-spot). throw_any.rs is not touched: the owner picks first.
   hunt.rs: 47's heard steps, the flank points and who is called were wrong by the room's offset. radio.rs: the men of C4_3's lab.
3. furniture_break stopped the C1_4 build once the armory was on too (old fault, in main as well): fixed in c30b14bd.
4. street_civilians: man 1 passes 2.1 m from the car's side now (0.4 m), 1.6 m from its exit box. Men 2, 3, 4: 44, 19 and 25 m from the car;
   Lei's run 37 m or more; the moved roadblock 15 m or more (man 4; the sign 4.3 m from man 3 stands at the west end, not moved).

## The guard switches of the preset with the quiet ways (read in the scripts of the whole preset, no game)
door_notice (guards come to an opened door) would have broken the guard change and the front way out; the owner cut it on 12-25, removed for good.
alert_levels, enforcers_all: only a disguised 47; in his suit both clear themselves. Suspicion rises 1.4 / 2 times as fast after a found body. In the dress of
the Red Dragon: walking within 4 m of the door guard in his sight for 5 s is seen through. In the house two such checks run side by side (enforcers' own and this one).
notoriety can start a mission at alert level 1 (from 50 points).
witness_reports: only a gun out while disguised; Lee Hong, Smith and the guards are not civilians.

Looked at before, nothing found: new rounds against new or moved objects (nearest 3.1 m, dock guard to rock 2), Lei's run and 47's way
through her gate, garden jumps and no-go boxes, car (Smith's way 51 m off).

## Static checks on the joined tree
cargo check of the five plugins (passes on f6edda18, everything merged), the patch chain of C1_4 (nothing left out, also with the whole playtest preset), uv2_overruns 0, level check 0, script checker nothing new.
Need a build: test_alert_levels, test_game_clock, test_keys_page, test_playtest_preset, test_script_refs, test_handmade_groups.

## First build: the list, in this order
From this worktree, low priority, one game at a time, only while no ship.lock is held. A step that fails stops the list, unless it says otherwise.
"Note" = the numbered game steps in that branch's own note; clips always last, after everything here.

A. No game
 1. cargo check: done on f6edda18. `python tools/build_plugins.py`;
    afterwards `git checkout mod/assets/dsoal/c47load.dll`.
 2. `python tools/build_mod.py` with features.ini as it is (the branches' switches are on there; the preset comes in F).
 3. `python tools/re/compile_check.py C1_HongKong/C1_4.zip --errors`, then C4_1, C5_2, C3_1, C5_1 (a3-agfix changed scripts there): MISSING = 0.
 4. The six tests above that need a build, test_plugin_units, test_signatures, `test_own_car.py --static`, `test_house_open.py --static`.

B. The ways the owner will play; each needs the one before
 5. `test_basement_shift.py run`, `watch`, `coin` (under 3 s to spare: raise LOOK), then `nocoin early dead smith`, `wayin waystay wayout`, `save`.
 6. `test_mansion_patrols.py`, then `--entrance front`, then `--stock` (must FAIL).
 7. test_house_open, test_own_car, test_mansion_patrols_saves, then the probe (mansion-patrols note, step 6).
    Saves (scene-refs, bodies-room): test_saves_scene, test_saves_c1_4, test_escort, test_no_false_trespass, test_smith_escape, test_saves_ragdoll, _bodies, _special_bodies, _dead.
    Not covered by any test, to write: F5 while Smith runs, F9: RR_SmithRef is his new number, the guards shoot and he gets out, no guard change starts meanwhile;
    F5 while a guard escorts 47 (RREscortFollow), F9: RR_Escorter is that guard's new number, 0 once he is done, and the next trespass is warned about again.
 8. Again with the guards' ears: `test_basement_shift.py coin wayin wayout --sound`, `test_mansion_patrols.py --sound`. The plain runs have no Sound.dll, and then
    no guard hears 47 at all. The record and the walk are two games: with sound on the men may drift off the record; the test prints how far.

C. The other branches in this level (each: own tests, then `--stock` where it has one, must FAIL)
 9. test_lei_gate: `way`, `lei`, `sneak`, `grid` (lei-gate note 2 to 6).
10. test_garden_route (garden-route note 1 to 4).
11. test_street_civilians (man 1's new way past the car; needs street_civilians on: F, if this build has it off).

D. Shop, coin, blood, world spots
12. dual-2x note 1 to 6, coin-shop note 2 to 4.
13. wall-blood note 1 to 7.
14. suspicion_world_spot, playtest_world_spot, then world-spot note 2 to 4; test_drag_centerroom.
15. a3-agfix note, "To run when games are allowed".

E. Steps that turn guards
16. `test_footstep_turn.py --owner` (its `rounds` part works on this branch only), test_footstep_turn_save.

F. The owner's set
17. Build with the preset playtest023. compile_check of all 13 levels.
    Searches: test_patdown and test_c5_swat_ids as they are, then each with a GunSilverballer and a GunHardBaller2 in 47's pockets: does
    Item.GetRef find a cloned gun by its new name? (frisk-new-guns note; needs this build. If not, both searches miss them as before.)
18. Repeat 5 (`coin wayin wayout --sound`), 6 (`--sound`), 7, 11, test_furniture_break, test_furniture_shatter.
19. Together, no test yet, by hand or a short script: save / load in the middle of the guard change and with Lei's gate open; the dock guard while 47 crosses the
    rocks; after Lee Hong's death out by the doors, the car, the boat; 2x pistols and the coin on one shop page; a guard who picks up a loose gun (the
    checker finds no crouch_down / crouch_up clip in this level); the four RRColleague / RRAlert lines shown as text, not as keys.
20. `run_all.py` in full.

footstep_turn is on in the preset (lead, 12-25), not in fewer_extras. basement_door_attack stays off: the owner has the question. All other new switches of these
branches are on in features.ini.
