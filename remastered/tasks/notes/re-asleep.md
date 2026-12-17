# re-asleep: knocked-out ("asleep") characters, H2 / Contracts / C47, and a plan for C47 (2026-12-03)

Game-free research for the syringe work (owner, FIXES "Gameplay (new)": *"Syringe: do NOT refuse targets; knocked out =
asleep (ragdoll), you must shoot them to finish (H2+ has this code). Supersedes TargetPolicy=0."*) plus a cut-level /
bonus-jungle feasibility note (part 2). Builds on `re-nonlethal.md` (syringe item, strike path) and the plugin
`plugins/c47menu/src/sedative.rs`.

Sources: `J:\Tools\ghidra_projects\decomp\hitman2.exe.c` (H2, image base 0x00400000) and `HitmanDlc.dlc.c` (C47,
0x0fcc0000); string scans (read locally only) of the owner's H2 and Contracts installs (`HitmanContracts.exe`
has no decompile); C47 scripts from the clean install (`AllLevels/Std/being.sdl`, `Guard.sdl`). Nothing run in game.
**V** = read in code or data, **I** = inferred, not checked.

## Short answer

- **Hitman 2 (V):** chloroform is a close-combat action. The hero builds action 0x1000000d (0x00519f60 / 0x0051b300,
  ctor 0x005242c0, the `Chloroform` clip at hero +0x385*4), and it sends the victim **`MSG_DAMAGE` with damage type 3**
  (0x00524820; the wire / melee send type 4 / 5 at 0x00523110 / 0x00521ee0 / 0x00522540). The victim's damage-action
  class (ctor 0x0050d960, step 0x0050e120) places the body for types 3 and 4. The victim plays `Reg_Male_Chloroform` /
  `Female_Reg_Chloroform` (names in every level's BUF) and moans (`c_Male_Unconscious1/2.wav`). The script DLL gets a
  **`CharacterUnconscious`** event (registered at 0x00568850). The stats screen splits **Enemies Killed / Enemies Harmed**
  and Innocents Killed / Harmed. Guards who find one show **"Guards found an unconscious person"** (locale key
  `UnconsciousBody`). The only wake-up in the data is scripted: C5-1's sleeping lieutenant
  (`ArmySheikLieutenant_Sleeping` / `_Wakes_Up`). There is **no generic wake-up**, so an unconscious NPC stays down
  (I: I did not find the code that decides this).
- **Contracts (V, exe strings at 0x371a70..):** the track-link script API has **`SetActorDead`, `IsBodyUnconscious`,
  `SetBodyUnconscious`, `IsBodyReported(int bReported)`**, next to `IsDragEnabled` / `FreezeActor`. So an unconscious
  NPC is a **body (actor dead) with an "unconscious" flag**, and the body-reported flag works the same for both
  (I: no decompile, so the flag's use isn't traced). Levels carry ~90 `Unconscious_E_M*` moan lines (C01-1 SND) and the
  same "Guards found an unconscious person" text. `HeyWakeUp` is a level message (Beldingford list), not an engine
  wake-up. **The owner's "H2+ has this code" holds for the flag and the moans. A shot "finishing" a sleeper isn't
  visible in strings.** In both games, shooting a body that is flagged unconscious makes it a kill (I).
- **C47 today (V):** there is no unconscious state. The syringe hit is an instant death in `being.sdl`. But the engine
  has everything an "asleep" body needs:
  - **`TrackLinkObj.Die()`** marks the character dead (+0x76e = 1): drag, take clothes and guards finding the body all
    key on that flag.
  - **`BecomeRagDoll`** (0x0fe009f0) gives the lying ragdoll.
  - **`ResurrectFromRagDoll`** (0x0fe00bf0) undoes it: it sends `MSG_Resurrect`, clears +0x76e, re-adds him as a seer
    (`Msg_ObjectDel` + `Msg_SeerAdd`) and re-adds the TakeClothes / Actions entries. `being.sdl` even has an unused
    `Respawn` state that uses it.
  - **The objective / kill bookkeeping all runs from the script's `Dead` state** (`OnDead`, `ActorDeadRef`,
    `KillPerson`), not from `Die()`.

  So "asleep" = run `Die()` + ragdoll **without** the `Dead` state, and run `Dead` later when 47 shoots the body.
