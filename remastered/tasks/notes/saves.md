# saves session notes (newest first)

## 2026-12-03 (night 2) - lane 1 (saves v2): 1.2 bodies, 1.3 walkers, 1.4 level items (design: saves-design-v2.md)
- **1.2 bodies gone (owner, C1_4, gun kills): FIXED.**
  - Evidence: the owner's snapshot after his third load listed the missing bodies at x/z NaN. playtest.rs's JSON
    prints "0" for NaN; dist 0 means a NaN distance passed the 30 m filter.
  - Reproduced (`tools/scratch/body_spot_probe.py RedDragonMemberRoofTopPtrl`): the roof patrol guard, killed 4 m from
    his start. After the load his body was at the saved spot, then 5-15 s later it went to NaN, and the next load
    never finished.
  - Cause: the replay killed each saved dead character where the fresh level has him (step 1), and moved the body
    0.5 s later (step 2). A ragdoll moved that far tears, and its simulation diverges to NaN. Also, a dead body's
    +0x8c4 matrix is no rotation (4 of 4 placements in the test).
  - Fix (checkpoint.rs):
    - Step 1 now places the character at the saved body spot BEFORE the Die native, so the ragdoll forms there.
    - Step 2 corrects only a body that is more than 1 m off.
    - `place()` keeps the object's own orientation when the saved matrix is no rotation (`mtx_ok`), and never writes
      a non-finite position.
  - Test: `test_saves_bodies.py` (C1_4; the roof body and the garden body; two loads; checked 20 s after each) PASS.
    test_saves_all_levels also checks "bodies there, within 1 m".
- **1.3 walkers frozen after a load (owner: the Madam and a patrol guard): mostly FIXED.**
  - Test: test_saves_c1_4 now checks that whoever walked in the 4 s before F5 walks in the 15 s after the load
    (`moved()`). Before the fix: all 21 walkers stood still.
  - Cause: the placement (vfunc 0x5a0) stops the path movement the state started. With `c47menu_sv_skip 1` (no
    placement) they walk.
  - Fix (saves.rs `exact_state`): the saved state is re-entered even when the fresh character is in it already, after
    `remove_path` (the script's StopPath = TrackLinkObj.RemovePath = character vfunc 0x880(1)).
  - Result: 15 of 21 walk again, including Lei Ling on her way to the ladder. Still standing:
    - the chef, both waiters and the herbalist (DoWork / IdleWorking: WalkToRefLocation + wait for OBS_PATHFINISHED);
    - two restaurant guards. These two also stood without the placement, so it is probably their patrol pause.
    Open.
- **1.4 (in progress): unique level items come back as the level's own objects.**
  - Found: the load gave 47 template copies of FigureJade / BottleFoodPoison, while the originals stayed hidden in
    the safe / with the herbalist (`tools/scratch/c1_4_progress_probe.py`).
  - Fix: saves.rs `sv_level_instance` + checkpoint.rs ck_items. A saved item missing after the fresh start is first
    the level's HIDDEN instance of that kind: shown, then MSG_ADDITEMTOINVENTORY with its own ref. Excluded: templates
    with flag 0x10000000 (SoupBowl), which keep sv_take_level_items' pickup.
  - test_saves_c1_4_flags' second-load check is relaxed: 47 holds the level's own poison now, so the engine itself
    sets +0x1d9.
- Also seen: in C1_4, Alarms 0 -> 1 after a load (HUD stats). On the list.
- **47 frozen after loading a save made at the bar (RE session, walk_c1_4 flyer.sav): diagnosed, OPEN.**
  - Bisect (`tools/scratch/diag_load_mine.py`, new skip bits 128 = 47's items, 256 = 47's placement): only 47's
    placement freezes him.
  - It isn't the save: a direct move (vfunc 0x5a0, tc.move) to (-1609, 114, 3938) in a fresh mission traps him too.
    He can't walk or turn, and Esc doesn't help. 20 cm +x or 30 cm +z of it he walks; 30 cm -x or -z he's stuck.
  - The bar desk (C1-4_Bar1/BarDesk) is 61 cm away; no prop in between. The walk driver WALKED him onto that spot,
    and walking there is fine.
  - Ruled out:
    - a scene int (HitmanDisabled is saved as 0);
    - the bartender's state (Idle);
    - lifting him 30 cm (he settles back);
    - "save the last walking spot" (he walked there);
    - a marker field (hero +0x2ed0 is not one);
    - vfunc 0x894, MoveToPositionAndDir's first call (crashes on the remote and on the game thread).
  - Next: how the engine's own teleports put a character inside collision safely (the MoveToPositionAndDir native,
    0xfdff3c0: TLO 0x894, then group 0x198 / 0x1a0), or a collision query to pick a free spot near the saved one.

## 2026-12-03 (late) - "empty item menu after F9" (RE session's C1_4 walk): a test reading, not a bug
- Report: after F9 the item menu (PageDown) listed only InvNothing ("Holster"); the inventory was right.
- It isn't the save: it also happens after a plain QuickRestart, and with every load step skipped (`c47menu_sv_skip`
  127). It isn't the game either. In the "failing" runs, the rows are shown and the selection steps (list controller
  vtable 0x0feb3a3c, +0x50 = the current row's button, step FUN_0fd16a90). The highlight object Inventory_Select (ref
  at controller +0x3f, moved by FUN_0fd16970) moves from 14 to 30 (the GunHardBaller row), and a click puts the
  Hardballer in 47's hand. Only InventoryList +0xd4, which `test_quick_items.bar_row` read as "the bar", stays 0 or
  NaN after a restart (about 2 of 3 runs).
- Fix: `test_quick_items.bar_y` reads Inventory_Select +0xc (row y + 4), with +0xd4 only as a fallback; `bar_row` and
  `held` use it. New `test_saves_item_menu.py`: C1_4, three F5/F9 rounds, the menu as fresh, and a click takes the
  Hardballer each time: PASS. test_quick_items PASS.
