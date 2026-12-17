# saves-solid (branch saves-solid, from main abd9110) - "saves remember everything a player relies on"

Owner (2026-12-08, playtest 020 on hold): "its important that the next one is able to iron out this body bug. Saves
need to remember this properly. Its important that all the essential gameplay elements are still intact after each
save." Goals in order: 1 bodies (real ragdolls after a load), 2 held item, 3 the audit below. Each fix: a muted test
that passes 3x alone, 47 kept alive (test_checkpoint.keep_alive).

## HANDOFF - latest first (2026-12-09 ~06:00; coordinator: done + reported by 2026-12-09 15:00, playtest 020 at 21:00)
- FINAL BUILD (790c1e2): test_syringe_sleep_saves PASS (c51_final; 3/3 on cde40cd: c51_rr3..5), test_saves_held 3/3 solo,
  test_saves_special_bodies / _dead / _drag / _ammo / _respawn PASS once each (fin_*.log). RUN SAVES TESTS ONE AT A TIME
  (shared <game>\C47Saves). Owner list done except: clip ammo (not saved), crouch untested.
- RESULTS: test_saves_special_bodies 3/3 PASS on the final test (solid/sb_rep3..5.log; rep1 failed only on the
  test's own re-drag check, fixed). test_saves_held (new; Uzi / fibre wire / nothing in hand, 3 loads) 3/3 PASS
  (held2..4) - the held item needed no fix. Commits 7dcb254, 9d1823e.
- BUG FOUND (finishing a sleeper after a load never worked): the load lays every dead body in Being.SleepForEver,
  whose handler swallows every event, so 47's shot never reached the script (rr_sleep's after-load check sat in
  the MAIN ProjectileHit handler). A sedated TARGET could then never be finished -> mission stuck. Fix:
  checkpoint.rs sleeper_state(): a body whose name is in the sedated list goes to Being.RRSedated (from lay_dead
  and again from saves.rs sv_place_living after extra_restore gives the names back); rr_sleep.py's RRSedated takes
  the hit when RR_SedFinish == 1 (sd_hit sets it for a sleeper known by name). Counter c47menu_ck_sleepers.
  NEEDS build_mod for the level patch (rr_sleep.py changed).
- test_syringe_sleep_saves gun_hit: the weapon ref of the held gun = Item+0xb9 (Item vfunc 0x4c0 0fdacee0 resolves
  it; the shot routine 0fdb0220 asks the item for it). Hero vfunc 0x4c0 is NOT a getter (a call ended the game).

## HANDOFF (2026-12-09 ~03:00)
- STRIPPED bodies were not saved (a load dressed them again). Now: ck_capture marks a dead body whose dress is
  "Nude" in Dead.name[47] (STRIPPED_AT; no format change), and load step 2 sends it the engine's MSG_ChangeNude
  (TLO vfunc 0x268(id, 0, 0); its handler ~0fdf34d0 dresses it Nude + removes its TakeClothes entry). Counter
  c47menu_ck_nude (saved | stripped again << 16). Probe: tools/scratch/nude_probe.py.
- New tools/tests/test_saves_special_bodies.py (C1_2): DRAGGED (F5 while 47 drags; afterwards moved 2.5 m), STRIPPED
  (47 in its outfit, body nude), CLOSET (in C1-4_Storage07 behind Door2_01: room x -500..0, door plane x = -490;
  scratch/closet_probe2.py). First full run PASS (solid/sb3.log); 3x runs: solid/sb_rep1..3.log.