- **Recommended:** a build-time script injection into `being.sdl` (an `RRAsleep` state), plus one plugin hook so a shot
  reaches a sleeping body's script. Targets are allowed: a sedated target's objective completes only when he is shot.
  Wake-up is an option, default off (H2 / Contracts don't wake). Details below.

## 1. How the C47 death path works today (V, `AllLevels/Std/being.sdl`, shared by every character)

1. The syringe strike (hero 0x0fde7db0) sends `ProjectileHit` to the victim. The track-link handler 0x0fdf34d0 routes
   message id +0x899 to **0x0fdfe170**, which builds `SE_ProjectileHit` for the VM, but **only if the character is
   alive** (`+0xa43 != 0 && +0x76e != 1`, line 48 of that function). For a dead body it only applies the impact (vfuncs
   0x6c0 / 0x904) and the script never hears the shot.
2. The hit-animation chooser 0x0fd9c1f0 gives a syringe hit (`Hands` 5 + `*Poison*`) **`Hitanim = "Die_Poison"`** and a
   negative damage (instant).
3. `being.sdl` `SE_ProjectileHit` (lines 641-683): damage < 0 → `iDead = 1`, `Strangulated` state, `TrackLinkObj.Die()`,
   `OnStrangulate()`, play `Die_Poison` (damage -1) or a segment of it.
4. `Strangulated` waits for the clip, then `OnPreKilled()` → `Killed` → `BecomeRagDoll(...)` → `Dead`.
5. `Dead` (430-445):
   - `OnDead()`: target scripts send `ObjectiveCompleted`; must-live NPCs fail the mission here.
   - `DisableDialog()`.
   - `SendCommand_i(iRefHitman, "ActorDeadRef", ref)`. LevelControl 0x0fd07180 counts the body (+0x14c), sets scene bool
     `b<name>` and runs the per-level C++ ActorDead overrides (C1_1, C1_2, C1_3, C3_1 objectives, re-objectives.md §5).
   - `SendCommand_i(LevelControl, "KillPerson", iDNACode)`.
   - Then `SleepForEver`.
6. Guards: `Guard.sdl` sees a body with `TrackLinkObj.isDeadBody(ref)` (native at LAB_0x0fdfe840) → `ApproachDeadBody` →
   `ExamineBody` → `DisplayInfo("AllLevels/Info/FoundDeadDress/<suit>")` and two look-rounds. A stripped body
   additionally makes 47 the target. `rr_body_blame.py` already patches `ExamineBody`.
7. sedative.rs today: snapshots the dead flags before the strike and records the first character to die within
   SedateMs as **sedated** (rating counts it as non-lethal). `TargetPolicy=0` refuses the syringe on targets, because a
   sedated target would complete the objective anyway (it dies).

## 2. Design for C47: asleep = down body, death deferred

### 2a. Script side: `tools/rr_asleep.py` (new, feature `asleep`, default off; needs `syringe` + `script_size_limit`)

Patch each level's copy of `AllLevels/Std/being.sdl`, the same way the other rr_* script tools do (compile check
with `tools/re/compile_check.py`).

- **The hook:** in `SE_ProjectileHit`, at the top of the `iDamage < 0` branch:
  `if (ev.Hitanim == "Die_Poison" && !iDead) { ...asleep...; return/handled }`.
  The hit anim **is** the syringe marker (chooser 0x0fd9c1f0), so no plugin flag is needed and the wire / knife paths are
  untouched.
- **Asleep entry** (instead of `Strangulated`):
  - `iDead = 0` is kept: the script is alive.
  - `TrackLinkObj.Die()`: engine dead flag. Drag, clothes and guard discovery all work, and sedative.rs's dead-flag
    detection still sees him, so the sedated list keeps working.
  - Play `Die_Poison` (or the `PlayAnimSegment` form, as stock).
  - `Com.SetSceneInt("RRSed" # TrackLinkObj.Ref(), 1)`.
  - `switchAbsDerivedState(RRAsleep)`.
  - Leave out `OnStrangulate`, `OnPreKilled` and `Killed`.
