# a2-live-map-2: the live map, read again against join13 (2027-01-01)

Branch a2-live-map-2, from a2-live-map fc6918771. It has this page and nothing else. No game was run and nothing was built.
I read the plan (tasks/notes/a2-live-map/PLAN.md, 2026-12-27), the Owner's wish (C47-comms/live-map.md) and today's code in
the join13 tree (C47-a2-join13, 75fae6995, read only).
None of the a2-live-map code is in join13. lm_pure.rs, live_map.rs, tools/live_map_floors.py and the live_map switch exist
only on that branch, and they have never been compiled.

## What still holds

- Way (b) is still the only way. The stock laptop is a scene of its own, and only the top scene runs. Our overlay still
  draws over the running mission every frame. The drawer list is one line in overlay.rs ov_swap (line 416 today). Today
  more than 40 drawers run there, the item wheel, radio, paper and stats page among them.
- The floors are still boxes in the level's own world x / z (map_full.rs and map_pure.rs are in join13, as switch map_whole).
- The helpers for roles still exist: footstep_turn.rs is_guard, rating.rs is_target, dead = byte +0x76e (rating.rs poll_dead),
  sedative.rs world_spot, menu.rs for_objects. There is also for_objects_span, which scans the table in parts.
- "Found" can still be read from the script counters RR_StSpot / RR_StWit / RR_StAlarm with suspicion.rs scene_int, as
  mess.rs does. 47's health is still at hero +0x3024 (restart.rs).
- The Professional rule stands: the plain map and 47 only. Nothing pauses on any difficulty.
- The pure rules in lm_pure.rs (marks, key rows, world to panel, floors table, must_close) still fit. They only need a compiler.
- The cost reading holds: scan the objects 4 times a second while the map is open, never while it is shut.

## What is old

- Keys on the pad. The plan says "D-pad down = ShowMap". It is not, today. Old layout: Map has no button by default
  (pad_game.rs CTRLS, Map = 0), and D-pad down is "Menu / list down". New layout (pad_layout.rs, tasks/notes/pad-1228.md):
  View tap = "Map and laptop", D-pad up = time x4 / x8, D-pad down = list down / fire mode. So the pad's map button is
  View in the new layout and none in the old one.
  The header of pad_game.rs still says D-pad down = ShowMap. That line is stale.
- The keyboard map key is still ShowMap from Hitman.cfg (M). lappage.rs map_redirect still turns it into the laptop's map
  page. ShowMap can now have a second key (second_key.rs). That key arrives as the first key before map_redirect, so
  nothing extra is needed for it.
- Three hooks in the plan are now in hands-off files:
  - window.rs (the key hook next to map_redirect): hands off since 12-28.
  - load_lock.rs (the "input lock" for key polls): hands off, because A3 is mending a stray Esc there.
  - pad_game.rs (stopping the pad while the map is open): hands off since 12-28.
  So "47 frozen" (plan section 2, points 1, 3 and 5) cannot be built now. It has to go to A3 as a written proposal.
