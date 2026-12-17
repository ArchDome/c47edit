# Hitman 2: Silent Assassin - how its mid-mission save/load works, and what C47 can take from it

Research only, game-free, 2026-12-04. Sources: `J:\Tools\ghidra_projects\decomp\hitman2.exe.c` (a memory-dump decompile of the Steam
exe: the engine DLLs enginedata / SDL_Engine / scriptinterfaces are merged in, and the exported engine classes keep
their names), `HitmanDlc.dlc.c`, `EngineData.dll.c`, `gsc.dll.c`, `hitman.exe.c` (C47), `HitmanBloodMoney.exe.c`, and
the REAL H2 save files in `...\Hitman 2 Silent Assassin\Save\` (decompressed to scratch and read; nothing copied
into the repo). ReVa was not available as a tool in this session, so everything below is from the text decompiles
plus the save files. Marks: **V** = read in code or in a save file, **I** = inferred, **?** = not established.
Addresses are image VAs of the decompile (H2 exe base 0x400000; C47 dll bases as in the decomp files).

## 0. Short answer

1. **H2 has a real generic serializer in the engine.** `ZSaveGame` / `ZLoadGame` are byte-stream writers/readers with
   numbered sub-buffers; roughly **166 classes each have a Save/Load virtual pair** (333 `ZSaveGame*`/`ZLoadGame*`
   typed functions, e.g. actor-like class `0x462420`/`0x462830` writes ~60 fields). Objects are written by reference
   (geom index, buffer offset), the scene is reloaded **normally from its level files**, and the saved state is
   **applied over the loaded level in place** while the normal "initialise all geoms" step is **skipped**. (V)
2. **Scripts are saved by the script DLL itself** through two virtual slots on `g_pScriptDll` (`+0xd0` save, `+0xcc`
   load). Their bodies are not in any decompile we have (the H2 SDL VM is not separable in `hitman2.exe.c`, and the
   Steam install ships no `SDL_Engine.dll`), but the save files show a script chunk with the script-interface list,
   owner geom names, `.sdl` paths, subscribed message names and binary member data. (V that it exists; ? exact VM
   fields such as instruction pointer and stacks.)
3. **C47 has none of this.** No `ZSaveGame`/`ZLoadGame`, no `SaveGame`/`LoadGame`/`SetSaveObject`, no `"%s\%d.%d"`
   save-file format, and no function with the serializer's call fingerprint anywhere in hitman.exe / EngineData.dll /
   gsc.dll / system.dll / HitmanDlc.dlc. C47's only "save" is the text profile `Hitman.sav` (campaign progress between
   missions). **The code cannot be called, because it is not there.**
4. **Verdict: keep capture-and-replay**, but copy H2's *design* for scripts: capture the whole VM image (members + state +
   IP + stacks + wait/event + wake time) per script and write it back **without running state entry code**, with
   engine-side follower/walk state restored first, all references as stable geom ids. Details in section 6.

## 1. Where save and load start

| step | H2 | where |
|---|---|---|
| Save UI | window class `ZWINDOW_SaveMenu`, registered in `FUN_005547e0` (0x5547e0), source `z:\code\hitman2\gui\savemenu.cpp`; ctor `0x554ab0`, registers msg `LoadSaveSetDifficulty` | V |
| Save "arm" | `FUN_00555de0` (0x555de0): reads scene value `LevelControlCode`, checks free disk (`FUN_005554c0`), then `ZEngineDataBase::SetSaveObject(engine, menu+0x9c)` - the menu object is stored in `engine+0`. `MainLoop` (0x422920) calls `SetSaveObject(this, 0)` each frame, i.e. the save is deferred to a fixed point of the frame | V |
| Save execute | `FUN_00555c60` (0x555c60): shows the `AllLevels/Interface/PleaseWait` text, then **`ZEngineDataBase::SaveGame(slot)` (0x41aad0)**; on failure shows `DiskError` | V |
| Load | **`ZEngineDataBase::LoadGame(slot)` (0x41af70)**: reads part 1, checks tag `0x40`, takes the scene path, `PopAllScenes` + `PushScene(scene)`, stores the slot in `g_pSysInterface+0x18a8`. The real scene change then runs (`ControlSceneChange` 0x421d50, `AllocSequence` 0x41da90). The menu-side call site is an indirect call and was not located | V (call site ?) |
| Load phases | `LoadGame1` (0x41b090, called from `ControlSceneChange` right after the scene is set up) and `LoadGame2` (0x41b1c0, called from `AllocSequence` after geoms exist) | V |
| Failure | `HandleLoadGameFailure` (0x41d950) sets scene value `bLoadGameFailed` | V |
| Delete | `DeleteSaveGame` (0x41ae90) removes `slot.1..3` | V |
| Save count | UI text keys `Objectives\SavesLeft`, `AllLevels/Interface/NoMoreSaves`: saves are limited per difficulty (a game rule, not an engine limit) | V |
| Hotkey | none found: no `QuickSave` string in the exe, nothing in `Keyboard.cfg`. H2 saves go through the menu | V |

**Files** (in `<game>\Save\`, `"%s\%d.%d"` = `dir\slot.part`, `ZSaveGame::Save` 0x429a30, `ZLoadGame::Load` 0x429f80):

- `N.1` header (57 bytes): buffer 0 = tag `0x40` + the scene path string (`C6-1\C6-1__MAIN`). Written first, so `LoadGame` can start the scene change without reading the rest.
- `N.2` (~5 KB, 16 KB raw): buffer 1: engine flags (`this+0xb9c`, `+0xb9d`, `+0x5d27`, `+0xb98`) + `SaveComVals` + `SaveMsgs`.
- `N.3` (190-280 KB, 1.3-1.5 MB raw): buffers 5..0x14 = the world (section 3 below).
- `N.blap` (~1.4-2 KB): the thumbnail slot, created by `FUN_00551330` (`"\%d.blap"`). Its content looked like raw memory, not an image: **?**.
- Container (all three parts, measured on 30+ files): `u32 compressed+?`, `u32 raw size`, `u32 6`, `u32 raw size`, `u32 compressed size`, 1 byte, then a **raw deflate** stream at offset 21 (zlib `wbits=-15` decodes it); inside, `u32 count` + `count x (buffer id, size, offset)` table, then the buffers. `ZSaveGame` keeps data in 5000-byte chunks per buffer and `Save` lays them out by buffer number (a sort in `0x429a30`).

## 2. Is it generic or a hand-picked list? Both layers exist

**Layer A: a generic per-object serializer (V).**
- `ZSaveGame` (vtable: 4 `SetBufferRange`, 8 `SetBufferNr`, 0xc `Add(uint)`, 0x10 `Add(void*,uint)`) with `operator<<` for int, float, double, bool, string, vector (named, 21 methods at 0x429360..0x429a30). `ZLoadGame` mirrors it (`Get`, `GetRefTabRaw`, `CheckMark` 0x5eff40, `GetSafePointer` 0x42a440).
- **Containers are written whole**: `AddRefTabRaw` (0x4295f0 / 0x429670 / 0x4296e0 / 0x429760) for the engine's `REFTAB`, `LINKREFTAB`, `LINKSORTREFTAB`, `LINKSORTTIMEPRIOREFTAB` (the sorted time-priority one writes id + time + priority = timers / event queues).
- **Pointers are written as references**: `AddSafePointer` (0x4297f0) writes `(kind, offset)`: kind 0 null / 1 bad / 2 offset in the static buffer / 3 anim buffer / 4 pool object; geoms are `GeomPtrToRef` indexes. Because the level is reloaded identically, indexes and buffer offsets are stable.
- **Per-class virtual pair**: each geom class implements Save(`ZSaveGame*`) and Load(`ZLoadGame*`) at fixed vtable slots. Examples: `0x462420`/`0x462830` (62 fields incl. geom refs, a 0x10-byte-per-item sub-array), `0x433eb0`/`0x4340c0`, `0x4f1140`, `0x590d40`/`0x590f40`, `0x5923c0`/`0x5925b0`, `0x412650`/`0x412750` (a 17-field manager: 2 doubles, ints, a bool), `ConstrainedParticleSystem::Save/Load/SavePositions/LoadPositions` (0x4dd8a0, 0x4dd990, 0x4dd7e0, 0x4dd840). The class's own code decides what is state and what is derived.
- A per-geom flag bit **`0x100000` (+0x3c)** marks "saved/loaded"; `ClearSaveLoadFlags` (0x41b620) clears it for all geoms after a load.

**Layer B: hand-ordered sub-systems in `SaveGame` (0x41aad0)** (V; the callee objects are virtual and anonymous):
1. buffer range 5..0x14 selected; flush/pause of the geom list (`g_pSysInterface+0x98 -> +0xad8` iteration);
2. `g_pSysInterface+0x189c` vtable `0x8c` (game-side manager, V call / ? class);
3. `FUN_004244e0` (0x4244e0): the **geom list** - per-geom ref table, then each live geom's own Save;
4. `g_pSysInterface+0x18a0` vtable `0x3c` (second manager, ? class);
5. **`g_pScriptDll` vtable `0xd0` = script save**;
6. `SetBufferNr(10)`, `g_pSysInterface+0x1704` vtable `0x88` (? sub-system), then `SaveZShotActivateList` (0x41aa90: the "new top base geoms" list, i.e. geoms that were activated/made dynamic at runtime);
7. part 2: `SaveComVals` (0x41b3c0) = scene `CCom` + global `CCom` (the named-value stores the scripts read), `SaveMsgs` (0x41f370: the 0x402-entry message-name table, so message ids stay valid).

Load mirrors it in `LoadGame2` (0x41b1c0): `+0x18a0 vt 0x40`, `+0x189c vt 0x88`, `FUN_004254b0` (geom list, load side, uses `LockEventCreation` / `UnlockEventCreation` around the phases), `+0x18a0 vt 0x44`, **`g_pScriptDll vt 0xcc`**, `+0x1704 vt 0x8c`, `LoadZShotActivateList`, then clears the slot (`+0x18a8 = 0`) and flags (`this+0xbaa = 0`, `IsLoading()` false) and finishes with a pass that calls a per-geom "loaded" hook on geoms with flags `0x4000 & 0x40000` and not `0x2c00`.

## 3. What the world part contains (measured on `Save\1.3`, C6_1)

Raw buffer sizes (id: bytes): 6:12, 7:11026 (geom ref -> record offset table), 8:21, 10:32796 (a page table of 0x1000 entries), 11:11382, 12:25448 and 14:4900 (ref tables of 0x18xx ids), 13:**924095 (the geoms: actor/anim/rigid-body class data)**, 15-17:~19 KB (a **class-name table of runtime-created geoms**: `ZGEOM_Action`, `ZGEOM_Inventory`, `ZSTDOBJ_VertAnim`, `ZGEOM_MatPosAnim`, `ZGEOM_QRigidBody`, `ZGEOM_ParamAnim` - re-created on load), 18:245 KB (item/GUI strings: `Pick up ...`, `TextButton`, `MultiLineText`), **19:113 KB (script chunk)**, 20:50 KB (per-geom records: id + a code pointer tag + type), 21:16 KB (floats: transforms). Buffers 11/12/14 are id lists.

Buffer 13 holds, per actor, animation names such as `Stand_Tense_Alt01` / `FA_standtense` (4 hits): **the current animation is saved by name**, so a patrolling or standing actor resumes mid-animation. `Alerts` also appears in buffer 13.

## 4. Scripts (question 3)

- Script instances are created at geom creation: `FUN_0043ce30` (0x43ce30) calls `g_pScriptIfDll` (`Geom_If` bound to `<ThisGeomRef>`), then `g_pScriptDll` vt `0x3c` (create from bytecode, owner geom ref) and vt `0x44` (start); delete = vt `0x58`; event send = vt `0x5c` / `0x60` (`FUN_0043cfe0` / `FUN_0043cfb0`). Per-frame tick: vt `0x9c` in `MainLoop`.
- **On load the script is created the normal way, then `LoadGame2` calls `g_pScriptDll+0xcc`, and the normal "init all geoms" call (`InitializeGeoms`) is skipped** (`ControlSceneChange`/`AllocSequence`: `if (IsLoading) LoadGame2 else InitializeGeoms`). So a script is **not** restarted from its first line: its saved state replaces the freshly created one. This is the answer to "how are `WaitForFollower` / `WalkToWayPoint` pairs restored": they are not re-derived, they are saved as part of each script.
- **Script chunk contents (V, buffer 19 of `1.3`):** the registered script-interface list (`GUI_If`, `TrackLnk_HM2_if`, `Item_If`, `LevelControl_if`, `Link_If`, `Scene_If`, `Sound_If`, `GuardArbiter_if`, `ConditionList_If`...), then a string pool of owner geom names and **script paths** (`scripts\C6\C6_1\K3Follow.sdl`, `IndianBase.sdl`, ...), the **message names a script subscribed to** (`msg_sound_shot`), and then dense binary: small ints (state ids, counts), floats (`0x40070a10` repeats = a member float), geom refs.
- **Shared variables:** `SaveComVals` writes the scene and global `CCom` named-value stores (`N.2`): `LastAlertTime`, `fFollowingHM`, `LevelControlCode`, `rEnemyPathFinder3`, `rActionController`, `iCarpetShop`, camera values, stat counters (about 580 names in a mid-mission save). In C47 terms this is what `scene_walk` covers, **plus** the object-valued (`r...`) and bool entries our `scene_walk` skips.
- **? Not proven:** whether H2 writes the VM instruction pointer, operand/handler stacks, wait mode and wake time (`+0xd0` body is not in our decompiles). The binary after the string pool is consistent with it, and an engine that skips `InitializeGeoms` must restore the running position some way, but treat it as **I**. To close it we need H2's SDL VM code (`scriptdll.cpp`, only 2 `RegisterZMsg("ScriptEvent")` call sites are in the exe decomp) or one differential save test (save twice a few seconds apart, diff buffer 19).

## 5. Level reload vs in place; bodies, sounds, alarms, awareness (question 4)

- **Level is reloaded, then patched in place** (V): `LoadGame` only pushes the scene; geoms are created by the normal path from the level files, then `LoadGame2` overwrites them by index. This is the same shape as C47's capture-and-replay, except H2 patches the *objects' own memory with the objects' own serializer* instead of calling game natives.
- **Bodies / ragdolls:** actors are geoms, so a dead actor is just a saved actor with a dead state and its animation name; `ZGEOM_QRigidBody` instances are in the runtime-geom class table (V). Whether the *ragdoll bone pose* is serialised is **?** (the class pair was not identified).
- **Dropped items / runtime geoms:** class-name table + `SaveZShotActivateList` (V).
- **Sounds:** the engine's sound state is in the `+0x1704` sub-system buffer (11) and in `CCom` (`SoundStreamsRunning`, `MaxSoundStreams`); a playing sound's position is **?**. Music/ambient: not seen as a separate chunk.
- **Alarms and awareness:** no separate "alert system" chunk. The alert time and similar are `CCom` values (`LastAlertTime`), the guard's current suspicion lives in its script members (state, ints) and in the actor class fields; both are saved by the generic paths above. Which actor field is "awareness" is **?**.
- **Timers / events:** the time-priority ref table writer (0x429760) is the engine timer/event queue; ZMsg ids are remapped through `SaveMsgs`/`LoadMsgs` (0x41f3b0), so queued events survive.

## 6. Equivalents in C47 (question 5)

| H2 piece | C47 hitman.exe / EngineData / gsc / Dlc |
|---|---|
| `ZSaveGame` / `ZLoadGame` (0x429360 / 0x429f10), `Add` virtuals, `AddRefTabRaw`, `AddSafePointer` | **absent.** No such classes; the call fingerprint (5+ calls of a stream vtable slot `+0x10` with `(ptr,size)` in one function) occurs in **0** C47 functions of EngineData/gsc/hitman.exe/system.dll and in no HitmanDlc function with more than 2; in `hitman2.exe.c` there are 55 such functions, top counts 12, 10, 10, 9, 9. |
| `ZEngineDataBase::SaveGame/LoadGame/LoadGame1/LoadGame2` | **absent.** EngineData.dll has no `Save*` / `Load*` symbols or strings (only `_ZGEOM_ConfigLoader`, `Error loading world/tex`, `Unable to load scene`, `Reload*` dev commands). |
| Per-class Save/Load virtual pairs | **absent** (no function takes a stream and walks fields; classes have no such virtuals as far as the decomp shows). |
| `g_pScriptDll +0xd0 / +0xcc` | **absent**: `gsc.dll.c` has zero `save` strings. The C47 VM layout is the one in `re-saves-engine.md` section 1.1 (IP `+0xe8`, member block `+0xdb`, stacks `+0x29/+0x35`, run mode `+0xff`, wake time `+0xfb`); nothing writes it out. |
| `CCom` scene/global stores | present (C47 scene store / `lGlobalStatusReftab` etc.); no serializer around them. |
| What C47 *does* save | text profile **`Hitman.sav`**: `FUN_0fd24ce0` (HitmanDlc 0xfd24ce0) writes `Version`, `CurrentSavegame`, `MouseCon`, `Difficulty`, `Current`, per save `LevelSave{ Credits, Level, Clothes, Weapon... }`; loader `FUN_0fd254c0` (0xfd254c0, "Unable to load savegames from file"), `StateLoadGame` window state (0xfd3b8a0), `Could not write savegame file` (0xfd3d9a0). Between-mission progress only. |
| Comparison: Blood Money | has a different, rewritten system: `SaveGame#%i.control` / `SaveGame#%i.data` (`FUN_00674e40`, 0x674e40; `SaveGameList` at 0x679a50, `bLoadGameFailed` at 0x69cdf0). Not read in depth; it is Glacier 2, so no help for the C47 engine either. |