- **`state RRAsleep()`:**
  - `waitForLastAnim()`, then `TrackLinkObj.BecomeRagDoll(0,0,0, 0,0,0, 0)` (the lying ragdoll, as `Msg_InstantDeath`
    does). BecomeRagDoll's own "not dead yet" branch (0x0fe00690) is skipped because +0x76e is already 1.
  - `DisableDialog()`: the Talk action must go (see re-saves-engine.md: the Talk offer is an engine action).
  - Optional moan loop: every 8-15 s (`System.Random`), `TrackLinkObj.PlaySound("*Unconscious*")`, if the level has
    such sounds (§2e).
  - Handlers:
    - `SE_ProjectileHit`: finish (below).
    - `Msg_InstantDeath`: finish.
    - `UnknownEvent:{}`: swallow everything else, as `SleepForEver` does.

    (I) A derived script's own handler for the same event may run first. Check the GSC dispatch order on one guard;
    `Strangulated` relies on the same swallowing.
- **Finish** (the shot): clear the scene int, `iDead = 1`, `iHitPoints = -1`, `OnPreKilled()`,
  `switchAbsDerivedState(Dead)`. Stock `Dead` then does all the bookkeeping: target objective, `b<name>`, body count,
  KillPerson, C++ ActorDead overrides. Scripts that override `Dead` (Ort-Meyer, C5_2 Scientist.sdl: the triumph
  sequence) still run because it is `switchAbsDerivedState`.
- **Guards:** a patch to `Guard.sdl` `ExamineBody`, after body_blame's patch and composed with it in one builder pass:
  if `Com.GetSceneInt("RRSed" # rBody)` then show `AllLevels/Info/FoundUnconscious/<suit>` (new locale keys written by
  the builder, I: the locale tool path) instead of FoundDeadDress. Everything else stays the same: H2 / Contracts treat
  unconscious bodies as bodies, and the alert / blame logic doesn't change.

### 2b. Plugin side (sedative.rs)

- **Finishing shot:** a dead body never gets `SE_ProjectileHit` (step 1 above).
  - Hook **0x0fdfe170**, either at its one direct call in 0x0fdf34d0 (the `+0x899` branch, `FUN_0fdfe170(SE_ProjectileHit,
    hit)`; the exact call-site address still has to be read in the disassembly) or with a prologue detour.
  - If the character is in the sedated list, `+0x76e == 1`, `[Syringe] Asleep=1`, and the shooter (0x0fdf3380, as the
    function reads it) is the hero: set +0x76e = 0, call the original (the script gets a normal `SE_ProjectileHit`,
    and `RRAsleep` runs the finish), then set +0x76e = 1 back.
  - Mark him killed in the plugin: a new `sd_unsedate(tlo)` removes him from SD_SED / SD_SEDN, so rating counts a
    kill.
  - Melee on a lying body isn't possible: the hero's strike needs a standing victim in front, so the owner's "shoot to
    finish" is the only way.
- **Targets:** with `Asleep=1`, `TargetPolicy` defaults to 1 (allow). The target's objective waits for the shot.
  Exiting with a sleeping target leaves the objective open, the same as leaving him alive.
  - **Must-live NPCs** (C2_1 Ivan, C4_1 IndianChief / IndianBrother, C1_4 HerbShopOwner / CIAAgent; re-objectives.md
    §5) don't fail the mission when sedated, because `OnDead` never runs.
  - But **scripts that need them to act** (Ivan delivering, the C4_1 chief) would stall. Add `[Syringe] NoSedate=<object
    names>` (data-driven, a default list from re-objectives.md §5). For those, refuse with the existing toast, as
    TargetPolicy=0 does today.
- **Saves:**
  - The scene ints `RRSed<ref>` are ints, so the saves session already restores them.
  - Sedated names: c47menu_sedated_name / c47menu_sedate_restore already exist.
  - (I) Refs are probably not stable across a fresh level load. The saves session's restore should, per sedated name,
    put the restored body back to asleep: place → `Die` → ragdoll → script state RRAsleep (exact_state, re-saves-engine
    option A) and rewrite `RRSed<newref>`. Coordinate with the saves session (saves*.rs is theirs).

### 2c. Wake-up (optional, `[Syringe] WakeAfterS=0` = never, the default)