- The item wheel (item_wheel.rs) is new. It already does part of plan point 4 for its own use: while it is up, the mouse
  points and 47 does not turn (iw_msg puts back the engine's mouse sums at sysinterface +0xa95 / +0xa99). Its
  free_to_open list is also new: no laptop or desk, no menu pointer, no cut scene, not dead, no context menu, no load,
  and no page up (pad_layout.rs page_up). The live map should be allowed to open on exactly those terms.
- New pages that must close the map, or keep it shut: the newspaper (paper.rs), the rating panel and the rating as
  page 2 of the debriefing laptop (rating_laptop.rs), the desk, the film player and the respawn question. page_up()
  covers all five. The rating is not a mission page, so the map never shows on the debriefing.
- 16:9 text now goes through overlay_fit_pure.rs (lines wider than the screen used to vanish). The key's words should use it.
- The plan's line numbers in overlay.rs, lappage.rs and window.rs have moved. The functions are the same.

## The smallest first step that is playable alone

Switch: live_map (ships "no"). Label in c47rr_labels.py: "Live map" (8 letters). Help text (110 letters): "The map key shows
everyone where they are now. The game runs on; moving closes it. Professional shows only 47."

What the player sees:
- In a mission (not the briefing, not the hideout), the map key (M, its second key, or View on the pad's new layout)
  opens a dark panel over the running game. It does not open the stock laptop. Guards keep walking and the clock keeps
  running.
- The panel shows 47's floor only: that floor's box from [LiveMap], a 10 m grid, north up, the same scale both ways (4:3
  and 16:9).
- 47 is a white arrow. Civilians are blue circles, guards amber triangles, targets red stars, bodies grey crosses and a dead
  target a red cross. A key in the corner explains only the marks shown. Professional: 47 and the key row "You", nobody else.
- Who is on "his floor" in step 1: anyone within 2.5 m of 47's height. This needs no floor heights (the plan's TOPS are
  still guesses). The box comes from the floor whose x / z box holds 47.
- The map key again closes it.

What ends by itself (checked every frame, lm_pure.rs must_close plus one new rule):
- 47 moves more than 50 cm from where he opened it. This is how step 1 keeps "47 stands still" without holding any key:
  walking closes the map.
- 47's health goes down, or 47 dies.
- RR_StSpot, RR_StWit or RR_StAlarm goes up (seen, recognised, alarm).
- Anything on the item wheel's list: laptop, a menu pointer, a cut scene, a load, the context menu, or a page.

Files it builds on:
- From a2-live-map (cherry-pick 4af26f67, eac61053, 64368683, ff6b7bc8, then compile them for the first time): lm_pure.rs,
  live_map.rs, tools/live_map_floors.py, the switch in features.ini, build_mod.py, c47rr_labels.py, and the
  test_plugin_units.py row.
- In join13: lappage.rs map_redirect (this is the key, see below), overlay.rs ov_swap (one drawer call), sedative.rs
  world_spot, footstep_turn.rs is_guard, rating.rs is_target and +0x76e, menu.rs for_objects_span, suspicion.rs
  scene_int, pad_layout.rs page_up, respawn.rs rp_difficulty_now, overlay_fit_pure.rs.

What is new:
- lm_pure.rs: near(y47, y, 250) for the height band, and moved(open spot, now, 50) added to must_close. Both get unit tests.
- live_map.rs: lm_key (open / close), lm_frame (the 250 ms scan into a list of up to 128 men with role and dead flag,
  and the close rules), lm_draw (panel, grid, box, marks, key). Test export c47menu_live_map: open count, close reason,
  marks drawn per kind.
- lappage.rs map_redirect: while live_map is on and we are in a mission, a first press of the map key goes to lm_key. The
  game then gets the key back with scan code 0, so the stock map does not open. This is one call at the top of
  map_redirect, and window.rs stays untouched. That a keyless key does nothing in the game is a reading
  (lappage.rs line 137 and camera.rs cam_key). The game row checks it.
- No new engine call, so test_signatures --static has no new row.

Known gaps in step 1 (said in the note, not hidden):
- Mouse clicks still reach the game, so 47 can fire while the map is open. A shot that is heard closes the map through
  the counters.
- The mouse still turns 47. Turning does not move him, so the map stays open.

Static (about 1 minute): test_plugin_units (lm_pure.rs rows, including near and moved, RED before the new code), and a
new tools/tests/test_live_map_static.py that checks:
- live_map = no in features.ini, with a label of at most 45 letters and help of at most 130 letters;
- map_redirect calls lm_key before anything else;
- lm_draw is in ov_swap's drawer list;
- window.rs, load_lock.rs and pad_game.rs have no live_map line;
- every level with a laptop map has a [LiveMap] row.
Also run test_features_help, lint_tests, test_fresh_paths_static and test_run_statics_static. The new row goes just before
test_rack_pick_static.py.

Game row for A3 (tools/tests/test_live_map.py, about 6 minutes: two loads of C1_4, Normal and Professional). It uses
f5_lib for the difficulty, curtain_lib for the load, and void_lib when nothing happens.
- Normal: post the map key. Open count goes to 1, and laptop_up stays false.
- Over 3 s, at least one guard and one civilian mark are drawn, the mission clock moves at least 2.5 s, and a walking
  guard's spot moves.
- Post W for 1 s. The map closes with reason "moved".
- Professional: open it. 0 people marks, 1 mark for 47.

## The next two steps

2. Hold 47 for real, instead of closing when he moves: eat the move and fire keys and the pad, and zero the mouse sums as
   item_wheel.rs does. This needs one line each in window.rs, load_lock.rs and pad_game.rs, as a proposal to A3 because
   those files are hands off. The pad's LB / RB and PgUp / PgDn then step floors.
3. Real floors, then pictures: measure the floor heights per level with levelmap --live on the PC. Then draw each floor's
   own picture from the player's laptop files (plan phase 2).

## Proven / not proven

Proven by reading join13:
- None of the live map is in join13.
- The pad's map button has moved (View in the new layout, none in the old one).
- window.rs, load_lock.rs and pad_game.rs are hands off, so the plan's "hold 47" cannot be built now.
- The item wheel already keeps 47 from turning while it is up, and it has the list of times it may open.
- page_up() covers the new pages.
- The role, dead, spot and counter helpers the plan names still exist.

Not proven:
- That lm_pure.rs and live_map.rs compile. They never have.
- That a keyless key does nothing in the game.
- The 2.5 m height band on stairs and in C1_3's "Inside" box.
- The cost per frame.
- Anything on screen. Only a game run can show the panel, the marks moving, the map closing when 47 walks, and the
  stock laptop staying shut.
