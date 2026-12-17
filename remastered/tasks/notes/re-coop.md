# Co-op (second player as Agent 48, split screen): feasibility study (game-free, 2026-12-02)

Static research only: HitmanDlc / EngineData read with capstone, plus the project's own notes and plugin sources.
Nothing was run. Addresses are HitmanDlc (preferred base 0x0fcc0000) unless another DLL is named. "RE item" marks
what still needs a debugger or a game run.

**Verdict: feasible as a mod, in stages.**
- **Stage 0 is realistic:** a second controllable 47 driven by a pad, on the same screen, ignored by the AI.
- **Stage 1 is realistic:** split screen, after one more RE step (the world-render call).
- **Stage 3 is the expensive, risky part:** making the guards, scripts and missions treat BOTH players as "the
  Hitman". The engine is single-player through and through: one input manager, one `HitmanGround` scene reference
  used in 78 places, one camera, one HUD.

## 1. Can the engine host two heroes?

**The class allows it.**
- The hero class (vtable `0x0fec9eb4`; constructors write it at `0xfdda7fb` / `0xfddb220`) keeps an instance count:
  global `0xff05bf8`, incremented in the constructor at `0xfddaad8` and decremented in the destructor at `0xfddb245`.
- The first instance builds shared static data (`call 0xfdd7ea0`). Nothing in the constructor stores "the" hero in a
  global. Two hero objects can therefore exist at class level.

**But "the player" is a scene name, not the object.**
- Scripts take 47 from `Com.GetSceneInt("HitmanGround")` (scripts' `iRefHitman`).
- The C++ resolves the string `"HitmanGround"` (0xfedff14) from **78 code sites**: level classes, UI, items, LevelControl
  and AI helpers.
- Related globals: `strHitmanInventory` / `strHitmanDress` (carry-over between missions), `SetHitmanPos` (level
  teleports, 0xfcf77e8), `HitmanDisabled` (cut sequences, 7 sites).
- All of these follow hero A only. A second hero is a full player character, but invisible to that whole layer.

**Plugins assume one hero too.** `restart.rs hero()`, `saves.rs SV_HERO` and `suspicion.rs sus_hero` take the first
object with the player vtable. With two heroes they must pick the one `HitmanGround` points at (hero A) and know hero
B explicitly.

**Creating hero B.**
- **Data route (recommended):** add a second Hero object to the level at build or install time, as testcopy and the
  level tools already insert and move objects. The ZDEF / Pack.LGT absolute-id fixes for inserted objects are known
  (FIXES.md 2194-2204). The loader creates it like 47, with animations, collision and weapon slots, at no runtime risk.
- **Runtime route:** not available. No object spawn for characters is known; only items (`Item.CreateItem` /
  MSG_ADDITEMTOINVENTORY).
- **RE item:** check that the Hero object's own scripts (if any) and the level's `HitmanGround` assignment take
  "the first" Hero, not the last.

## 2. Input routing for two players

The engine has no joystick code. All gameplay input is global:
- input manager `[sysi+0x37b1]`, vfunc 0x24(action name) = "is pressed"
- mouse accumulators `sysi+0xa95` / `+0xa99`
- one window

The hero reads it in its input step, player-vtable slot **0x858** (`0xfdf0c60` → `0xfdf0c80`): `DropBody`, `Sneak`,
`LeanOut*`, `Run`, `WalkForward` … all through `[sysi+0x37b1]` vfunc 0x24, then ORs the result into `+0x3034`.
- The NPC class (vtable `0xfeca998`) fills the same slot 0x858 with its AI (`0xfdf90a0`), called from its tick
  `0xfdf9230` (slot 0x884).
- So slot 0x858 is where "player input vs AI brain" splits.
- Input reads are spread widely: camera ~44 sites at 0xfce…, UI 0xfcf…, items, etc. They must therefore be redirected
  per player, not patched site by site.

**Plan.** Wrap the player tick (slot **0x884** = `0xfdefad0`; also slot 0x858 for safety). When `this == hero B`:
1. Swap `[sysi+0x37b1]` for a **fake input manager**: a copy of the real object with a vtable copy whose 0x24 answers
   from pad 2's state, using the same action names as `[ControllerMap]`.
2. Swap the mouse accumulators for pad 2's right-stick deltas.
3. Call the original, then restore.

Hero A keeps the real keyboard and mouse.
- Input read inside B's tick follows B, including item use and fire if it runs there (RE item: check where `Fire` is
  read for the held weapon).