- Engine support exists (`ResurrectFromRagDoll`, V). `RRAsleep` would `sleep(WakeAfterS)` (passed in through a scene
  int the plugin sets from the ini at level start), then:
  - `TrackLinkObj.ResurrectFromRagDoll()`, `iDead = 0`, `iHitPoints = MaxHitPoints`;
  - clear `RRSed<ref>`;
  - `switchAbsDerivedState(Begin)`, or an alerted state for guards;
  - the plugin unmarks him (not a kill, not sedated: "woke").
- **Problems:**
  - No get-up clip in C47. H2 has one only for the C5-1 lieutenant; it could be converted from the owner's copy like the
    crouch clips (`tools/anm_crouch_port.py`).
  - A resurrected nude NPC stays nude.
  - Waking while 47 drags him (check `IsDraggingBody`; postpone).
  - Waking inside a closet / hidden spot.

  Not worth it for the first version, and the series doesn't do it.

### 2d. Visuals

- `Die_Poison` exists only for skeletons 07 and 10 (re-nonlethal.md). Elsewhere, copy it to the NPC skeletons with the
  `rr_frisk_anim.py` technique, or use `Die_Carrot`.
- The ragdoll takes over after the clip either way, so the body lies like a corpse (owner: "ragdoll").

### 2e. Sounds

- C47 has no unconscious moans.
- Option: an install-time conversion from the player's own Contracts copy (`Unconscious_E_M1_*`), the same model as the
  crouch port. Never shipped, never in git (AGENTS.md: game files stay local).
- Without them, the moan loop is skipped.

### 2f. ini (all new keys default off / stock)

`[Syringe] Asleep=0` (1 = this design), `TargetPolicy` (forced to 1 when Asleep=1 unless set), `NoSedate=` (object
names), `WakeAfterS=0`, `MoanEveryS=0`; feature `asleep = no` in features.ini for the script builder.

### 2g. Risks

- **The same `Guard.sdl` / `being.sdl` is patched by other builders** (body_blame, hitman_oneliners, lure, garrote_drag).
  One composed pass in build_mod order, plus script_size_limit. The compile check catches a conflict but not wrong logic.
- **(I) The `Hitanim` string on skeletons without `Die_Poison`:** the chooser returns the name either way; check with one
  run on a skeleton 01 guard.
- **Events during the clip, before `RRAsleep` swallows them:** `Strangulated` has the same window; it doesn't swallow
  `SE_ProjectileHit`, and stock is fine with it.
- **The finishing-shot hook writes +0x76e for the length of one call.** It runs on the game thread inside the handler, so
  nothing else can see the change.
- **Explosions / fire on a sleeping body** go through other damage paths: those don't finish him (a known gap; the same
  hook would need the explosion message).
- **Level scripts polling `isDeadBody(target)`** (rather than waiting for OnDead) would treat a sleeping target as dead.
  A grep of the level scripts for `isDeadBody(` with a target ref is part of the build-tool work (I: none seen in C1_4).

### 2h. Tests to run (when built; game slots)

1. `test_asleep.py` (C5_1 or a level with the syringe, headless, own ini Asleep=1):
   - Sedate a guard: dead flag 1, script state `RRAsleep` (vm+0xb9), scene int `RRSed<ref>` = 1, sedated count 1,
     body count +0x14c **unchanged**.
   - Shoot the body: state `Dead` → `SleepForEver`, +0x14c +1, sedated count 0, rating kill +1.
2. A target (C1_4 TriadLeader with the syringe transplanted, or a level with one): sedate → objective not done; shoot →
   `EliminateLeeHong` done.
3. NoSedate: the syringe on C2_1 Ivan → refused, toast.
4. A guard finds a sleeping body → `FoundUnconscious` text; alert / blame unchanged.
5. Drag and take clothes from a sleeping body work. A shot afterwards still finishes him.
6. Regression: wire / knife / gun deaths are unchanged (the Hitanim gate), and Asleep=0 is stock.
7. Saves (with the saves session): F5 with a sleeper, F9 → still asleep, and shooting him still finishes him.

## 3. Cut levels / unreachable areas, and the bonus jungle (part 2)

**What exists (V):**
- No cut LEVEL survives in C47's data (re-cutcontent.md B, FIXES line 9): no C6 / C7 / bonus / multiplayer map name in
  any binary or pack.