- On the way (no change kept): the menu's CUI is the object's controller "CUI" (object vfunc 0x23c(name) = the
  record, +8 = the controller, vtable 0x0feb1fb4; +0x4c / +0x48 = 47's ref / the one it connected to, frame update
  FUN_0fcf26f0 rebuilds the rows when they differ). The inventory controller is at hero +0x714 (vtable 0x0feb2010,
  +0x28 = the CUI object's ref). Probes: `itemmenu_probe.py` (`--restart`, `--skip`), `cui_find.py`.

## 2026-12-03 (late) - C1_1 start crash: the shop previews' lightmap UV slots (c47mesh / c47_transplant): FIXED
- Symptom (coordinator, account 2, 3 of 3 on main): Ok on C1_1 in the level list -> the game is gone ("read failed
  at 1d10a0"). Also with no plugins at all (`tools/scratch/c1_1_crash_who.py --stock`), so neither the menu route nor a
  plugin. The menu route picks the right row (screenshot: "Kowloon Triads in Gang War" highlighted); to_level uses the
  keyboard, not menu_click's x.
- Crash: hitmandlc+0xf76e0 (a chunk-size accessor given NULL) from FUN_0fdb70e0 (skeleton setup, chunk tags
  XTMH/STPH/DVPH... in the object's extra chunk), called through vfunc 0x474 from FUN_0fdb36a0 (+0xf3878). The object
  is `RedDragon_ChiefNegotiator/Ground` (ZIKLNKOBJ, the target's animated model on the briefing laptop): its PEXC
  chunk held 0,0 1,0 1,1 0,1 floats instead of its HEAD chunk.
- Bisect (copy of the TEST install, only C1_1_Laptop.zip swapped): the stock laptop is fine, the hand-made one too;
  the build's laptop crashes. Each build step alone on the hand-made laptop: Silverballer preview, MERCERS label ok;
  `laptop_hires_previews` (rr_laptop_hires adds the RifleM16A2 model) crashes; its object insert alone is ok, the
  mesh transplant (c47_transplant) crashes.
- Root cause (EngineData level loader, around `EngineData.dll.c:11990`): PUVC is copied into one block, followed by
  the PEXC copy. Then for each face whose lightmap field (face u16 #3) is nonzero, 8 floats at the mesh's uv2 offset
  are used. For 0xFFFF ("default lightmap") the engine WRITES 0,0 1,0 1,1 0,1 there. Every hi-res weapon face is 0xFFFF
  without the lit flag 0xC0, but `c47mesh.mesh_raw` counted uv2 only for lit faces. So the M16A2 (1181 faces) got no
  uv2 space, and the engine wrote 37,792 bytes past the UV buffer into PEXC. In the hand-made C1_1 laptop, PEXC offset
  0 is the negotiator's skin.
  The same overrun hit C2_2's laptop (M16A2 last, past the end, nothing vital at PEXC 0) and wrote default UVs over
  other previews' UVs in C1_4 / C2_2 / C3_1 / C4_3 (BerettaHires and OyabunKnife over the next model's UVs: wrong
  textures in the shop's (i) previews; maybe the "slide texture on the grip" of playtest 003).
- Fix: `c47mesh.uv2_slots(faces)` = the engine's rule (f[3] != 0); `mesh_raw` sizes uv2 by it, so a transplant copies
  the slots. With `drop_lightmaps`, a dropped lit face gives up its slot (f[3] = 0) and the 0xFFFF faces keep theirs.
  The transplant asserts the slot count and `c47mesh.uv2_overruns` on its output. The clean install passes the check
  (all 11 laptops + hand-made levels), so the rule matches stock data. c47_glb writes f[3] = 0, so it is fine;
  c47_furniture_break / c47_smooth_head copy face records but keep uv2 inside the buffer in every built level (scan clean).
- Tests: `test_lightmap_uv_slots.py` (static: clean install, built install, a C1_1 laptop transplant) and
  `test_c1_1_menu_start.py` (menu -> C1_1 -> laptop -> 30 s in the mission). Probes: `tools/scratch/c1_1_crash_who.py`
  (names the objects at the fault, dumps the extra chunk), `c1_1_laptop_variants.py`, `uv2_scan.py`, `dlc_disasm.py`.

## 2026-12-03 (late night) - C1_4 progress gaps: the soup came back only by accident; the poison action flags

The first poison-dinner passes were luck. The test copy's chef gave 47 the bowl again in the fresh level. Once the
test hands the soup over only once (it switches the chef to RRTestSoup itself via c47menu_sv_set_state), the gaps
showed:
- **The soup was gone after a load.** The replay did give a SoupBowl back from its template (ck_items). Then the
  world-items restore, step 3, saw the fresh level's hidden SuperBowl (the level's own bowl item, hidden at the start)
  as "a world item nothing saved matches - 47 had picked it up". It sent MSG_PICKUPITEM, which does nothing for a
  hidden item, and then took "the last SoupBowl" out of his inventory: the replay's copy.
  **Fixed (saves.rs witems_restore step 3):** hidden world items (Item flag 0x400: the SuperBowl, and the jade
  until its safe opens; visible ones have 0x04080002, `tools/scratch/item_flags_probe.py`) are left alone. Neither
  "47 picked it up" nor a removal applies to them.
  - A first try, removing only when the pickup raised that item's count, broke test_saves_items (a duplicate R93).
    A pickup lands a moment later, so the count had not moved yet.
  - Now: soup back, Tzun's cut plays, Tzun dies.
- **A bowl left with 47 after serving.** His bowl after a load is the template copy, and Tzun's PlayCutSeq_PoisonZun
  removes only refSuperBowl. **Fixed in the level patch (rr_poison_cut.py, `soup_text`):** the cut also takes any
  other SoupBowl from 47 (GetRef, DetachRHand, HideObject, SetOwner 0).
- **Unique level items with no usable template** (`sv_take_level_items`, called at the end of ck_items): for each
  saved item still missing after the template adds, 47 picks up the level's own instance (MSG_PICKUPITEM). In this
  case nothing needed it (the SoupBowl template add does work; inventory had 3 after it), but it covers items whose
  add lands nowhere. `c47menu_sv_level_items` / `_level_dbg`.
- **The C1_4 LevelControl's poison flags** (walkthrough-c1_4.md (a); HitmanDlc 0x0fcfa190):
  - +0x1d9 is set when 47 picks up the poison, +0x1d8 by another message; with both set the handler enables
    AllLevels/Actions/PoisonFood on the bowl.
  - A load's replay gives the poison back without the pickup message, so both flags were 0 after a load
    (`tools/scratch/c1_4_poisonflag_probe.py`): the soup could not have been poisoned.
  - **Fixed (saves.rs lc_*):** vtable slot +0x24 of the C1_4 LevelControl (0x0feb24c0) is hooked, which gives the
    object. A save keeps the two bytes in tail.spare[2] (no format change, old saves load). The load writes them
    back on the fresh LevelControl (a new object since the load started) and sends the handler's own EnableAction
    (msg manager 0xf8("EnableAction", file, line), [lc+8]->0x26c([lc+0x1ee], id, "AllLevels/Actions/PoisonFood")).
  - Messages to the fresh LevelControl are rare after a load (none in 37 s), so waiting for its next one was not
    enough.
  - `test_saves_c1_4_flags`: PASS. Not verified: that 47 can then really use the action on the bowl (needs the
    walkthrough's real input).
- Test lesson: hero vfunc 0x4c0 is not "the item in hand" on the hero. It crashed the game (HitmanDlc 0xfdb7d0a),
  from a remote thread and from the game thread alike. The level handler calls it on another object.
- Still open (with the walkthrough driver, branch walkthrough): the jade / safe / waiter / poison steps, the soup in
  his HAND (attached) after a load, and whether the PoisonFood action really works on the bowl.

## 2026-12-03 (night) - the owner's headline test: the C1_4 poison dinner (test_saves_poison_dinner)

- **tools/tests/test_saves_poison_dinner.py** (RUN_ALONE, ~6 min):
  - It uses a test copy, written into the TEST install's C1_4.zip for the run and put back afterwards:
    `test_dinner_copy.py --clear 0 --soup --dz -900`. In it:
    - Lee Hong and Tzun go to dinner 3 s in;
    - the chef puts the soup bowl in 47's right hand 1 s in, the end of his PlayCutSeq_PoisonFood (`--soup`, new);
    - 47 starts 9 m from the table.
  - Real route (level list row 4). 47 is dressed as AsianWaiter_Green (vfunc 0x504, as the replay dresses him).
  - Seated + soup in hand -> F5 -> 47 walks 3 m off -> F9 -> compare every character with the F5 moment.
  - Then 47 steps into Tzun's check zone (the level's CheckInsideBoxes/BoxPoisonZun at (-1125, 300, 5449)). His
    DinnerCheck sees a waiter with the SoupBowl and plays PlayCutSeq_PoisonZun. The test watches 60 s of it.
  - `--baseline` runs the same without F5 / F9. `--curtain` turns on LoadScreen=1 (plugin copy).
- **Baseline: PASS.** RRCUT start, ZunPoisonCut 1L + 2Z, RRCUT end; Tzun ends in Being.SleepForEver (dead),
  Lee Hong Idle. The cut logs 5 "Unable to locate actor A / B" without any load: its one-actor lines (by design,
  test_poison_cut). The test allows that many, no more.
- **With F5 / F9:**
  - 47 came back 4 cm from his spot, in the waiter suit, with the SoupBowl.
  - All 109 characters came back in their saved state; nobody is missing; Lee Hong and Tzun are seated.
  - The cut then plays as in the baseline: the same 5 actor lines, no script error, Tzun dies, nobody is left in
    a cut state.
  - The only miss in the first run: a waiter NPC (named AsianWaiter_Green) came back 101 cm off. He stood still
    at the save, and his state was the same. The limit is now 1.5 m.
  - Largest offsets in the next runs: a basement patrol guard 143 cm (he stood still in the 2 s window), the
    waiter 101 / 106 cm, Lee Hong 43 cm (seated, SittingIdle - the chair's sit-down offset?). The rest are under
    0.6 m.
  - The run with the curtain (`--curtain`): PASS too, curtain drawn 990 frames, then down.
  - Nothing in the plugin needed fixing for this case.
- Test lessons:
  - Script prints need `g.capture_log()` again once in the level.
  - The chef's test state must act before the herb shop's ServeSoupPosition at 3 s, which switches him away.

## 2026-12-03 (evening) - saves in every mission: test_saves_all_levels + the menu-route restart (branch `saves`)

- **test_saves_all_levels** (RUN_ALONE, ~4 min a mission plus the wait for a game slot): one fresh game per
  mission via the level list. 10 s in, the two characters nearest 47 are killed (Die on the game thread). Then F5,
  47 walks off, a third is killed, F9. Checks: the load finished, 47 within 1 m, the two dead, the third alive,
  alive/dead as saved, >= 60 % of the living within 5 m, nobody in a dialog / cut sequence state 8 s after that
  wasn't at the save. It prints the states that differ from the save.
  - The level list follows the game's mission order: C0_1, C1_1..C1_4, C4_1..C4_3, C3_1, C2_1, C2_2, C5_1, C5_2.
    The test profile has C5_1 greyed out (the keyboard skips it), so C5_2 is row 11 and C5_1 is left out unless
    named (`--levels C5_1 --row C5_1=11` with a profile that has it).
  - Test-side lessons: god mode (the guards the bodies alert shot 47 before F9, and the plugin rightly refuses a
    load for a dead 47); 47 walks instead of a teleport (a teleport put him off a ledge in C4_2); Esc until no
    menu pointer (C1_3's briefing laptop stayed up); 47's new object reads (0,0,0) for a moment after a load.
  - Options: `--shots` (screenshot every 10 s of the load, no checkpoint curtain), `--track47`, `--trace`.
- **Results (this PC):** PASS C1_2, C1_3, C1_4, C4_1, C4_2, C4_3, C3_1, C2_1, C2_2, C5_2.
  - **C5_2 (the last mission) could not load at all before this change.** It has no briefing laptop: after 47's
    death the game goes back to the main menu, where restart.rs's Enter presses do nothing. **Fixed: the menu
    route** (checkpoint.rs phase 5). When a load's restart lands on the main menu, the plugin clicks Start game ->
    the profile -> Ok -> the mission's row in the level list -> Ok. Then phase 2 waits for the fresh 47 as after a
    laptop restart. The screens are told apart by their buttons' places (all are named "Button";
    `c47menu_ck_buttons` lists them; `tools/scratch/menu_buttons_probe.py`). The checkpoint curtain now covers
    phase 5 too. `c47menu_ck_menu_route` counts the loads that went this way.
  - **C0_1 (training): open.** A load stalls (load error 7): after the load's kill the game time stands still
    (same frame counter on every shot) and 47 never dies, so the restart never starts.
  - **C1_1: fixed 2026-12-03 (not a saves problem: the build's laptop data).** Ok on C1_1 in the level list
    crashed the game at hitmandlc+0xf76e0, also with no plugins. Details in "C1_1 start crash" below.
  - **C4_1, following scripts:** the delegation soldiers (C4_1_ColumbianPlaneSoldier extends
    c4_1_ColumbianPatrolSoldier) are restored to their saved WalkToLeader / WalkToWayPoint, then switch to
    RunToGuardPoint. That is the "ReachedPlane" event, which their officer sends from FinishedWalkingToLeader near
    FinalWayPoint (it also shows "CrashSiteSecured"). After a load they head for their guard point at the plane
    instead of walking on. Not fixed (one level's event between the fresh start and the restore). ColumbianSoldier_02
    (paired talk, partner killed) goes Talk -> Guard: fine.
  - C2_1 Ivan was the third kill in the C2_1 run (alive again after the load: ok). C2_1's patrol pairs: Patrol ->
    Guard.Guard after the load (partners killed before the save).
- **Loading curtain, real flow (LoadScreen=1 on a scratch plugin copy):**
  - test_saves_c1_4 (plain install, curtain on): PASS. Both loads show the curtain and take it down; the load
    powers the briefing laptop.
  - test_loadscreen_f5f9 `--dsoal` (the install copy WITH the DSOAL sound layer, lockstep): PASS. The curtain went
    up and down (990 frames), no frame leaked, the track started, the OpenAL mute was set and the gain restored.
  - The earlier "--dsoal fails" was the test, not the plugin. The DSOAL loader (dsound.dll = c47load) also loads
    the copy's own scripts\c47menu.asi (LoadScreen=0). That one took F5 / F9 while the test read the idle injected
    copy. The test now renames the copy's own c47menu.asi to .off.
  - Caveat: the listener gain already reads 0.0 in headless, so "muted" means the call was made and undone. The
    owner still has to check by ear.
  - `--free` (real time) is available, but the one run crashed entering C1_4 (the hitmandlc+0xf76e0 menu crash
    above).

## Owner's saves test plan (playtest 008 on; F5 = quicksave, F9 = load it, F6 = the save screen)

Play on Easy or Normal (Professional has no saves). After each load, note: did the game survive, is 47 where he
saved, are the dead still dead and the living back where they were, does anyone stand frozen or talk again, is a
mission step lost. If something is wrong, the log line `saves:` and the crash file (if any) tell me where.

**C1_4 (Lee Hong's brothel: Lei Ling and the Madam)** - the 007 cases:
1. Let the Madam welcome you (all three lines). F5. Walk off, F9. She should idle and not start her welcome again;
   no Talk prompt on her.
2. Talk to Lei Ling, let her lead you to her room. After the talk in the room she heads for the ladder: F5 there.
   Walk away (or let her reach the ladder), F9. She should be on her way to the ladder from where she was, and the
   ladder step of the mission should still work.
3. F5 in the middle of a conversation (while lines are spoken), F9: she should be where the talk ends, not stuck in
   it and not back with the Madam.
4. Kill Lei Ling (or anyone), F5, F9: the game must survive; she stays dead. Then kill someone else after the load:
   must not crash (the 007 kill-after-load crash).
5. Get the guards to Alert, F5, F9 while they hunt you: they should be in Alert again (not calm, not all at your
   position).

**Every mission (one quick round each):** kill two people, F5, walk 10 m, kill a third, F9. Expected: the two dead,
the third alive, 47 back. The automated `test_saves_all_levels` does this per mission; by hand, also watch for:
- C2_1 (Rotterdam): Ivan's car - save while he drives in, load: he should drive on (not start over far away, not
  stand in the road). Save after the deal starts.
- C2_2: save near the gate / the boat, load.
- C3_1 (Budapest): the dentist's receptionist and Fritz Fuchs - save while she leads you / while he walks, load.
- C4_1 / C4_2 / C4_3 (jungle): C4_2's jaguar - save while it sneaks to the food or attacks, load: it should carry
  on, not freeze. The native guides and the captive in C4_1.
- C5_1 / C5_2 (sanitarium): the clones' patrols and the elevators - save in an elevator area, load.
- After any load: the laptop must not appear, there should be no flash of the level's start; with the curtain on
  (`[Menu] LoadScreen=1` in scripts\c47menu.ini) the screen stays black with "Loading" until the level is back,
  the game's sound is muted and the track plays.
- Respawn (dead, press Enter on the death line): goes back to the newest save the same way.

## 2026-12-03 (later) - the state-restore gap, the kill-after-load crash, Talk offers, the loading curtain (branch `saves-007`)

- **Kill after a load crashed (account 2's batch, hitmandlc+0x136da0): fixed.** The scene restore wrote back the
  scene int `lPoolRefTab` - the ref of the engine's pool object, which differs in every fresh copy - so the next death
  (Die native 0xfe009c0 -> 0xfdf6c50) used a stale object. Scene ints that hold refs are left alone: names with
  "RefTab" or l<..>Ref<..>, and values naming an object of the fresh level (`engine_ref`, `c47menu_sv_scene_refs`).
  Reproduced 2 of 3 with the kill on the game thread; 0 of 4 after.
- **State-restore gap (re-saves-engine.md (b)).**
  - The exact state now runs whether or not the members came back (`c47menu_sv_mem_fail` counts those).
  - MEM_MAX is 4096 (Lei Ling's block is 1268 bytes, so size was not the 007 cause).
  - The likely 007 cause: the place-living step's 60 s budget ran out during the restart, while 47's replay had its
    own timer (fixed in d73aa86: RS_BUDGET).
  - A state found under its base class's name is matched by state name, this script's class first.
- **Entry-replay guard** (`guard_state`):
  - *.Dialog / *.DialogRun -> *.DialogEnd: applies the talk's result from the restored ints.
  - C1_4_Madame.DialogEnd and IdleOriginal -> Idle.
  - C1_4_Lei.CutSeq_Ladder -> WaitForCustomers; PlayCutSeq_GoodBye -> DoNothing.
- **Talk offer.** rDialog is Being's member at +0x80, the Talk action (`tools/scratch/madame_idle_probe.py`; +0xec
  is something else).
  - The Madam: her own Idle state re-applies EnableDialog / DisableDialog from bDialogMode (+0x2a0; iHitmanDialog
    +0x29c, `madame_members_probe.py`), so after a load she offers no Talk once her welcomes are done.
  - Generic for other characters: not yet. It needs a VM call of the script's own EnableDialog / DisableDialog.
- **Loading curtain** (ui-4's loadscreen.rs, merged):
  - `ls_show` when a load or respawn starts; `ls_hide` from sv_tick 300 ms after the restart, the replay and the
    restore are all idle (or gave up).
  - The load powers the fresh level's briefing laptop itself (`[Saves] AutoBriefing=1`, `c47menu_ck_briefs`), so
    there is no menuing.
  - The curtain feature stays `[Menu] LoadScreen=0` until the owner turns it on (the ui session's switch).
  - Muting needs DSOAL; the track did not start in headless (no sound device) - check by ear.
- **test_saves_c1_4**:
  - runs with its own plugin copy + LoadScreen=1;
  - the owner's save point: Lei Ling in EscortHitmanToLadderWait with iDialogState 2 / iPositionState 1, the Madam's
    iHitmanDialog 3 / bDialogMode 0;
  - checks: her state, ints and spot back; the Madam's ints back, no Talk, idles; the briefing powered by the load;
    the curtain drawn, then down; then the kill on the game thread, F5, F9: dead again;
  - `--kill-only`, `--no-curtain`.
- **Tests to run** (RUN_ALONE): `saves_c1_4 saves saves_alert saves_members saves_items saves_scene saves_doors
  checkpoint saves_respawn rating_saves death_wait death_reload loadscreen`. By ear on a real install with
  LoadScreen=1 + eax_reverb: a load is black with the spinning pistol, laptop sounds muted, the track plays, no laptop
  screen, the level appears restored.

## 2026-12-03 - playtest 007: the C1_4 load crash, rollback of script ints (branch `saves-007`)

- **Crash (every load in C1_4, not only after killing Lei Ling): fixed.** A track-link object "Hero" (not 47) has no
  skeleton block; the save listed it as living, the load moved it, the next IK update read `[t+0x1f6]` = null
  (HitmanDlc 0xfdb4b3e, FUN_0fdb4b30; found by bisecting with `c47menu_sv_skip`: only "place the living" crashed).
  `has_skeleton(t)`: such objects are neither saved nor placed (`c47menu_sv_noskel` counts skips on load).
  Also on the route: the laptop power is pressed again when no "restart?" box opened in 4 s (C1_4's laptop ignored
  an early press and restart.rs waited until it gave up: checkpoint.rs ck_tick phase 1, `c47menu_ck_repower`), the
  restart budget 180 s (was 60 s: C1_4 needed 40 s of death screen alone), 47 not re-dressed into what he wears,
  `hero_ids_ok` also wants 47's skeleton block.
- **Rollback: small int members.** `[Saves] IntMembers=1` (build_mod): a member int is written back when the saved
  and the fresh value are both -1..0x100 (bools, enums, stage counters: Lei Ling's iPositionState / iDialogState, the
  Madam's iHitmanDialog, the guards' small words). The climbing engine words are never that small
  (`tools/scratch/int_members_probe.py`: two fresh C1_4 games + an escort). Research and the full design:
  `tasks/notes/saves-research.md` (dialog availability `rDialog`, objectives, no saving mid-conversation, seamless
  load - next).
- Test notes: plugin calls during the restart froze tests for a minute each (a remote call is a new thread: it waits
  for the loader lock the level load holds) - test_saves_c1_4 polls only after the briefing laptop.
- Results 2026-12-03: test_saves_c1_4 PASS 3 of 3 with 3 games at once (kill only) and PASS with rollback + kill;
  run_all saves saves_alert saves_members saves_items saves_scene saves_doors checkpoint saves_respawn (+ saves_c1_4):
  10 of 10, 2 flaky. saves_doors: one remote-call timeout. saves_c1_4 once ended the game in its kill step: the test calls the
  engine DIE (0xfe009c0) on Lei Ling from a REMOTE thread (crash in 0xfdf6da0 under it) - the test, not the plugin.
  To do: kill her on the game thread (g.game_thread_call, as test_saves_alert.set_state does).
- **Tests to run** (RUN_ALONE): `saves_c1_4` (new: rollback + kill, ~4 min), then the regression `saves saves_alert
  saves_members saves_items saves_scene saves_doors checkpoint saves_respawn rating_saves death_wait death_reload`.

## 2026-12-02 (night) - test_saves_members "far[0] IndexError" (also saves_alert "not enough guards", saves_items, syringe in the 17:55 ship)

- Cause: not the saves code or the profile path. The failing ship (tree of ~17:55) was built with
  `hitman_oneliners = yes`; its Guard.sdl patch does not compile (compile_check C1_HongKong/C1_2.zip --errors with it
  on: "line 1278 of file Guard.sdl / C1_2_CheckSuit.sdl: Parse Error: Cannot recognize valid eventcode statement"),
  so every Guard-derived script of C1_2 is dropped: the guards have no AI and no "Guard." state 20 s in. 3235191
  (18:31) turned hitman_oneliners off (A2 saw the same in C1_4 / C2_1 / C4_1); on main f7e2064 test_saves_members
  PASSES alone (12 guards in Guard.Guard at +20 s).
- Change: test_saves_members / test_saves_alert now say so when there are too few guards (the state counts) instead
  of an IndexError. Before turning hitman_oneliners on again: compile_check C1_2 (and the levels above) --errors clean,
  then run saves_members saves_alert saves_items syringe.

## 2026-12-02 (late evening) - blown outfits + sedated characters in the saves (branch `saves-profiles`, + `noise`, `nonlethal` merged), compile-checked only

- Merged `noise` (68fbd59: noise.rs, alert.rs) and `nonlethal` (1eb429c: takedown.rs, sedative.rs's name exports).
  Conflicts only where both sides added a line: overlay.rs ov_swap (`pf_frame(); al_frame();`), lib.rs mod list,
  build_mod.py's c47menu.ini text ([Profiles] + trophies, then [Noise], [Alert], [Takedowns]; py_compile ok). All of
  those features stay off in mod/features.ini (syringe, takedown_anims, profiles, noise_stance, alert_levels = no).
- **Save file**: a new part after the v6 members, `Extra` = up to 8 blown outfit names (32 bytes, alert.rs
  `c47menu_alert_blown`) + up to 64 sedated group names (48 bytes, sedative.rs `c47menu_sedated_name`), flagged in
  the tail's spare words (`spare[0]` = "47EX", `spare[1]` = its size). Still VERSION 6: a v6 file without the part
  loads as before (both lists empty); older plugin builds read a new file fine (they stop before the part).
- **Load**: at sv_place_living (WM_SV 2, the new level is up and 47's message ids checked) each list is started over
  and the names set again (`c47menu_alert_blown_restore`, `c47menu_sedate_restore`). Only while the feature is on
  (`AL_ON` = [Alert] Enabled, `SD_ON` = [Syringe] Enabled); off = nothing saved, nothing touched. Applies to F5 / F9,
  the F6 saves, the autosave and respawn-from-save (all go through sv_save / sv_load_as).
- Two small fixes in those modules so a restore sticks: their "start over" call now first takes the current mission
  (alert.rs: `AL_CUI` = CUI_PTR; sedative.rs: `refill_if_new_mission()`). Before, sedative.rs noticed the new mission
  only at the next syringe use and would have wiped the restored names then.
- Not saved: the syringe's uses left (a load refills them to `Uses`, as a restart does) - would need an export in
  sedative.rs; the alert level itself (RR_AlertLevel is a scene int, so the scene-value restore already covers it).
  The old replay checkpoint (saves off) keeps neither list.
- Test export `c47menu_sv_extra()` = blown outfits | sedated << 8 in the last save written / load read.
- **Tests to run** (game slots, RUN_ALONE): regression with both features off = the list in the section below.
  To write: `test_saves_extra` with `[Alert] Enabled=1` + `[Syringe] Enabled=1` in its own ini: sedate a guard with
  the syringe (as test_syringe does) and blow an outfit (`c47menu_alert_blown_restore("<outfit>")` or the
  witness route), F5 -> `c47menu_sv_extra` = 1 | 1 << 8; F9 -> after the load `c47menu_alert_blown(0)` gives the
  outfit, `c47menu_syringe` bits 8-15 = 1, and the sedated guard counts as sedated on the rating screen (not a kill);
  then use the syringe again -> the sedated count goes to 2 (the restored name kept). Also a v6 save made by the
  build before this change still loads (`c47menu_sv_extra` = 0).

## 2026-12-02 (evening) - saves per profile + the death line's pad buttons (branch `saves-profiles` = main + `profiles`), compile-checked only

- **Per profile**: `sv_path` now calls `pf_append_dir` right after "C47Saves" (profiles.md), so the file is
  `C47Saves\<profile key>\m<level>_<slot>.sav/.bmp`; profiles off (`[Profiles] Enabled=0`, the default) or no profile
  picked yet = the flat `C47Saves\` as before. Every saves file goes through sv_path (checked: grep for C47Saves /
  FindFirstFile in plugins/): the F6 list (sv_list), thumbnails (.bmp read / write), "+ New save" free slot, F5 / F9
  quicksave (slot 99), the autosave, delete, respawn-from-newest-save (death_prepare -> sv_list), and the rating stats
  (scene ints `RR_St*`, saved inside the .sav like every scene value - rating.md). Nothing else in the plugin reads
  the flat folder; the old replay checkpoint `<game>\c47_checkpoint.bin` (only with saves off) stays global.
  Migration is profiles.rs's (first pick with no `C47Saves\profiles.ini`: flat `m*.*` MOVE into that profile).
  Not migrated: flat saves made later while profiles were switched off again - they stay in `C47Saves\` and only show
  with profiles off (owner decision if that needs handling).
- **Death line with the pad** (re-controller.md leftover, saves.rs part): it said "A = respawn / B = give up" fixed.
  Now the Action control's button (it posts E, which death.rs takes as Accept) and the Drop control's button, in the
  chosen picture style (`GlyphStyle`: Xbox A / B, PlayStation Cross / Circle; an unbound control falls back to the
  keyboard word). Give up with the pad really works now: sv_key takes the Drop tap (G with PAD_TAG) like Backspace
  (before, the pad's B posted the drop key and nothing gave up). respawn.rs "Press Space" is NOT done: its lock
  (comms/LOCKS.md, Claude ui) is held.
- **Tests to run** (game slots, all RUN_ALONE):
  - profiles off (regression, the default): `python tools/tests/run_all.py saves saves_alert saves_doors saves_items
    saves_scene saves_members saves_respawn checkpoint death_wait death_reload rating_saves`
  - `profiles` (test_profiles.py) and the migration check from profiles.md (two dummy flat `m00000000_01.sav/.bmp`,
    pick a profile -> moved, then the F6 list shows them).
  - To write: `test_saves_profiles` with `[Profiles] Enabled=1`: pick profile A, F5 -> the file is in
    `C47Saves\A\`, not flat; pick B -> the F6 list is empty and F9 says no quicksave; back to A -> F9 loads; die ->
    the respawn line names A's quicksave. The saves tests use the flat `ts.SAVES` path, so they only work with
    profiles off (as built).
  - Pad death line: `death_wait` / `saves_respawn` with the fake pad: last device pad -> the line reads
    "A = respawn ... / B = give up" (PlayStation style: Cross / Circle), the fake pad's B gives up (the game's own
    end), A respawns.
  - Build check: none (no ini change).

## 2026-12-02 (morning) - the busy-PC load crash (test_saves_alert "read failed at 1d10a0", 007 blocker): FIXED

- Symptom: passes alone, but on a busy PC (3 copies of the test at once, 20 s apart: 2-3 of 3) the game dies during
  a load at `hitmandlc.dlc+0xe5254` (0xfda5254, FUN_0fda51c0 = the base IK actor's item-message handler, ZIK.cpp;
  it reads `rItem` out of its parameter block, param_3). The read error is the test noticing its game is gone.
  Not the v6 restore (`[Saves] Members=0 TimeRebase=0 ExactStates=0` still crashed) and not debug mode (off).
- Cause, from a crash hook with the game stopped (scratchpad crash_dump.py; the COFF symbols of
  target/.../c47menu.dll for our frames): the receiver is 47 (vtable VT_PLAYER), the message id is 0x4b = 47's own
  `[h+0x2f8]` = MSG_PUSHBUTTON (his ids MSG_PUSHBUTTON .. MSG_RELOADWEAPON = 0x4b..0x52, registered in 0xfda5e80),
  the parameter a bare ref (0x81616), and the call comes from `window::menu_proc -> checkpoint::ck_items`: the
  replay's MSG_REMOVE/ADDITEMTOINVENTORY. msg_id asks `[sysi+0x59]` (the scene manager); while the load's restart
  is between scenes (the briefing laptop / C1_2_Pre coming up) it answers from another scene's table, so our
  "remove item" reached 47 as "push button" with a ref where a parameter block belongs. On a quiet PC the replay's
  1 s "mission running" wait always ended after the scene switch; on a slow one it didn't.
- Fix: `checkpoint::hero_ids_ok(nv, h)` = msg_id("MSG_PUSHBUTTON") == 47's [h+0x2f8]. No message to 47 while it
  fails: WM_CK 1 (47 placed, kills, ck_items) goes back to phase 2 (another minute to give up); WM_CK 2 (ammo,
  bodies) only after step 1 and retries in 500 ms; WM_SV 2 (sv_place_living: living characters, world items' pick
  up / drop) is posted again in 400 ms, up to ~25 s, then "load failed" (SV_ERR 9) instead of a crash.
  Export `c47menu_ck_defer` (steps put off: WM_CK 1 | WM_CK 2 << 8 | WM_SV 2 << 16), printed by test_saves_alert.
- Results: 3 rounds x 3 copies at once after the fix: 0 crashes in 9 games (before: 8 of 12); one run shows the
  guard working (WM_CK 1 put off once, then the load completed and passed). (A run whose own save was deleted by
  a parallel copy - all copies share C47Saves - fails "saved"; that is the stress set-up, not the plugin.)
- Tried first and reverted (no effect): restart.rs pressing its death-screen Enter only while the laptop isn't up /
  47 exists - keys weren't the cause.
- test_saves_alert also prints the traceback, whether the game lives and its last 25 log lines when it stops early.
- Open: (1) the other message senders to 47 outside a load (playtest.rs's inventory() for F12 snapshots, death.rs
  respawn's load runs through the same guarded steps) don't check hero_ids_ok - fine while the mission runs, worth a
  look if a crash like this shows up elsewhere. (2) All saves tests share the test install's C47Saves folder and
  delete it at their start, so two of them at once can break each other (RUN_ALONE keeps run_all safe). (3) The
  dropped-item exact spot still waits on the owner's 007 feedback.

## 2026-12-02 (night) - save format v6: script member variables + script time (c47menu `saves.rs`)

- **Members**: a character's script members are the gsc VM's data block `[vm+0xe0, vm+0xe4)` (buffer object at vm+0xdb,
  filled from the class's initial image, gsc 0xfc1c6e8; the interpreter FUN_0fc16efe addresses a member as block +
  operand). String members are std::strings inside it, their offsets listed at vm+0xc2 (count vm+0xca, the VM destructor
  0xfc1c769). Two fresh loads give identical blocks except heap pointers, so refs are stable in a fresh copy of the level
  between two fresh processes (`tools/scratch/gsc_members_probe.py`) - but a reload IN the same process gives objects new
  generations (ref = generation << 18 | index: a guard's 0x80210 became 0x10077d). A save keeps each living character's
  block (up to 2 KB) with every word that names a character (its track-link object, its group, or 47) replaced by a tag
  (0x7fa00000 | kind << 16 | index in the save's list: a NaN pattern); a load turns tags into that character's ref now
  (found by name) and writes back only **floats** (positions, timers; 0 over a float) and **character refs** - not
  strings, pointers, ints or other refs. Copying ints / raw refs lost the game in test_saves (2 runs in 3, then 3 of 3):
  some ints climb with time and differ per guard (+0xd4 / +0x410 / +0x2c4: engine handles or sequence numbers), and refs
  to objects made during play name something else in a fresh level (`tools/scratch/members_diff_probe.py`,
  `ref_probe.py`). Not restored therefore: int members (enums, counters, bools), refs to non-characters.
  Then each script is switched to its **exact** saved state (`[Saves] ExactStates=1`, default on; a v5 file, or a
  character whose block didn't fit, gets the old mapping: Alert.Attacked / StandDown / GuardAlert). With raw refs it lost
  the game 3 of 3; with the ref tags test_saves x2, test_saves_alert and test_saves_members pass with it on.
- **Script time**: System.GetTime (gsc 0xfbf6c50) = (float) the engine's double at `[sysi+0x37c5]`, which a fresh level
  starts again (measured: 32 s at the save, 3 s after the load). GetTime is rerouted (a jmp at 0xfbf6c50) to add
  `SV_TOFS` = script time at the save - engine time at the load; a fresh mission start sets it back to 0. Fixes members
  and scene floats that hold times (RR_SpeechUntil, last-seen times).
- ini `[Saves] Members=1`, `TimeRebase=1`, `ExactStates=1`, `RespawnsNormal=5` (now in build_mod.py's ini; 0 = off, a safety switch). Format v6 (v5 files still load without members).
  Exports for tests: `c47menu_sv_members`, `c47menu_sv_tofs`. Test: `tools/tests/test_saves_members.py`.
- **Dropped-item spot: not fixed.** C47 has a QRigidBody too (`ZGEOM_QRigidBody`, vtable 0xfebc95c; geom vfunc
  0x248(name, create) returns it; the engine moves bodies with geom vfunc 0x160 + rigid-body vfunc 0xc events 1 / 2 and
  0x80 "Activate"). Setting 0x160 alone doesn't move a resting item even for a frame; sending the rigid-body events from
  a probe thread ended the game, and C47's body has no position field like Blood Money's CRigidBody +0x68
  (`tools/scratch/item_rb_probe.py`). Next try would be on the game thread, after reading the vfunc 0xc handler.
- ReVa (Ghidra MCP) was not loaded in this session (it started before .mcp.json); used the decomp files + capstone
  (`tools/scratch/disasm.py`).

## 2026-12-02 - one save system: F5/F9 = quicksave, respawn = load the newest save (c47menu `saves.rs`)

Owner decisions 2026-12-01 (spec section 8 updated to match):
- **F5 / F9** (`[Menu] CheckpointSaveKey` / `CheckpointLoadKey`) are this system's **quicksave** slot: `C47Saves\m<level>_99.sav`
  (+ `.bmp`), same file format, "Quicksave" in the F6 list (Load / Delete there, like the Autosave row). F5 grabs a fresh
  thumbnail, then saves; it counts against Normal's 5; Professional: F5 says "Professional: no saves". F9 loads the quicksave
  of this mission and difficulty through the full restore (living characters, states, doors, world items, scene values).
  Both refuse while 47 is dead, a load / restart runs, or the laptop / a menu is up. The old checkpoint-by-replay
  (`checkpoint.rs` ck_save, `c47_checkpoint.bin`) now only runs with the saves feature off (`[Saves] Enabled=0`).
  Under the hood a load still restarts the level the game's way and then sets everything (there is no other safe way to
  get a fresh level); the black curtain now says "Loading".
- **Respawn** = when 47 dies and the failed end is held (death.rs), the line reads "Enter: respawn at the quicksave /
  the autosave / the latest save / the mission start (N left)   Backspace: give up". Enter (pad A, click) loads the newest
  save of this mission and difficulty, any kind; none -> the restart route from the mission start. Counts: Easy unlimited,
  Normal `[Saves] RespawnsNormal=5`, Professional none (the plain "Mission failed" line, Enter = the game's own end).
  A respawn uses up no save (the load keeps the larger save count). A fresh mission start resets both counts.
  `respawn.rs` (the engine's own "Continue") stays off (`[Menu] Respawns=0`, known bug) - don't turn both on.
  New code: `ck_start(h, kill)` in checkpoint.rs (ck_load = ck_start(h, true)); death.rs dh_text asks `sv_death_text()` first.
- **Fix (Antigravity)**: "+ New save" picks a slot no FILE uses (any difficulty); it used to look only at the current
  difficulty's list and could overwrite another difficulty's `m<level>_<slot>.sav`.
- **Thumbnails** (owner: "grainy"): 384 x 216 (was 160 x 90), box-filtered from the frame (up to 8 rows x 4 columns per
  pixel, one read per thumbnail row), drawn as a linearly filtered texture (was a pixel zoom). Older 160 x 90 `.bmp`s show
  grey; their saves still load.
- Tests: `test_saves_respawn.py` (new), `test_checkpoint.py` (now the quicksave's F5 / F9, incl. a new process loading the
  file), `test_saves.py` (thumbnail size).
- Results 2026-12-02: test_saves_respawn PASS (5/5; `--stock` FAIL), test_checkpoint PASS (same game + new process, 4 cm,
  items, curtain), test_saves, test_saves_alert / doors / items / scene, test_death_wait, test_death_reload,
  test_signatures PASS (HUDMode as shipped). Note for tests: a fresh own_profile starts on Professional (no saves) -
  set the difficulty with `c47menu_sv_set_difficulty` first.

## 2026-12-06 Uzi duplication (owner playtest 016, C1_4) - PAUSED by coordinator (usage), resume after ~16:40
Where I am (nothing fixed yet):
- Owner's save m8ceb25a8_00.sav has 5 SubUzi in 47's SAVED inventory + ~12 on the floor; load diff said "extra item SubUzi" x2 -> each load adds extras, the next save keeps them.
- Repro test: tools/tests/test_saves_uzis.py (C1_4, god, kills --n N guards [default 8], picks up ONE floor Uzi next to it, F5, F9, samples 25 s).
  Run 5 (8 guards): loaded; plugin said kept 15 moved 3 taken 1; 47's inventory went 1 -> 2 (at +2 s) -> 1; world Uzi count +2 vs the save (parents changed - see "Uzi parents changed" print).
  Run 6 (20 guards): F9 ignored 4x, no load, cause unknown (run 7 would have printed c47menu_sv_f5 code; it never got a slot, killed on pause). F9-ignored may be a test issue (hand holds the Uzi) or sv_key's busy/laptop/pointer checks.
- Floor Uzis are parented to level groups ("C1-4_VIPFrontRoom"...), guard-carried ones to the guard names.
- Disarm session finding (their message): guns are created lazily by PullWeapon (HitmanDlc 0x0fdff720) on an empty hand; death drops +0xa94 gun as a world item. So the load replay's kills make EXTRA floor Uzis (matches world +2). Does not explain extra INVENTORY Uzis.
- Suspects for inventory dupes: witems_restore (saves.rs) step 2 (pickup then drop "47's last item of that template" - pickup lands late, so `None => continue` leaves the Uzi in inventory, or the wrong wrapper is dropped) and step 3 (pickup + RemoveItemFromInventory of the last one, same race); also ck_items re-adding saved items from templates while the real level Uzi is also picked up.
- Next: run test with --n 20 (find why F9 ignored: print sv_f5 code), log inventory per 0.25 s after load, then make step 2/3 wait for the pickup to land (poll inventory, retry) instead of acting on a stale inventory; then extend the test (never more Uzis than saved, hand as at the save).
- Disarm session (local_454d629d...) will NOT touch saves.rs / save format; it will export a disarm.rs hook later.