So the "same serializer present but disabled" case **does not apply**: it was never in the Glacier build C47 shipped with (this matches `saves-research.md`: "Hitman 2 and later added a serializer").

## 7. Verdict and what to take (question 6)

**Can we reuse or call H2's serializer? No.** It is not in C47, the object memory layouts differ, and porting it would mean writing Save/Load for every C47 class (the work H2's programmers did for ~166 classes). H2's *shape* is a validation of our model (reload, then restore in place, skipping the init step), not a thing to link against.

**Keep capture-and-replay for objects and bookkeeping** (it already works for 47, items, doors, characters, scene ints/floats). Techniques from H2 that map onto the frozen patrol chains:

1. **Do not run state entry code on load; restore the running script.** H2 skips `InitializeGeoms` and loads the script's saved state onto the freshly created instance. Our "restart the state from its first instruction" is what leaves `WaitForFollower` / `WalkToWayPoint` desynchronised (the officer restarts its wait, soldiers restart their walk, nobody sends or receives the event the other expects). Spike: capture, per patrol-chain member, the **full VM image** (11 dwords from `+0xe8` = IP and friends, operand stack `+0x29`, handler stack `+0x35/+0x3d`, `+0x25/+0x31`, run mode `+0xff`, wake time `+0xfb`, the member block, and the frame base `+0xf0`), and write them back **in place** with the script paused (no `switchState`). Wake time must be rebased to the new script clock (we already offset the script time). Do it for the whole chain together (officer + followers) in one tick so no one runs between the writes. This is the "full VM-image" option that `re-saves-engine.md` called risky; H2 is evidence that the engine design supports it, not proof of the details (section 4, **?**).
2. **Event subscriptions are part of a script's saved state** (`msg_sound_shot` in the chunk). A waiting script (`+0xff == 4`, event at `+0x31`) must get its wait event back; a script that restarted its state instead re-subscribes to a *new* event and never sees the one the other member sends. Capture `+0x25/+0x31` with the image.
3. **Save engine-side follower state with the actor, by reference.** H2's actor class writes its own fields (current anim name, path/track objects, geom refs). C47: the path follower / walk routine object (target waypoint index, speed, walking flag, `1.3` in `saves-design-v2.md`) must be restored **before** the script is resumed, and waypoint/leader/follower references must be stored as **geom refs / names**, never pointers (H2: `GeomPtrToRef`, `AddSafePointer`). The level is rebuilt identically, so names/indexes resolve.
4. **Restore in two phases with event creation locked** (H2 `LockEventCreation` around `FUN_00426300/00425d00`): phase A all objects' data, phase B scripts, phase C a "loaded" hook; during restore, queued/new events are blocked so a half-restored script cannot fire into a half-restored partner. For us: freeze script time (the time scale trick already exists), patch everything, then release the freeze once.
5. **Save at a fixed frame point** (H2: `SetSaveObject` arm, executed at one place in `MainLoop`). We already capture on the game thread; keep it at one fixed point per frame, never from inside a script call.
6. **Save the current animation by name** with each actor (H2 does): without it a walker restored at a waypoint plays the idle/stand pose and the follower logic waits for an anim-end event that never comes. Check whether `walk` freezes are really an animation-completion wait.
7. **Save scene values of all types** (objects `r...`, bools `b...`), not only ints/floats; H2's `CCom` save writes the whole store.
8. **Fallback that needs no VM image:** make patrol chains restart *as a unit* from a consistent start state (already done in `saves` 2026-12-04: "patrol groups restart as a unit after a load + post-load watchdog, C4_1 frozen movers 10 -> 4"). Keep it as the safety net for scripts the image path cannot handle.