- Every `Pack.SPK` lists the area zips of all levels. That is an editor catalogue, not hidden geometry.
- New today: a scan of every level zip for script files no object references (scratch script, read-only) found only
  three, and all are include files, not cut actors:
  - `C1_2_CheckSuit.sdl` (an IsPriorityDress helper);
  - `C4_3ValidateAttack.sdl` (the jungle-suit attack rule + mosquito idles, included by C4_3 guards);
  - `C5_2 CloneEvents.sdl` (event declarations).

  Every character script in every level is used.
- **Unreachable but present:**
  - (a) Areas behind the invisible walls by the water: C1_4 waterfront, Rotterdam, C4_1, Lee Hong's garden. These are on
    the BOARD for the levels session.
  - (b) Script paths that never run: C1_4 basement password scene, P4; the C2_1 `PlaceTrackingDeviceSuitcase` cutscene
    path (re-cutcontent B).
  - (c) Old props: `*_Old` clothes, `Remote_old`.

  A systematic geometry check needs either a game run (noclip / camera flight) or an offline pass that compares each
  level's rooms / locations with its path-finder nodes (rooms without nodes = unreachable candidates). Not done; a
  candidate follow-up.

**Bonus jungle** (FIXES: *"super foggy, very short draw distance, visibility hampered for player AND guards"*):
**feasible, mostly data.**
- **Base:** C4_1 (largest open jungle, the U'wa). Build a modified copy `C4_1_Bonus.zip` at install time from the
  player's own files.
- **Fog (V, data):** C4_1's `Pack.SPK` has a `ZPICOBJ_CameraFog` object `_FogDist_01` with `CameraFogBegin` /
  `CameraFogFull`. c47spk can rewrite them (e.g. 5 m / 25 m, from an ini). Also check `ZSTDOBJ_DisableFogAndZBuffer`
  (4 objects: sky / horizon pieces, which must stay unfogged or be removed). (I) Whether the renderer's far clip follows
  the fog distance. If not, the graphics session's c47gfx can clamp the GL far plane / force GL fog for this level only.
- **Guards' sight (V, script):** `Guard.sdl` sets the vision range via `TrackLinkObj.SetVisRange(range, speed)`, with
  script defaults `fRelaxedVisRange = 30.0`, `fAlertVisRange = 50.0`, `fRelaxedVisSpeed = 2.0`, `fAlertVisSpeed = 50.0`.
  The native is at LAB_0x0fe02850, next to `SetSight(fFOVH, fFOVV)` (0x0fe028d0, writes cos(FOV/2) to +0xa04 / +0xa08).
  The bonus copy's `Guard.sdl` gets e.g. 10 / 18 m (ini). Hearing (noise.rs) can stay, so the player has to be quiet,
  not just unseen.
- **Mission:**
  - Cheapest: C4_1's own objective (Idol Secured, the IndianChief script) in fog, as a "Fog of War" variant.
  - A new goal (e.g. eliminate N patrol officers, then exit) needs scene ints and the mod's own completion
    (`SetMissionStatus` / TerminateLevel, as the level scripts do). C4_1's LevelControl only knows "Idol Secured".
- **Launching it:** the mission list is HitmanDlc's level table (re-objectives.md, per-level LevelControl classes,
  C4_1 = 0x0feb293c). A 13th mission isn't needed: the plugin swaps the load path to `C4_1_Bonus.zip` when the bonus is
  picked from the mod's mission select (newgame.rs / the free-play screen in SPEC_DIFFICULTY_AND_PROGRESSION). (I) Where
  the path string is read at load still has to be found. C4_1's LevelControl class stays, which is what keeps its
  objective working.
- **Effort:**
  - Builder (fog props + Guard.sdl constants + compile check): S-M, game-free.
  - Path swap + menu entry: M (one RE item + a game test).
  - New objective: M.
  - Visual check of fog against the sky and far plane: needs a game run.

## 4. Follow-ups

- The weapons session: build §2 (rr_asleep.py + sedative.rs changes). The ini keys and tests are above.
- The saves session: restore sleepers (§2b Saves).
- Levels / graphics: the bonus jungle builder and the far-plane check.
- Optional offline "rooms without path nodes" scan for unreachable areas.