- The camera keeps reading the real input, which is right for camera A.

**Pads.**
- pad_game.rs today turns pad 0 into Hitman.cfg key presses for player 1.
- Co-op mode needs a setting, e.g. `[Coop] Pad=0/1`. That pad then drives hero B only, through the fake manager, and
  pad_game stops posting keys for it.
- Two pads (P1 pad 0, P2 pad 1) works the same way with two fake managers (stage 2+).

## 3. Camera, viewports, rendering

**Current state.**
- Gameplay camera: "MouseConCam", a ZCAMERA with update `0xfce6f20`. Its orbit comes from its target's matrix
  (vfunc 0x190 at `0xfce7253`).
- The engine renders the scene from the camera referenced by the scene global **`MainCamera`** (EngineData
  `0xff681b8` / `0xff683d6` register it), through CameraControlList (`Camera_Add` / `Camera_AddWithPrio` / priorities;
  cut-scene cameras win).
- RenderOpenGL (base 0x0fb70000): device vtable `0xfb9f340`, BeginView(camera, clear) slot 0x30 = `0xfb98a40`,
  EndView slot 0x38 = `0xfb98ff0`, glFrustum via slot 0x118, Present `0xfb748f0` (SwapBuffers).
- Per frame: one 3D view, a nested view, then the HUD view (camera `+0xbd != 0`).

**Split screen (stage 1).**
1. A **second ZCAMERA** follows hero B, added to the level as data next to hero B. Its target is set to B, or its
   matrix is fed from B by the plugin, as c47turn already rewrites MouseConCam's matrix copy at `0xfce7259`.
2. Render the world twice per frame:
   - Hook BeginView. For the main 3D view, set glViewport / glScissor to the top half (or left half) and halve the
     frustum's aspect, so `glFrustum` at slot 0x118 gets the half-height ratio.
   - After its EndView, call the engine's **render-world-for-camera** function again with camera B and the other half.
   - **RE item:** find that function. It is the caller of device vfunc 0x30 for the 3D view in EngineData / system.dll;
     one breakpoint on `0xfb98a40` gives the return address.
3. The HUD view and the plugin overlays draw once, full screen. The plugin draws per-player HUD items into each half.
4. **Cost:** the world draws twice, i.e. about 2x the draw calls of a 2000-era scene. GPU time is trivial on a modern
   card. CPU-side traversal doubles but is small; the logic tick does not double. Expect a modest frame-time rise;
   measure with the existing frame-time tests.

**Fallback if the second render call proves impossible:** alternate frames (A on even, B on odd, each half kept from
the previous frame). That halves each player's frame rate and is a last resort.

## 4. What hero B needs

- **Outfit / skin ("48"):** hero vfunc 0x508 is the disguise, 0x4c4 the suit object. C5_2's clones (Clone.sdl, NPCs)
  carry 48's model and textures. Stage 2 gives hero B a 48 suit built from those (a level-data copy of the clone
  suit), or simply a different stock suit for stage 0.
- **Inventory:** the mission's starting gear (`strHitmanInventory`) goes to hero A only. Hero B gets items through the
  item route: `Item.CreateItem` + `Item.SetOwner(B)` or MSG_ADDITEMTOINVENTORY via hero vfunc 0x268, like saves.rs. The
  quick-item / item-list UI (CUI, InventoryList) is A's. B needs plugin-side item cycling: a D-pad wheel, wheel.rs
  style, on B's held item via vfuncs 0x788 / 0x78c.
- **AI targeting:**
  - Guards see 47 through the track-link visibility update `0fdfcf00` and `ObjectVisible` (`0fdfd58d`, already hooked
    by suspicion.rs), and the scripts compare against `iRefHitman`.
  - With no changes, guards **ignore hero B** completely: no alarms, no shooting, he walks through. That is acceptable
    for stage 0 ("ghost partner") and even a fun mode.
  - Making them react to B (stage 3) needs:
    - (a) the visibility update to also test B, and
    - (b) the `ObjectVisible` / `NewTarget` events to carry B, and
    - (c) scripts written against `iRefHitman` to accept B.
  - (c) means patching every guard script, or swapping the scene's `HitmanGround` to B while B's watchers are
    evaluated. The swap is cheap but fragile.
  - **This is the high-risk part.**