- test_syringe_sleep_saves: the finishing shot is now a check (8 checks): gun_hit() sends ProjectileHit from 47
  with his held gun and a ray-hit record (+0 start, +0xc dir*8000, +0x2c point) through the TLO handler 0fdf34d0
  (the bullet path after collision; sedative.rs's hook sits in it); pass = RRSEDKILL + Dead + rating kills +1.
  --aim tries an aimed sweep first. Logs solid/c51_fin*.log.

## HANDOFF (2026-12-09 ~01:00)
- Done since 20:20 (commits 8cd5ff0, abbde21, 3ef0627): C5_1 load CRASH fixed (rating.rs read a null sedated
  pointer every frame after a load); restart that skips the "restart?" box no longer stalls; loads skip a skippable
  intro cutscene before the replay; AMMO: SMG / rifle / shotgun / sniper reserves no longer lost on a load (new
  test_saves_ammo PASS 3/3). test_syringe_sleep_saves: the finishing shot after the load is opt-in (--finish; the
  aimed shot is unreliable headless); its other 6 checks are the pass bar - 3x run pending (c51_rep*.log).
- Open: clip ammo not saved (a drawn gun reloads from the reserve after a load: one clip lost per load);
  test_syringe_sleep_saves --finish (aim at the ragdoll); then milestone 1 special bodies (dragged at the save,
  closets, stripped + disguise), milestone 2 held item, milestone 3 audit. (old-abd9110 worktree removed.)

## HANDOFF (2026-12-08 ~20:20, branch saves-solid, worktree J:\GameDev\C47-wt\saves-dead)
- Committed on saves-solid (see git log): bodies are saved by their WORLD spot (checkpoint.rs ck_capture: vfunc
  0x190, `c47menu_ck_world`); saved ragdoll poses ON by default (ini SavesRagdollPose=1 and the code default 1 -
  tests load the plugin from mod/assets/plugins where there is no ini, so CODE defaults are what tests run);
  ragdoll_pose MAX_OFF 3 m -> 30 m; delayed ragdoll (LAY) default OFF, its fallback places at the world spot.
- Results on that build (alone, once each): test_saves_drag PASS (both bodies 0 cm from the save, real ragdolls,
  dragged 156 / 23 cm - HallRoomCorr4 lies against a wall), test_saves_dead PASS, test_saves_ragdoll PASS,
  test_saves_uzis PASS (no crash, Uzi in hand, roof bodies still at y 800), test_saves_bodies PASS (earlier build).
- 3x alone on d72faf8: test_saves_drag, _dead, _uzis, _ragdoll PASS 12 of 12 (solid/x1..x3-*.log).
- NEXT (milestone 1): the special bodies: one 47 is
  dragging at the save, bodies in closets, stripped bodies (+ disguise kept), sedated (test_syringe_sleep_saves -
  its baseline run lost the game during a C5_1 load: look at that crash). Then milestone 2 (held item: ck_held 1 =
  already in hand; the earlier loss was at ragdoll formation - recheck now), milestone 3 (audit table below).
- Baseline (main abd9110 build, before these fixes): bodies, doors, members, poison_dinner, alert, c1_4, c1_4_flags,
  scene, many_items PASS; ragdoll FAIL (now PASS); syringe_sleep_saves game lost in a C5_1 load; respawn FAIL and
  saves / giveall_uzi / item_menu / no_dialog_save broken by my mid-run rebuild (re-run them).
- Re-run on ced6a31 (alone): test_saves_respawn, test_saves, test_saves_giveall_uzi, test_saves_item_menu,
  test_saves_no_dialog_save PASS. test_syringe_sleep_saves: the game process is lost during the C5_1 load again
  (2 of 2 runs; "read error 299" while waiting for the load) - a REAL crash, next to chase (sedated bodies + C5_1).
- **C5_1 crash (coordinator step 1), 2026-12-08 ~21:00:** NOT from today's work - test_syringe_sleep_saves loses
  the game with the abd9110 plugin too (env C47_TEST_ASI=J:\GameDev\C47-wt\solid\c47menu-abd9110.asi, built in the
  temp worktree J:\GameDev\C47-wt\old-abd9110 - remove it with `git worktree remove` when done). Without a debugger
  the game dies when the replay starts after the briefing (restart 0x1a0300, checkpoint 0x20000000). With the crash
  catcher forced (C47_CRASHLOG=1 C47_REMOTE_CRASHLOG=1) it does NOT crash but the load never finishes: the restart
  sits at phase 0x..0102 for 2+ min (checkpoint 0x10000000, loads 0 -> 0, err 128, buttons "InvNothing"), so the
  sedated patient isn't asleep after it. Next: why the C5_1 restart stalls / crashes at the replay - try the same
  F6 save + load in C5_1 WITHOUT the syringe / sleep level patch (is it C5_1 itself, or the patched being.sdl?),
  then the sedated restore (sedative.rs) on its own.
- **C5_1 bisect, ~21:40** (test_syringe_sleep_saves new options: --plain = unpatched level, nobody sedated;
  --nosed = patched level, nobody sedated; logs tools/test-results/c51_*.log):
  --plain: load finishes (power -> "restart?" box -> OK -> replay), game alive. --nosed: STALL with nobody sedated,
  so it is not the sedated restore and not the pose code. Cause: the plugin's power press on the laptop went
  straight into the fresh mission with no "restart?" box; restart.rs sat in state 2 waiting for an OK that never
  came, checkpoint phase 1 kept pressing power (Esc) every 4 s into the running mission, and the replay never ran.
  Fix (checkpoint.rs ck_tick phase 1): a new living 47 with no laptop / menu up while restart.rs waits for OK =
  restarted -> phase 2 (replay); power is only re-pressed while a laptop is up. Counter: c47menu_ck_repower >> 16.
- **The real C5_1 CRASH (8cd5ff0):** with a sedated character the game died as the replay started (restart done,
  checkpoint phase 2). rating.rs (Rating is on by default) runs rt_stats every frame and counted sedated characters
  through group_name(ptr); a load restores the sedated list by NAME with ptr 0 -> group_name(0) read 0x44 -> crash.
  Same code in abd9110. Fix: sd_each_name (rating counts by the stored names), group_name refuses ptr < 0x10000.
  After it: no crash, the patient is asleep after the load (dead flag + sedated 1), the syringe back in hand
  (ck_held 3). In the real game: any load of a save made while someone was sedated would have crashed.
- Open in that test: (1) after the load the item bar (PageDown) never showed in 40 presses (rows empty) - probing
  (syringe_saves_itembar.png); (2) the finishing-hit step: the synthetic hit needs a type 5/6 weapon ref and none
  is found after the load (a non-weapon ref crashed the game - never pass one); now a real aimed shot with a gun,
  which needs the item bar.
- **Intro cutscene after a load (abbde21):** the item bar "never up" was C5_1's intro playing over the restored
  mission. Loads now skip a skippable cutscene (DropCutSequence held ~150 ms) and hold the replay till it ends.
- **AMMO LOST ON EVERY LOAD (found ~23:30, test_saves_ammo.py, C1_4):** reserves of SMGs / rifles / shotguns / sniper
  come back 0 (Uzi 79 -> 0, M16 71 -> 0 ...); pistols kept (PistolAmmo is in the laptop loadout). The reserve of a
  gun class lives in its ammo item (AmmoSMG, AmmoRifle556, AmmoRifle762, AmmoShotgun, AmmoSniperRifle): probe
  (tools/scratch/ammo_pool_probe.py) - AmmoSMG removed -> Uzi reads 0 and setting it to 50 does nothing. The load
  re-adds "Ammonition" (the ONE template all ammo models share) - which makes nothing. FIXED 3ef0627: ck_ammo makes
  the pool again with MSG_ADDITEMTOINVENTORY(ref of the ammo MODEL child, 0) when a gun's reserve does not stick
  (tries each Ammonition child). test_saves_ammo PASS (all reserves back, 47 fires after the load).
  Also: the held gun's clip is not saved; drawing it after the load reloads from the reserve (Hardballer 37 -> 30).
- Logs: J:\GameDev\C47-wt\solid\. Never build while a test runs (the copy fails, the install breaks).

## What a save holds today (saves.rs header, VERSION 6)
47: position, facing, health, armour, outfit, inventory + reserve ammo, held item (HELD_TAG in the checkpoint).
Dead characters: name, body spot + rotation; optional ragdoll particles (ragdoll_pose.rs, ini SavesRagdollPose, off).
Living characters: position, facing, script state (64 bytes), script members, script time.
World: doors (open / locked), world items (template, parent, position), scene values (Com.Set/GetSceneInt/Float).

## Milestone 1 - bodies
### Findings
- **Fall-through cause (measured):** a ragdoll's particles collide only with world faces a global query gathers for
  the box around them (HitmanDlc CPS step 0fe63ff0 -> "find faces" 0fe60d40 -> collector at CPS+0x5d, query via the
  world root's vfunc 0x3d8 -> 0fd6e770, which goes through the root's spatial index at +0xa4; objects with +0x3c
  & 0x400 or without the mask bits 0x800001 are skipped). No per-character room pointer is involved. After a load
  the C1_4 basement body's collector holds an EMPTY face list (count 0) while the lobby body's holds 2: the query
  finds no floor there, so the body falls. (test_saves_drag --faces, solid/faces.log.)
- Scene flags before the save vs after the load (test_saves_drag --flags): ~100 objects differ; level geometry
  (Floor_676, Floor_40, Stairs_01, walls, Portal_04, doors D1#5 / D2#5) gains bit 0x2000000; room objects
  (C1-4_Corridor03 0x1d88.. -> 0x1188.., C1-4_MensRoom ...) change their 0x0c000000 bits (visibility, by where 47 is).
- **The real cause of the basement "fall-through": the save stored the wrong spot.** The body's group lies under a
  parent group: AsianBodyguard_sf_strg_HallRoomCorr4 @ (401, -540, 145) <- CenterRoom @ (2000, 550, 800) <-
  C1-4_HallRoom @ 0. Before the save its ragdoll lies at world (2463, ~10, 959) on the ground floor (particles y
  6..15). ck_capture saved the group's +8 (its position in the PARENT) and the load placed it in world space:
  5.5 m under any floor, so the collector found nothing and it fell. Living characters were already captured the
  right way (vfunc 0x190 -> the pair vfunc 0x5a0 takes). Fix: bodies too (checkpoint.rs ck_capture,
  `c47menu_ck_world` counts them). The lobby body's parent C1-4_Lobby is at the origin - why it always worked.
- With the world spot: the HallRoomCorr4 body's post-load ragdoll lies on the ground floor (y 6..10, collector box
  at (2401, 80, 940)), no fallback; test_saves_ragdoll PASS (pose written back 0.1 cm off).
- The C1_4 roof bodies (GuardQ16 / Q17, y 800) in test_saves_uzis are Die-native kills (no ragdoll at the save): a
  post-load ragdoll for them slid ~1.2 m down the roof and fell to the ground. So the delayed ragdoll (LAY) is off
  by default; such bodies keep the Die pose they had.
- Baseline: test_saves_ragdoll FAIL (saved pose skipped: the new ragdoll 4.9 m from the saved one);
  test_syringe_sleep_saves: the game process died during a C5_1 load (a crash to look at).


## Milestone 2 - held item
test_saves_held (C1_4): Uzi / fibre wire / empty hands, each saved, switched, loaded: back in hand at +3 s and +8 s.
PASS held2..4, heldr1, heldr3. Two FAILs (fin_ run, heldr2): the wire not found in the inventory after the load
(ck_held 4) - both while a C5_1 saves test ran at the same time (all saves tests share <game>\C47Saves and are
RUN_ALONE: my parallel runs broke that). Retry added anyway (790c1e2). Solo re-runs on the final build: heldA1..3 PASS 3/3.

## Milestone 3 - audit: essential gameplay after a save / load (2026-12-09)
OK = a test passed on saves-solid (log in J:\GameDev\C47-wt\solid\); FIXED = broken, fixed today; - = not
covered in that level. Later level = C5_1.

| area | item | test | C1_2 | C1_4 | C5_1 |
|---|---|---|---|---|---|
| 47 | health / position / facing | test_saves, test_saves_respawn | | OK | |
| 47 | disguise (taken clothes) | test_saves_special_bodies | OK | | |
| 47 | inventory + reserve ammo | test_saves_ammo | | FIXED 3ef0627 (SMG / rifle / shotgun / sniper reserves were 0) | OK (giveall, all 999) |
| 47 | clip ammo | - | | BROKEN (not saved: a drawn gun reloads from the reserve, 1 clip lost per load) | |
| 47 | held item | test_saves_held, test_syringe_sleep_saves | | OK (gun / wire / none) | OK (syringe) |
| 47 | crouch | none | | UNTESTED | |
| bodies | dead, where they lay, draggable | test_saves_drag, _dead, _special_bodies | OK | OK | |
| bodies | dragged at the moment of F5 | test_saves_special_bodies | OK (back at its spot at the save, draggable) | | |
| bodies | in a closet (behind a closed door) | test_saves_special_bodies | OK (Storage07: stays in, door closed) | | |
| bodies | stripped | test_saves_special_bodies | FIXED 7dcb254 (were dressed again) | | |
| characters | asleep (sedated) | test_syringe_sleep_saves | | | FIXED 8cd5ff0 (load crashed) |
| characters | sleeper finished after a load | test_syringe_sleep_saves | | | FIXED cde40cd (shot never reached him; rating) |
| world | doors | test_saves_doors (earlier) | OK | | |
| world | loads skip the intro cutscene | test_syringe_sleep_saves | | | FIXED abbde21 |
| world | restart with no "restart?" box | test_syringe_sleep_saves | | | FIXED 8cd5ff0 (stall) |
| characters | alert / who saw 47 / timers / cutscenes fired | test_saves_alert, _scene, _c1_4_flags (earlier runs) | | not re-run today | |

## Soak bugs (2026-12-09, tools/tests/test_playthrough_messy.py, tasks/notes/soak-playthrough.md)
- **A (blocker) FIXED 044ef3c.** The restarted mission's 47 can be built at the SAME address as the old one (heap
  reuse). checkpoint.rs phases 1 / 2 / 5 waited for a 47 at another address, never saw one, gave up after 120 s
  (25 s restart + 120 s = the 145 s seen), and the load ended at a fresh mission start: start items, start spot,
  the dead alive. Now a living 47 counts as new once the old one was seen gone or dead (CK_HERO_GONE); saves.rs's
  fresh-start detector counts a dead 47 as none. Exports: c47menu_ck_reuse (loads whose new 47 had the old address),
  c47menu_ck_why (why phase 2 waited). Proof: the repro (`--seed 1 --levels C1_2 --steps 3`) on the old build:
  load 5 took 150 s, start loadout; on the fix 3/3 PASS, address reuse hit in 2 runs (loads 35-36 s). Seed 2 / seed 3
  C1_4 / an F5-F9 loop: reuse 1-3 times per run, every load 20-45 s and correct.