**Suggested order:** (a) one differential experiment, no engine work: in the saves worktree dump the VM image of one frozen chain member before F5 and after F9 and see which of `+0xe8 .. +0xff`, `+0x25/+0x31` differ from a fresh start; (b) write the image back for that member only, with its partner untouched; (c) widen to the whole chain. Cost estimate is low for (a), medium for (b)/(c); the risk is IP/stack values that embed absolute pointers (to be checked by (a)).

## 8. Open questions (what would close them)

- H2 `+0xd0`/`+0xcc` bodies: needs the SDL VM code (a decompile of a build that keeps `SDL_Engine.dll` separate, or ReVa on the live project to follow the `g_pScriptDll` vtable). One differential save pair (diff buffer 19) gives the field layout without code.
- Ragdoll pose, playing-sound positions, and the exact actor awareness fields: unknown; read the actor-like Save at 0x462420 against the actor class layout.
- The `.blap` thumbnail content and where `LoadGame` is called from the load menu.
- Whether `N.1`'s first u32 pairs carry a checksum.

## 9. Index of addresses (H2 `hitman2.exe.c`)

`ZSaveGame` 0x429360 (ctor), `Save` 0x429a30, `Add` 0x4295d0/0x4295e0, `AddRefTabRaw` 0x4295f0/0x429670/0x4296e0/0x429760, `AddSafePointer` 0x4297f0, `AddSaveInfo` 0x4298f0, `ZLoadGame` 0x429f10, `Load` 0x429f80, `GetSafePointer` 0x42a440, `CheckMark` 0x5eff40; `ZEngineDataBase::` `SaveGame` 0x41aad0, `LoadGame` 0x41af70, `LoadGame1` 0x41b090, `LoadGame2` 0x41b1c0, `IsLoading` 0x41b3b0, `SaveComVals` 0x41b3c0, `LoadComVals` 0x41b410, `ClearSaveLoadFlags` 0x41b620, `SetSaveObject` 0x41aac0, `SaveMsgs`/`LoadMsgs` 0x41f370/0x41f3b0, `DeleteSaveGame` 0x41ae90, `HandleLoadGameFailure` 0x41d950, `SaveZShotActivateList`/`Load...` 0x41aa90/0x41aa60, geom-list save/load `FUN_004244e0` / `FUN_004254b0`, `MainLoop` 0x422920, `ControlSceneChange` 0x421d50, `AllocSequence` 0x41da90; script geom bind `FUN_0043ce30`; save UI `FUN_005547e0`, `FUN_00554ab0`, `FUN_00555c60`, `FUN_00555de0`, thumbnail `FUN_00551330`.

C47 (HitmanDlc.dlc.c): `FUN_0fd24ce0` profile writer, `FUN_0fd254c0` profile loader, `_ZWINGROUP_StateLoadGame` 0xfd3b8a0, `FUN_0fd3d9a0` write error. EngineData.dll / gsc.dll / hitman.exe: no counterparts.
