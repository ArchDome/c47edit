# Pointer and buffer audit of the plugins (2026-12-24)

Branch worktree-agent-a7465d4a045a2a542, base a6725e7b. Looked for crashes of the hints.rs kind (a46100e9): memory
scanners, kept engine pointers, worker-thread writes, unbounded file data. All source of c47menu, c47gfx, c47turn, c47hud,
c47load, common and hello32 was read. **No game was run**: every trigger below is from reading, except the PNG one.

`ok()` only says "readable memory". A freed object stays readable most of the time, so a kept pointer needs its vtable
(or its ref resolved again) before a write or a vfunc call. The panic handler is an endless loop in every plugin: an
index out of bounds is a frozen game, not a crash report.

## Fixed (one commit each)

| File:line (after the fix) | Trigger | Effect | Commit | Existing tests that run the code |
|---|---|---|---|---|
| c47gfx png.rs:175, 180 | a damaged PNG in the texture folder (chunk length near 4 GB; TextureReplace=1) | bounds sum wraps in 32 bits: access violation, or an endless loop | 4e25fbfb | test_texrep |
| c47gfx post.rs:655 | a damaged LutFile bmp (data offset near 4 GB) | index panic = frozen game | 165aab4b | test_post_fx |
| menu.rs:316 slide_tick | Left / Right on an options slider, menu closed within ~100 ms or with the key held | worker writes 8 bytes into the freed menu root | ac6b07f6 | test_menu_keys, test_options_menus |
| laptop.rs:221 map_page (anchor, hand click, pad) | wheel, stick, trigger or the automatic hand click within 400 ms of leaving the map | writes into, or an engine call on, the freed page | ca788879 | test_map_zoom_anchor, test_map_pad, test_map_hand |
| wheel.rs:156 | the item list changes while the weapon wheel is held (not confirmed that the game rebuilds it then) | vfunc call on a freed row button | cb7d07f9 | test_weapon_wheel |
| checkpoint.rs:1332, 1345 | a body freed between load step 1 and 2 (500 ms or more) | reads a page that is gone | 0f8e7f66 | test_saves_dead, test_saves_bodies |
| options.rs:258, 496, 1178 | the options screen goes away with one of our pages open (which route does that is not established) | the next page_close calls vfuncs on freed controls; a row index past the end freezes the game | 7578656b | test_options_pages, test_options_pad |
| disarm.rs:373 | a gun shot out of a guard's hand is removed within 15 s | vfunc call on the freed item | 2a50fde0 | test_disarm |
| dual_buy.rs:111 live_box | the Equipment page is made again with its state object at the old address | vfunc calls on freed labels | 3d024f1c | test_shop_menu_fixes |
| elevator.rs:115 ragdoll | a body is dragged and dropped, then removed, then 47 takes a lift | vfunc call on the freed body | 5a2345cc | test_elevator_body_ride |
| cheats.rs:192 bn_named | "gobananas" on, level change, cheat off | old values written into whatever took a slide's place | 8685ec52 | test_banana_cheat |
| npc_collide.rs:89 live | a character freed between two refreshes (30 frames) | reads a page that is gone | a6bf54af | test_npc_collision |
| ragdoll_pose.rs:77 ragdoll_of | a load with dead bodies, then a restart or another load within 1.5 s | vfunc call on a freed character, then possibly particle writes | cd18adf1 | test_saves_ragdoll |
| secure_gun.rs:278 | a restart or reload while a guard carries a gun, with 47 back at the same address | reads the freed guard; three floats written into the old gun every frame | 2795fc27 | test_throw_secure |

The listed tests run the changed code on its normal path (they would show a break). None of them makes the trigger happen.

PNG proof (no game): the old and new png.rs built as i686 DLLs and called from 32-bit PowerShell with 4 files. Old: good
file decoded, IDAT length 0xfffffff0 = AccessViolationException, tEXt length 0xfffffff4 = still looping after 20 s. New:
good file decoded the same, both damaged ones refused.

Still open after the menu / laptop fixes: slide_tick and map_pad run on the worker, so the game thread can free the
object between the check and the write. The window is now a few instructions, before it was 100-400 ms.

## Not fixed: owned by another lane, or needs more facts

| File:line | What | Why it is only reported |
|---|---|---|
| playtest.rs:611 pb_copy (death) | its thread reads the mapped pixel buffer for some ms every 2 s; if the GL context is destroyed meanwhile (display mode change) the mapping is gone: access violation. pb_step only looks at the context when the copy is done | owned; only with PlaytestDebug |
| saves.rs:2132, 2136 guard_state (saves) | copies the new state name into a 64-byte array before the `< 64` check: a PatrolOfficer / PatrolSoldier class name of 49+ characters panics = frozen game | owned; no such name seen |
| saves.rs:2258 doors_scan / 2313 door_restore (saves), keyhole.rs doors_scan / geom_world:186 | the heap scan does not skip its own stack or freed blocks; a hit needs a door vtable, a status <= 3 and a readable geometry, then the door's (saves) or geometry's (keyhole) vfunc is called | no concrete false hit found; checking the geometry's vtable needs its value from a run (c47menu_keyhole[29] has it) |
| first_person.rs dd_apply (fp) | the kept camera is checked by name ("MouseConCam"), not by vtable, before an 8-byte write at +0x186 | owned; the name makes a wrong hit unlikely |
| hints.rs mf_text (after a46100e9) | tests `total > room` but writes total + 1 bytes; one byte too many if the block's room counts the NUL and the key name makes it exactly full | room value not read in a run; `>=` is the safe test |
| hints.rs scan (after a46100e9) | skips its own stack, not the other threads' | a copy of the text on another thread's stack was not found |
| items.rs qi_tick stop() | QI_REQ stays set when the 3 s limit ends phase 6; needs the item menu to take 2.5 s to open and then close within a frame | too thin to call real |
| throw_any.rs fly_frame / kf_frame | thrown item and its rigid body used for 3-5 s after readability checks only | no way found for the item to go in that time with the same 47 |
| death_music.rs wav_ms, loadscreen.rs st_load | trust the chunk sizes of DeathJingle.wav / LoadScreen.wav | our own files; only a damaged copy reads past the buffer |
| c47turn lib.rs rd_restore | smoothing slots keyed by body address: after a restart a new body at the same address could jump once | not a crash |

Scanners checked and fine: c47turn nearest_body (region + vtable), every for_objects user (the engine's own object table),
hints.rs with a46100e9 merged. Plugin statics are image memory, which the scanners that ask for private memory skip.

## Checks
- `python tools/build_plugins.py`: all 5 build. `python tools/lint_plugins.py --quiet`: same 22 lines before and after.
- test_lint_plugins PASS; test_plugin_units PASS (with C47_GAME set to the main TEST install, for its .c47tt file).
- test_signatures not run: it starts the game. No new engine function is called (disarm.rs uses its own RESOLVE again).

## Next
Merge a46100e9 (branch a3-wine-saves) as well: it is not in this branch. Then run the tests in the table once in the
Linux lanes, test_menu_keys, test_map_pad, test_saves_dead and test_disarm first (features that are on by default).