- **D (crash in system.dll) = the soak test, FIXED in the test dcb1d3d.** The crash site is the game's heap free
  (gsc.dll's free stub -> system.dll pool free -> unlink, +0x27d32 / +0x27d4a), i.e. heap corruption found at the
  next level teardown. The soak's keep-alive thread kept writing 150 to `old 47 + 0x3024` during F9 and after Exit
  to menu (g._hero was only cleared after the load); once the level is freed that is heap memory. Now off during
  loads / menus and only on an object with the player vtable. Seen again on seed 2 (F5, F9, F5, F9 -> crash) before
  the test fix; not since (F5/F9 loop 5/5, seed 2 re-run below).
- **C (47 dead out of the world after a load, every respawn the same) = the soak's teleports.** scratch/fall_probe2.py
  reproduces it in 3 min: the test moves 47 beside a fresh body (tc.move, hero vfunc 0x5a0); at C1_2 x 110 z -2470 he
  drops from y 106 to -170, UNDER the street, the drag's walk takes him further, F5 saves that spot, and the load puts
  him where there is no floor: y -2450, dead; the respawn loads the same save. fall_probe3.py: a load at -57 / -120
  (shallow) is put back on the floor; at -170 he falls. The test now backs out when a move drops 47 > 150 cm
  (move_47), and places at floor + 100 (his pivot). Still seen once after that (seed 2 step 24): the back-out left 47
  falling, and F5 saved him mid-fall at y -769. Real-play gap behind it: F5 / autosave accept a FALLING 47 (a save
  over a pit would kill on every respawn). Not fixed - a "no save while falling" guard needs a threshold that never
  blocks stairs; follow-up.
- **B (Options during a load)**: not reproduced since the A fix (about 60 loads). Seen right after an A load; no
  separate fix.
- **sv_err 6 at seed 2 step 16**: F9 pressed while 47 was already falling out of the world (test), refused as dead.
- **E (47 gone from the object table during the test's engine kill)**: seen again once (seed 3 C1_4 step 7),
  test-only path; not chased.
- **Minor, not fixed:** empty ammo pools (0 rounds) are not rebuilt (ck_ammo needs reserve > 0; no rounds lost, a
  pickup makes the pool). C1_4 AK-47 world count flips 26 <-> 27 between loads. After Exit to menu + re-enter + F9
  (seed 2, C1_4) a dropped start pistol came back in 47's inventory instead of the world (witems_restore step 2
  drops "47's last item of that kind" while the start Hardballer's removal message may not have landed).

## Saves polish (owner playtest 020, 2026-12-09 evening)
1. **Phantom drop - done (781a98a).** A load re-creates a world item 47 or a guard had dropped (witems_restore) and
   drops it from 47's hand onto its saved spot (drop_spot.rs). The item's DropSound (item vfunc 0x4a0, read at
   HitmanDlc 0xfd9e88c, SetSndInfo {ref, 1} = played at its first contact) was the "drop sound, nothing visible".
   drop_spot.rs zeroes it for the load's re-drops only (stub at 0xfd9e892). test_saves_items: silenced == placed.
   Not heard live (tests run without Sound.dll): the material-pair fallback could still make a sound for guns.
2. **Load speed.** tools/scratch/load_timeline.py (C1_2, F9, no test keys), test PC (the owner's is ~2x faster):
   before 62-65 s hands off (death camera 48 s: posted keys never skip it; restart box 6 s; the fresh laptop 3.5 s
   because AutoBriefing waited for laptop_up(), which the curtain can stop). After: 15.0 s - death.rs dh_frame ends a
   load's / QuickRestart's death camera 0.5 s after 47 died (the DeathCamSecs path, TerminateLevel on the game thread);
   restart.rs waits 800 ms after the laptop's power button shows (a press as it came up was lost), and a box that
   already opened goes straight to OK; checkpoint.rs repowers after 1.5 s (was 4) and AutoBriefing sees the laptop by
   its buttons, first press 800 ms. Left: ~4 s from the power press to the "restart?" box (the laptop seems to ignore
   keys while it opens).
3. **Input lock during a load - PLAN (not coded; coordinator / owner OK first).**
   Owner: "I don't want to mess up other inputs a player might want to do like starting a recording with a F# key or
   adjusting volume". So only what the GAME reads is blocked, inside the game process; no OS-wide hook, no
   RegisterHotKey, no BlockInput, nothing in another process.
   - How the game gets input: (a) window messages - System.dll's one pump (GetMessageA -> DispatchMessageA) delivers
     WM_KEYDOWN / WM_CHAR / mouse moves / buttons / wheel to the game window, whose window procedure c47menu already
     subclasses (all plugin hotkeys - F5 / F9 / Esc / pause / number keys / the pad's posted keys - are seen there);
     (b) polling - System.dll imports GetAsyncKeyState + GetKeyboardState, RenderOpenGL GetAsyncKeyState (the
     briefing laptop reads the real keyboard this way: a real Esc there powers it during a load). Nothing uses
     DirectInput / raw input.
   - The lock (c47menu, new load_lock.rs): on while a load / QuickRestart / respawn runs - from the moment F9 (or the
     save screen's Load, or the respawn) is accepted until the replay is done (CK_PHASE back to 0) + 300 ms; also off
     on any failure path, on Exit to menu, and after a hard 60 s cap, so a stuck load never leaves the player locked out.
     (a) In c47menu's window procedure, first thing: while locked, swallow key DOWN / WM_CHAR, mouse button DOWN, double
     clicks, wheel and mouse moves for the game window; key and button RELEASES pass (nothing sticks). Pass
     untouched: WM_SYSKEYDOWN / UP with Alt held (Alt+Tab, Alt+F4, Alt+Enter), WM_SYSCOMMAND, WM_ACTIVATE*,
     WM_APPCOMMAND (media / volume keys), focus and paint messages. The plugin's OWN posted keys and clicks (restart.rs
     Enter / Esc / the OK click, the cut-scene skip, AutoBriefing) carry a tag bit in lParam (like pad_game's
     PAD_TAG, a different bit) and pass; the pad's posts (PAD_TAG) are player input and are swallowed.
     (b) Polling: c47menu points the GetAsyncKeyState / GetKeyboardState import slots of System.dll and RenderOpenGL at
     wrappers that, while locked, report keyboard keys as up (GetKeyboardState: key bytes cleared) - mouse buttons
     still pass if the plugin's OK click needs them (checked in the test). Unlocked = straight through, no change.
   - Why the Windows key, Alt+Tab, volume and recording hotkeys keep working: Windows / the shell handle the Win key,
     Alt+Tab and volume keys before or outside our window; OBS / ShadowPlay / Game Bar hotkeys are global hotkeys or
     low-level hooks in THEIR processes, which see the key before it is ever queued to the game. The lock only drops
     what the game's own window procedure / polling would see, so none of those are touched; the F-key still reaches
     the recorder, the game just ignores it for the few seconds of the load.
   - How it is confirmed: (1) test_saves_input_lock (muted, hidden desktop, posted keys): during an F9 load, untagged
     F9 / F5 / Esc / P / W / number keys / a click / mouse moves / the wheel -> no second load (SV_KEY_BUSY unchanged),
     no Options screen, 47 not moved or turned, load time unchanged, the lock counter shows them swallowed; a WM_SYSKEYDOWN
     with Alt and a WM_APPCOMMAND are counted as passed; after the load, F5 saves again and W walks. (2) the polling
     wrappers' counters show keys reported up only while locked. (3) Eyes-on item for the owner (PLAYTEST NEXT):
     during a load press the Windows key, Alt+Tab, volume up / down, and an OBS / ShadowPlay recording hotkey - all
     work; F9 / Esc / mouse during the load do nothing; everything responds right after.