- **Disguise / suspicion:** suspicion.rs works off one hero; it would need a per-hero copy.
- **Save state:** saves.rs (saves session's file) serialises hero A. B's position, health, items and suit need adding
  to the save format (version bump) at stage 2.
- **Level teleports and cut sequences:** `SetHitmanPos` and `HitmanDisabled` move or freeze A only.
  - The plugin mirrors them to B: teleport B next to A on `SetHitmanPos`, disable B's input while `HitmanDisabled`.
  - Otherwise B is left behind when a level moves 47, e.g. C1_4's elevator or the end-of-level exits.

## 5. Shared objectives, fail conditions, death

- **Objectives:** per-level C++ classes and scripts complete them on the target's death and the like. They don't
  care who killed, so kills by B count automatically. Exits: the level end usually checks A reaching the exit (through
  `HitmanGround`); co-op rules can stay "A's exit ends the mission".
- **Death of A:** fatal hit `0xfddf965` → hero vfunc 0x920 (`0xfddb7d0`). LevelControl's death handler `0xfd05860`
  (message "HitmanDied", `0xfd059a5`) starts the death sequence, then TerminateLevel `0x0fd07030` = failed. respawn.rs
  already hooks this path.
- **Death of B:** B's own vfunc 0x920 runs the same class code. If it sends "HitmanDied" the mission fails; RE item:
  check whether 0x920 broadcasts it or LevelControl checks `HitmanGround`'s health. Plan: wrap slot 0x920 for B (or
  catch the message) and make B **downed**: input off via vfuncs 0x6a8 / 0x6ac, a timer, then revive by A standing
  close (plugin) or respawn at A. The mission fails only when A dies, or both, by rule.
- **Rating:** rating.rs counts kills by the dying character's DNA, so B's kills count the same. Shots: shot.rs counts
  hero shots (SHOT_HERO), A only, until made per hero.

## 6. Staged plan and estimates (engineering days with game slots; RE items first)

| stage | what | key work | estimate | risk |
|---|---|---|---|---|
| 0 | second controllable 47, same screen, pad | build-time Hero B in one test level (C1_1); tick wrapper with fake input manager + mouse swap; pad routing switch; plugins' hero() pick A; B's death = downed, not mission fail; mirror SetHitmanPos / HitmanDisabled | 4-7 days | medium: data insertion side effects, unknown Fire read site |
| 1 | split-screen viewport | find render-world call (one breakpoint), second ZCAMERA on B, viewport / scissor / aspect per half, HUD once, per-half plugin HUD | 5-10 days | medium-high: the render call may hold per-frame state (one-time culling, shadows, particles) |
| 2 | 48 outfit + per-player UI | 48 suit from the C5_2 clone data, B's item wheel, B's health / held item in its half, both pads (P1 pad option), saves include B | 4-7 days (+ saves session) | medium |
| 3 | AI sees both, shared rules | visibility + events for B, script `iRefHitman` acceptance (HitmanGround swap or script patches), suspicion per hero, rating per hero, exits for both | 10-20 days | high: guard scripts across 13 levels |

All levels: the build tool inserts hero B (and camera B) into every mission level only when the `coop` feature is on;
a level whose insertion fails stays single-player.

## RE items, in order
1. Does the level set `HitmanGround` to the first or last Hero object? Does a second Hero object load without
   asserts? Test: build-time insertion in C1_1, headless boot.
2. Hero vfunc 0x920 for a non-`HitmanGround` hero: does it send "HitmanDied" / end the mission?
3. Where the held weapon reads `Fire` (inside the hero tick or in the item's own update).
4. The render-world call for the main 3D view (caller of RenderOpenGL `0xfb98a40`).
5. MouseConCam's target pointer (which field holds the followed object), so camera B can be pointed at hero B.

## Tests to write (with stage 0)
- **Headless C1_1 with an inserted hero B:** two player-vtable objects, `HitmanGround` = A.
- **Fake pad 2 "walk forward"** (a test export pressing actions in the fake manager): B's position changes, A's
  doesn't. Then the keyboard moves A, not B.
- **Kill B** via vfunc 0x920(1): the mission continues, B is downed, the revive works.
- **Level teleport:** call `SetHitmanPos` through a script hook; B follows.
