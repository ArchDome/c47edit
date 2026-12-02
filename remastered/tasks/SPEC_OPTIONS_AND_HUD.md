# Spec: In-Game Mod Options, Dynamic HUD, Live Key Hints & Controller Glyphs

Status: design spec 2026-12-01 (owner's Playtest 005 "Later (bigger)" asks; theme: **player customizability above all**).
Plugins touched when built: `c47menu` (`options.rs` new, `hud_hide.rs` new, `hints.rs` v2, `inv_squares.rs`, `overlay.rs`, `input.rs`, `pad_game.rs`), `c47gfx` (`lib.rs`, `sway.rs`, `post.rs`), `c47hud` (`lib.rs`), plus `tools/build_mod.py` ini defaults.

---

## 1. Design Goals & UI Architecture

Players should never have to alt-tab to edit four separate `.ini` files (`c47menu.ini`, `c47gfx.ini`, `c47turn.ini`, `c47hud.ini`) for everyday preferences. Every player-facing mod setting should live right where a player expects it inside the in-game **Options** menus (both from the Main Menu and mid-mission via `Esc → Options`):

1. **Options → Graphics** (`StateConfigDisplay`): adds **HUD Size**, **HUD Visibility (Auto-Hide)**, **Centre Dot**, **Camera Sway**, and a **`Post-Processing...`** sub-panel (`[Post]` & `[Window]` settings).
2. **Options → Sound** (`StateConfigSound`): adds **Subtitles** (`On / Off`) and **Suspicion Whistle** (`On / Off`).
3. **Options → Mouse & Keyboard** (`StateConfigInput`): adds a **`Mod Keys & Actions...`** page (tabbed or toggled with `Tab` / `PageNext` / button click) for rebinding inventory number keys (`1–6`, `0`), `Drag`, `Take Clothes`, `Crouch`, `Bullet Time`, `Fast Forward`, `Camera View / Mode / Distance`, and `Save / Load / Restart`, plus **Hold E Context Menu** and **Quick-Select Mode**.
4. **Options → Mod & Controller** (accessible via a `[ Mod & Gameplay... ]` button/strip on the Options hub `StateConfig`): houses **Gameplay & Camera** toggles (First-Shot Accuracy, Omnidirectional Sprint, Steady Turn, Disguise/Garrote locks, Suspicion Meter, Key Hints, Number Badges, Mod Messages) and **Controller** settings (Enable, Look Speed, Dead Zone, Rumble, Button Glyph Style, Controller Button Binds).

### How to Render Without Fighting C47's Hardcoded C++ Screen Layouts
Stock C47 option screens (`StateConfigDisplay` `0xfd2a060`, `StateConfigSound`, `StateConfigInput`) instantiate each native `ZBUTTON` / `ZSLIDER` one by one in compiled C++ with fixed coordinates and no spare checkboxes.
- **Proven pattern (`newgame.rs`, `saves.rs`):** Detect which Options screen is currently shown by scanning `ZSysMem` for a signature widget (`SliderResolution` on Graphics, `SliderNrBuffers` on Sound, the key-mapping list on Mouse & Keyboard, or the Options hub buttons), and draw crisp, theme-matched **OpenGL overlay panels / rows** in `ov_swap`, driven through `input.rs` (`Action::Up/Down/Left/Right/Accept/Back/PageNext/PagePrev`) plus mouse hit-rects (`NG_RECT` style).
- **Virtual `640×480` coordinate grid:** Express every panel and row in virtual `640×480` coordinates mapped to the real client rect (`x_px = x_640 * cw / 640`, `y_px = y_480 * ch / 480`, or 4:3 pillarboxed inner rect when `cw * 3 > ch * 4` so panels align with stock 4:3 menu art).
- **Live persistence & hot-reload:** Every change writes immediately via `WritePrivateProfileStringA` to its owning `.ini` file and updates the live atomic in the owning plugin (via exported setter functions `c47hud_set_scale`, `c47gfx_set_opt`, `c47turn_set_opt` resolved with `GetModuleHandleA` + `GetProcAddress`, so `c47menu` never duplicates another plugin's state).
- **Renderer fallback:** Under Direct3D / 3DFX (where `ov_swap` does not run), `.ini` files continue to work identically as today.

---

## 2. Complete Mapping: Menu Option → `.ini` Key → `features.ini` Switch

### 2.1 Graphics, HUD Layout & Post-Processing (`Options → Graphics`)

| Menu Label | Control Type & Values | Plugin `.ini` File & Section | `.ini` Key & Values | Default | Installer `features.ini` Switch | Live Apply? |
|---|---|---|---|---|---|---|
| **HUD Size** | `< Auto | 1.0x | 1.25x | 1.5x | 1.75x | 2.0x >` *(clamped `<= ch/480`)* | `c47hud.ini [HUD]` | `Scale` = `auto`, `1.00`..`3.00` | `auto` | `hud_scale` (`yes`) | Scale immediate; corner anchors settle next level load |
| **HUD Visibility** | `< Always On | Auto-Hide | Minimal >` | `c47menu.ini [HUD]` *(new section)* | `HUDMode` = `0` (Always), `1` (Auto-Hide), `2` (Minimal/Off) | `1` *(owner: auto-hide by default)* | — *(c47menu.ini only; built: hud_hide.rs)* | Immediate |
| **Centre Dot** | `[x]` (`On` / `Weapons Only` / `Off`) | `c47menu.ini [HUD]` *(new)* | `CenterDot` = `1` (Always), `2` (Weapons Only), `0` (Off) | `1` | — | Immediate |
| **Weapon Number Badges** | `[x]` (`On` / `Off`) | `c47menu.ini [Menu]` | `KeySquares` = `1` / `0` | `1` | `quick_items` (`yes`) | Immediate |
| **Status Messages** | `[x]` (`On` / `Off`) | `c47menu.ini [Menu]` | `Messages` = `1` / `0` | `1` | — | Immediate |
| **Camera Sway** | `< Off | 25% | 50% | 75% | 100% >` | `c47gfx.ini [Window]` | `ScreenSway` = `0/1`, `SwayStrength` = `0..100` | `1`, `50` | `camera_sway` (`yes`) | Immediate |
| **Run in Background** | `< Off | 30 FPS | 60 FPS | Uncapped >` | `c47gfx.ini [Window]` | `RunInBackground` = `0/1`, `BackgroundFps` = `30/60/0` | `1`, `30` | `graphics_menu` (`yes`) | Immediate |
| **Console Font Size** | `< Auto | 1x | 2x | 3x >` | `c47gfx.ini [Window]` | `ConsoleScale` = `0` (Auto), `1`, `2`, `3` | `0` | `graphics_menu` (`yes`) | Next device reset / start |
| **FXAA Antialiasing** | `[x]` (`On` / `Off`) | `c47gfx.ini [Post]` | `Antialias` = `0` / `1` | `0` | — | Immediate (`c47gfx_post_set`) |
| **Ambient Occlusion (SSAO)** | `< Off | Low (40) | Med (70) | High (100) >` | `c47gfx.ini [Post]` | `AmbientOcclusion` = `0/1`, `AOStrength` = `0..100` | `0`, `70` | — | Immediate |
| **AO Radius** | Slider `25 .. 200` | `c47gfx.ini [Post]` | `AORadius` = `10..400` | `100` | — | Immediate |
| **Bloom** | `< Off | Subtle (35) | Med (60) | Strong (90) >` | `c47gfx.ini [Post]` | `Bloom` = `0/1`, `BloomStrength` = `0..100` | `0`, `60` | — | Immediate |
| **Bloom Threshold** | Slider `25% .. 85%` | `c47gfx.ini [Post]` | `BloomThreshold` = `0..95` | `50` | — | Immediate |
| **Colour Grade** | `< Off | 50% | 100% >` *(shows `LutFile` name if set)* | `c47gfx.ini [Post]` | `ColorGrade` = `0/1`, `GradeStrength` = `0..100` | `0`, `100` | — | Immediate |
| **Film Grain** | `< Off | Subtle (15) | Med (30) | Heavy (60) >` | `c47gfx.ini [Post]` | `FilmGrain` = `0/1`, `GrainStrength` = `0..100` | `0`, `30` | — | Immediate |

*(Note: Stock Graphics controls already patched by `c47gfx` — Screen Resolution, Display Driver, Uncompressed Textures, Full-Colour Textures, Detailed Light Maps, Trilinear Filtering, and 16× Anisotropic Filtering via `c47menu.ini [Menu] MaxAnisotropy=16` — remain in their existing native positions.)*

### 2.2 Sound & Subtitles (`Options → Sound`)

| Menu Label | Control Type & Values | Plugin `.ini` File & Section | `.ini` Key & Values | Default | Installer `features.ini` Switch | Live Apply? |
|---|---|---|---|---|---|---|
| **Subtitles** | `[x]` (`On` / `Off`) | `c47menu.ini [Menu]` | `Subtitles` = `1` / `0` | `1` | — | Immediate (`SUBS_ON`) |
| **Suspicion Audio Cue** | `[x]` (`On` / `Off`) | `c47menu.ini [Menu]` | `SuspicionWhistle` = `1` / `0` *(new)* | `1` | `suspicion` (`no`) | Immediate |

*(Note: 16 Sound Channels corresponds to `Hitman.cfg <Sound NumBuffers="16"/>`, already exposed on stock `StateConfigSound` via `SliderNrBuffers` up to 16.)*

### 2.3 Key Rebinding & Input Behaviour (`Options → Mouse & Keyboard → Mod Keys`)

> **Important split for `T` (`TakeClothesKey` vs `FastForwardKey`):** Currently (`0e07f69` / `cb4ce71`), `ctx_hold.rs` and `hints.rs` read `FF_KEY` (`FastForwardKey=84`) for "Take clothes" at a context menu, and only register it when `FF_ON == 1`. Add a dedicated **`TakeClothesKey`** key in `c47menu.ini [Menu]` (default `84` = `T`) so players can rebind *Take clothes* and *Fast forward* independently (or disable Fast Forward without losing the `Take clothes` shortcut and `(T)` hint).
>
> **Important addition for `V` (`CameraViewKey`):** Currently `V` (`0x56`) is hardcoded in `window.rs`. Expose **`CameraViewKey=86`** in `c47menu.ini [Menu]` (`0` = off) alongside `CameraModeKey=85` (`U`) and `CameraDistanceKey=78` (`N`).

| Menu Row Label | Default Bind | Plugin `.ini` File & Section | `.ini` Key (Windows VK, `0` = unbound) | Installer `features.ini` Switch | Notes / Conflict Check |
|---|---|---|---|---|---|
| **Slot 1: Melee / Fibre Wire** | `1` (`49`) | `c47menu.ini [Menu]` | `Quick1Key` | `quick_items` | If bound to `1`/`2`, auto-offer clearing `TurnLeft`/`TurnRight` `SCode="2"/"3"` in `Hitman.cfg` |
| **Slot 2: Pistols** | `2` (`50`) | `c47menu.ini [Menu]` | `Quick2Key` | `quick_items` | Silenced pistols prioritized first (`Quick2` pattern kept) |
| **Slot 3: SMGs** | `3` (`51`) | `c47menu.ini [Menu]` | `Quick3Key` | `quick_items` | |
| **Slot 4: Shotguns** | `4` (`52`) | `c47menu.ini [Menu]` | `Quick4Key` | `quick_items` | |
| **Slot 5: Assault & Heavy** | `5` (`53`) | `c47menu.ini [Menu]` | `Quick5Key` | `quick_items` | Note if stock `SelectBinocular` is still on `5` in `Hitman.cfg` |
| **Slot 6: Sniper Rifles** | `6` (`54`) | `c47menu.ini [Menu]` | `Quick6Key` | `quick_items` | Includes Sniper Suitcase & Blowgun |
| **Slot 0: Misc Items** | `0` (`48`) | `c47menu.ini [Menu]` | `Quick7Key` | `quick_items` | Binoculars, compass, bombs, keys, flyers (`Quick7=?`) |
| **Extra Quick Slot** | *(Unbound)* (`0`) | `c47menu.ini [Menu]` | `Quick8Key` | `quick_items` | Optional user slot when `Quick8` pattern is non-empty |
| **Crouch (Hold)** | `Ctrl` (`17`) | `c47menu.ini [Menu]` | `CrouchKey` | `crouch_walk` | Greyed with `(needs Contracts anims)` if `RR_Crouch_*` absent |
| **Drag / Drop Body** | `B` (`66`) | `c47menu.ini [Menu]` | `DragKey` | `steady_turn` | Triggers `hints.rs` live refresh → `"Drag (<Key>)"` |
| **Take Disguise** | `T` (`84`) | `c47menu.ini [Menu]` | `TakeClothesKey` *(new)* | `steady_turn` | Triggers `hints.rs` live refresh → `"Take clothes (<Key>)"`; allowed to share VK with `FastForwardKey` |
| **Dual-Wield Modifier** | `Tab` (`9`) | `c47menu.ini [Menu]` | `DualKey` | `quick_items` | Held in item menu to pick two pistols |
| **Bullet Time** | `F` (`70`) | `c47menu.ini [Menu]` | `BulletTimeKey` | — | `Scroll Lock` also works via stock `SlowMotion` |
| **Fast Forward (Hold)** | `T` (`84`) | `c47menu.ini [Menu]` | `FastForwardKey` | `fast_forward` | Allowed to share VK with `TakeClothesKey` (context-sensitive) |
| **Cycle Camera View** | `V` (`86`) | `c47menu.ini [Menu]` | `CameraViewKey` *(new)* | `first_person` | Shoulder → First Person → Classic |
| **Toggle Camera Mode** | `U` (`85`) | `c47menu.ini [Menu]` | `CameraModeKey` | `first_person` | Classic ↔ Unlocked Orbit |
| **Cycle Camera Distance** | `N` (`78`) | `c47menu.ini [Menu]` | `CameraDistanceKey` | `first_person` | Near / Medium / Far |
| **Save / Load Menu** | `F6` (`117`) | `c47menu.ini [Saves]` | `SaveMenuKey` | `saves` | Opens discrete save/load overlay |
| **Quick Save Checkpoint** | `F5` (`116`) | `c47menu.ini [Menu]` | `CheckpointSaveKey` | — | |
| **Quick Load Checkpoint** | `F9` (`120`) | `c47menu.ini [Menu]` | `CheckpointLoadKey` | — | |
| **Quick Restart (2×)** | `F10` (`121`) | `c47menu.ini [Menu]` | `QuickRestartKey` | — | Double-tap to restart mission |
| **Number Key Behaviour** | `< Highlight | Instant Equip >` | `c47menu.ini [Menu]` | `QuickTake` = `0` / `1` | `quick_items` | `0` = HL2 style (click to equip), `1` = equip on key press |
| **Wheel Item Scroll** | `< Click Equip | Auto (0.7s) | Off >` | `c47menu.ini [Menu]` | `WheelItems` = `1/0`, `WheelTakeMs` = `0/700` | `quick_items` | |
| **Hold Action = Menu** | `< 200 ms | 300 ms | Off >` | `c47menu.ini [Menu]` | `HoldContext` = `1/0`, `HoldContextMs` | — | Tap `DoAction` = default action; hold = context menu |
| **Context Action Key Hints** | `[x]` (`On` / `Off`) | `c47menu.ini [Menu]` | `KeyHints` = `1` / `0` | — | Appends `(T)`, `(B)`, `(E)`, `(G)` or pad glyphs to action strings |
| **Side Mouse Buttons Turn** | `[x]` (`On` / `Off`) | `c47menu.ini [Menu]` | `MouseTurn` = `1` / `0` | — | `Mouse 4` / `Mouse 5` = Turn Left / Right |

### 2.4 Gameplay, Camera & Controller (`Options → Mod & Controller`)

| Menu Label | Control Type & Values | Plugin `.ini` File & Section | `.ini` Key & Values | Default | Installer `features.ini` Switch |
|---|---|---|---|---|---|
| **First-Person Look Speed** | Slider `2 .. 20` | `c47menu.ini [Menu]` | `FirstPersonTurnSpeed` & `PitchSpeed` (linked or split) | `8` | `first_person` |
| **Include Shoulder View (`V`)** | `[x]` (`On` / `Off`) | `c47menu.ini [Menu]` | `ShoulderView` = `1` / `0` | `1` | `first_person` |
| **Free Look During Actions** | `[x]` (`On` / `Off`) | `c47turn.ini [Camera]` | `FreeLook` = `1` / `0` | `1` | `steady_turn` |
| **Steady Turning on Spot** | `[x]` (`On` / `Off`) | `c47turn.ini [Turn]` | `SteadyHead` = `1` / `0` | `1` | `steady_turn` |
| **Omnidirectional Sprint** | `[x]` (`On` / `Off`) | `c47turn.ini [Move]` | `SprintModifier` = `1` / `0` | `1` | `steady_turn` |
| **Unskippable DisguiseAnim** | `< Full | Suit Only | Off >` | `c47turn.ini [Move]` | `DisguiseNoSkip` = `1/0`, `DisguiseFull` = `1/0` | `1, 1` | `steady_turn` |
| **First-Shot Accuracy** | `[x]` (`On` / `Off`) | `c47menu.ini [Menu]` | `FirstShotAccurate` = `1` / `0` | `1` | `first_shot_accuracy` |
| **Wait on Death Screen** | `[x]` (`On` / `Off`) | `c47menu.ini [Menu]` | `WaitAfterDeath` = `1` / `0` | `1` | — |
| **Suspicion System** | `[x]` (`On` / `Off`) | `c47menu.ini [Menu]` | `Suspicion` = `0` / `1` | `0` | `suspicion` |
| **Suspicion HUD Meter** | `[x]` (`On` / `Off`) *(locked Off on Pro)* | `c47menu.ini [Menu]` | `SuspicionMeter` = `1` / `0` | `1` | `suspicion` |
| **Bullet Decal Lifetime** | `< 5s (Stock) | 1m | 5m | 15m >` | `c47turn.ini [Physics]` | `DecalSeconds` = `0 / 60 / 300 / 900` | `300` | `steady_turn` |
| **Controller Support** | `< Menus + Game | Menus Only | Off >` | `c47menu.ini [Controller]` | `Enabled` = `1/0`, `Gameplay` = `1/0` | `1, 1` | `menu_keys` |
| **Controller Stick Look** | Slider `15 .. 100` | `c47menu.ini [Controller]` | `LookSpeed` = `15..100` | `50` | — |
| **Stick Dead Zone** | `< 10% | 25% | 35% >` | `c47menu.ini [Controller]` | `DeadZone` = `3300 / 8000 / 11500` | `8000` | — |
| **Shot Vibration (Rumble)** | `[x]` (`On` / `Off`) | `c47menu.ini [Controller]` | `Rumble` = `1` / `0` | `1` | — |
| **Button Prompts / Glyphs** | `< Auto | Xbox | PlayStation | Keys >` | `c47menu.ini [Controller]` | `PromptStyle` = `0` (Auto), `1` (Xbox), `2` (PS), `3` (KB) *(new)* | `0` | — |

---

## 3. `640×480` Screen Layouts & Copy

All layouts fit inside a `640×480` canvas (max ~56–62 characters across in `ch / 34` = 14 px bold/semibold Arial, ~16–18 visible rows) while leaving the top logo (`y = 0..76`) and bottom stock buttons (`Cancel / Load Default / Apply / OK` at `y = 424..472`) unobstructed. Navigation works identically with Mouse click/wheel, Keyboard (`Up/Down` row, `Left/Right` value, `Enter` toggle/rebind, `Tab` switch tab, `Esc`/`Backspace` close), and Controller (`D-pad/LS`, `A`, `B`, `LB/RB` switch tab).

### 3.1 `Options → Graphics`: Mod HUD & Post-FX Strip + Sub-Panel
On `StateConfigDisplay`, add a compact bottom-right / side trigger button **`[ HUD & Post FX... (Tab) ]`** at `(x: 410..616, y: 386..412)`. Pressing `Tab` (`LB/RB`) or clicking opens the **HUD & Post-Processing** page over the central card (`x: 48..592, y: 82..414`), leaving stock `Cancel / Apply / OK` visible below:

```text
+----------------------------------------------------------+
| GRAPHICS  |  [1: Display]   [2: HUD & Post FX]   (Tab)   |
+----------------------------------------------------------+
| HUD & CAMERA                                             |
|   HUD Size                   < Auto (2.25x) >            |
|   HUD Visibility             < Auto-Hide >               |
|   Centre Dot                 < On >                      |
|   Weapon Number Badges       [x] On                      |
|   Top Status Messages        [x] On                      |
|   Camera Sway                < 50% >                     |
|   Run in Background          < 30 FPS >                  |
|                                                          |
| POST-PROCESSING (OpenGL — all Off = original 2000 look)  |
|   FXAA Antialiasing          [ ] Off                     |
|   Ambient Occlusion (SSAO)   < Off >     Radius: < 100 > |
|   Bloom                      < Off >     Thresh: < 50% > |
|   Colour Grade               < Off >                     |
|   Film Grain                 < Off >                     |
|                                                          |
|   HUD auto-hides out of combat; health shows in combat.  |
+----------------------------------------------------------+
       [ Cancel ]      [ Reset Tab ]       [ OK ]
```
*(Character budget check: widest line is 56 chars — fits `544 px` inner width comfortably at `13–14 px` font size with zero horizontal clipping at `640×480`.)*

### 3.2 `Options → Sound`: Subtitles & Audio Cues Row
Stock `StateConfigSound` has generous vertical room below the Master / Music / Speech / Sound Buffers sliders (`y ~ 310..385`). Draw a clean two-row footer block at `(x: 120..520, y: 326..384)`:

```text
+-----------------------------------------------+
|   [x] Subtitles (in-world & cutscene speech)  |
|   [x] Suspicion audio cue (when enabled)      |
+-----------------------------------------------+
```

### 3.3 `Options → Mouse & Keyboard`: `Mod Keys` Tab (`640×480`)
On `StateConfigInput`, add a header tab bar **`[1: Game Controls]  [2: Mod Keys & Inventory]  (Tab / RB)`** at `(x: 64..576, y: 80..104)`. Tab 1 leaves the stock `Hitman.cfg` key list untouched; Tab 2 opens the scrollable Mod Keys list (`11` visible rows at a time, mouse wheel or `Up/Down` scrolls, `Enter`/`Click`/`A` enters `"Press a key... (Esc cancel, Backspace clear)"`):

```text
+----------------------------------------------------------+
| CONTROLS  |  [1: Game Keys]  [2: Mod Keys]       (Tab)   |
+----------------------------------------------------------+
| INVENTORY SLOTS                                      ▲   |
|   Slot 1: Melee & Fibre Wire              [ 1 ]          |
|   Slot 2: Pistols                         [ 2 ]          |
|   Slot 3: SMGs                            [ 3 ]          |
|   Slot 4: Shotguns                        [ 4 ]          |
|   Slot 5: Assault & Heavy                 [ 5 ]          |
|   Slot 6: Sniper Rifles                   [ 6 ]          |
|   Slot 0: Misc Items                      [ 0 ]          |
|   Number Key Mode            < Highlight + Click >       |
|                                                          |
| ACTIONS, CAMERA & SAVES                                  |
|   Crouch (Hold)                           [ Ctrl ]       |
|   Drag / Drop Body                        [ B ]          |
|   Take Disguise                           [ T ]      ▼   |
+----------------------------------------------------------+
| Enter: Rebind   Backspace: Clear   F8: Reset Mod Keys    |
+----------------------------------------------------------+
```
Scrolling down (`▼`) reveals the remaining rows:
```text
|   Dual-Wield Modifier (in item menu)      [ Tab ]    ▲   |
|   Bullet Time                             [ F ]          |
|   Fast Forward (Hold)                     [ T ]          |
|   Cycle Camera View                       [ V ]          |
|   Toggle Orbit Camera                     [ U ]          |
|   Cycle Camera Distance                   [ N ]          |
|   Save / Load Screen                      [ F6 ]         |
|   Quick Save / Quick Load         [ F5 ]  /  [ F9 ]      |
|   Quick Restart (press twice)             [ F10 ]        |
|   Hold Action = Context Menu              < 200 ms >     |
|   Action Menu Key Hints                   [x] On         |
|   Side Mouse Buttons Turn                 [x] On     ▼   |
```

**Rebind & Conflict Rules:**
1. While capturing a key (`REBIND_ROW != None`), swallow the next `WM_KEYDOWN` / `WM_SYSKEYDOWN` / `WM_XBUTTONDOWN` (`Mouse 4` = `0x05`, `Mouse 5` = `0x06`):
   - `Esc` cancels without changing; `Backspace` or `Delete` unbinds (`0`).
   - Print/reserved keys (`Win`, `PrintScreen`) are ignored.
2. **Smart conflict handling:**
   - `TakeClothesKey` and `FastForwardKey` **may** share the same key (like default `T`), because `TakeClothes` only fires when a context menu is available under the crosshair.
   - If two mutually-conflicting mod keys are assigned the same VK (e.g. `Quick1Key` and `Quick2Key`), swap them or unbind the previous owner and show a 2 s footer note: `"Moved Slot 2 from [1] to [2]"`.
   - If `Quick1Key..Quick7Key` uses `1` (`SCode="2"`) or `2` (`SCode="3"`) while `Hitman.cfg` still maps `TurnLeft`/`TurnRight` to `SCode="2"`/`"3"`, show a one-line notice or automatically strip the secondary `SCode="2"/"3"` mapping (keeping Numpad `Left`/`Right`), matching the note in `FIXES.md`.

### 3.4 `Options → Mod & Controller` Page (`640×480`)
Opened from a **`[ Mod & Controller... ]`** button on the Options hub (`StateConfig`), with two tabs (`[1: Gameplay & Camera]`, `[2: Controller]`):

```text
+----------------------------------------------------------+
| MOD OPTIONS  |  [1: Gameplay]   [2: Controller]  (Tab)   |
+----------------------------------------------------------+
| CONTROLLER                                               |
|   Controller Input           < Menus + Missions >        |
|   Button Prompts             < Auto (Keyboard / Xbox) >  |
|   Right-Stick Look Speed     < 50 >                      |
|   Stick Dead Zone            < 25% >                     |
|   Shot Vibration (Rumble)    [x] On                      |
|                                                          |
| MISSION BUTTONS (XInput)                                 |
|   Action / Context Menu      [ (A) ]  (Hold = Menu)      |
|   Drag / Drop Body           [ (B) ]                     |
|   Take Disguise (at body)    [ (Y) ]                     |
|   Reload / Holster           [ (X) ] / [ D-Down (Hold) ] |
|   Quick Melee / Pistol / AR  [ D-Left / D-Up / D-Right ] |
|   Cycle Camera View          [ (RS) ]                    |
+----------------------------------------------------------+
```

---

## 4. HUD Auto-Hide Specification (`hud_hide.rs`)

### 4.1 Exact Behaviour (Owner's Playtest 005 Rules)
When `HUDMode = 1` (**Auto-Hide**):
1. **Default calm state:** Nothing is on screen except the **Centre Dot** (crosshair). Health bar, armor bar, weapon/ammo monitor box, and compass/status widgets are hidden.
2. **Centre Dot is independently configurable (`CenterDot`):**
   - `CenterDot = 1` (**On**, default): the small centre crosshair stays visible at all times during gameplay (hidden in cutscenes/menus as stock does).
   - `CenterDot = 2` (**Weapons Only**): hidden while empty-handed; shown whenever 47 holds a firearm, melee weapon, throwable, or hovers an interactive target (`[CrossHairSelection +0x15] > 0`).
   - `CenterDot = 0` (**Off**): hidden at all times (even aiming — pure cinematic / immersion mode; sniper scope & binocular overlays still draw normally).
3. **Health bar stays up while in combat:**
   - Shown immediately and kept visible continuously whenever **any** combat condition holds:
     a. **47 took damage** (`hero_hp < prev_hp`) within the last `CombatHealthHoldSec` (`5.0 s`).
     b. **47 fired a loud shot or was aimed/shot at:** any living NPC within `35 m` is in an active combat/attacking state (or suspicion meter is solid-yellow alerted / shooting), or 47 fired a weapon within the last `4.0 s`.
     c. **Critical health (optional safety, default `< 25%`):** pulses or stays visible if `HealthLowShow=1` (default `0` so "nothing on screen out of combat" is strictly honoured unless in combat!).
   - Once combat ends and no damage occurs for `5.0 s`, the health/armor bar hides cleanly.
4. **Weapon / Ammo box contextual wakeups:**
   - Wakes up when:
     - The item menu (`InventoryList`) is open, OR
     - 47 draws/switches weapons (`1–6`/`0`, mouse wheel, holster, pickup), reloads, or fires — staying up for `WeaponHoldSec` (`3.0 s`) after the action finishes, then hiding again.
5. **Always-allowed contextual elements:**
   - **Context menu / Action panel** (`CrossHairSelection` when `[+0x15] > 0`): always shown when looking at a body, door, switch, or item so interaction never requires guessing.
   - **Subtitles**: governed solely by `Subtitles=1/0`.
   - **Suspicion meter**: governed solely by `Suspicion` + `SuspicionMeter` (already invisible when `s == 0`).

When `HUDMode = 2` (**Minimal / Photo Mode**):
- Hides Health/Armor, Weapon/Ammo, and Status widgets unconditionally (even in combat), plus `CenterDot = 0` unless overridden; only opened menus (`Esc`, laptop, `F6` saves) render.

### 4.2 Engine Mechanism
- `IngameDisplay` (`CUI` child windows in `ZSysMem`, same class hierarchy as `SubTitles` `0xfeba088` in `subtitles.rs`) owns named `ZWINDOWS` / `ZPICOBJ` sub-trees (`HealthBar` / `EnergyBar`, `WeaponDisplay` / `Ammo`, `CrossHair`, `ActionWindow`).
- Hide/show each group on the **game thread** via `ZWINDOWS` `vfunc 0x214(hide: u32)` (`1` = hide, `0` = show — verified `ret 4` at `0xfd62fb0` in `subtitles.rs`), gated so we only call `vfunc 0x214` on state transitions (`shown != want_shown`) and never fight the engine when `InventoryList` or `CrossHairSelection` opens.

---

## 5. Dynamic Key Hints That Follow Rebinds (`hints.rs` v2)

### 5.1 Current Limits in `hints.rs` v1 (`cb4ce71`)
1. Scans memory once per `CUI` for literal `"Take clothes\0"` and `"Drag\0"` inside 48-byte pooled blocks (`HDR = 0x40000021`, max string length **32 bytes + NUL**). Once `"Drag\0"` becomes `"Drag (B)\0"`, a second scan after a mid-mission rebind cannot find `"Drag\0"` again.
2. `key_char(vk)` only formats `A–Z` and `0–9` — keys like `Ctrl`, `Tab`, `Space`, `Mouse 4`, `F1`, or Numpad produce no hint.
3. Only covers `"Take clothes"` and `"Drag"`, not stock `Hitman.cfg` actions (`Pick up`, `Drop`, `Open door`).

### 5.2 `hints.rs` v2 Design
1. **Cache `{node_ptr, text_ptr, base_len, base_bytes[24]}` on first scan per `CUI`:**
   - When a new `CUI_PTR` appears, scan once for the target locale strings and record their `text_ptr` and `node_ptr` in a small static table (`KH_SLOTS`).
   - Whenever **any** relevant bind changes (`KH_GENERATION` counter incremented by the Options rebind screen, `Hitman.cfg` reload on closing `StateConfigInput`, or input-device switch between Keyboard and Controller), `kh_tick` rewrites `text_ptr` and `node_ptr + 4` directly from `base_bytes + suffix` in **O(1)** (`< 0.05 ms`), with **zero heap scan**!
   - *Note on already-dead bodies:* As noted in `hints.rs`, an action created on a dead body copies its text at the moment of death. Rewriting the locale node updates all future actions immediately; optionally also walk live `ZGEOM_Action` instances on `CrossHairSelection` open so even bodies killed *before* a mid-mission rebind show the new key!
2. **Full Compact Key-Name Formatter (fits `<= 32` bytes):**
   - Budget check: `"Take clothes"` is 12 bytes, leaving **20 bytes** for `" (<Key>)"` (`<= 17` chars for `<Key>`). Every compact key name fits easily:
     - `0x30..=0x39`, `0x41..=0x5A` → `"0".."9"`, `"A".."Z"`
     - `0x09` → `"Tab"`, `0x10`/`0xA0` → `"Shift"`, `0x11`/`0xA2` → `"Ctrl"`, `0x12`/`0xA4` → `"Alt"`, `0x20` → `"Space"`, `0x0D` → `"Enter"`, `0x08` → `"Bksp"`
     - `0x70..=0x7B` → `"F1".."F12"`
     - `0x60..=0x69` → `"KP0".."KP9"`
     - `0x04` → `"MMB"`, `0x05` → `"M4"`, `0x06` → `"M5"`
     - Arrow keys `0x25..=0x28` → `"Left"`, `"Up"`, `"Right"`, `"Down"`
     - Scan-code table (`SCAN` in `pad_game.rs` from `Hitman.cfg`) maps stock DirectInput / scan codes to the same compact strings (`18 -> "E"`, `34 -> "G"`, `57 -> "Space"`, etc.).
3. **Expanded Hint Targets (all `<= 32` bytes):**
   | Locale Node / Base String | Base Len | Bound Source | Example Output (`<= 32` B) |
   |---|---|---|---|
   | `"Take clothes"` | 12 | `TakeClothesKey` (`c47menu.ini`, default `T`) | `"Take clothes (T)"` (16 B) / `"Take clothes [Y]"` |
   | `"Drag"` | 4 | `DragKey` (`c47menu.ini`, default `B`) | `"Drag (B)"` (8 B) / `"Drag [B]"` |
   | `"Open door"` / `"Close door"` | 9 / 10 | `Hitman.cfg DoAction` (`SCAN[ACT]`, default `E`) | `"Open door (E)"` (13 B) / `"Open door [A]"` |
   | `"Pick up"` *(if fixed node)* | 7 | `Hitman.cfg DoAction` (`SCAN[ACT]`, default `E`) | `"Pick up (E)"` (11 B) *(skip dynamic `"Pick up <Item>"` if > 32 B)* |
   | `"Drop"` / `"Holster"` | 4 / 7 | `Hitman.cfg DropItemInHand` / `EmptyHands` | `"Drop (G)"` (8 B) / `"Holster (Q)"` (11 B) |

---

## 6. Controller Glyphs Specification

### 6.1 Active Input Device Detection (`LAST_DEVICE`)
Track `LAST_DEVICE: AtomicUsize` (`0` = Keyboard/Mouse, `1` = Controller):
- Set to `1` whenever `pad_read` sees any button press (`b != 0`), trigger (`PAD_LT > 80 || PAD_RT > 80`), or stick deflection past `PAD_DEAD + 2000`.
- Set to `0` whenever `window.rs` receives a physical keyboard keydown (`WM_KEYDOWN` not posted by `pad_tick`/`padg_tick` — tag synthetic pad posts or check `PADG_POSTING`) or mouse movement `> 12 px` / mouse button click.
- `PromptStyle` in `c47menu.ini [Controller]` overrides detection:
  - `0` (**Auto**, default): follows `LAST_DEVICE` (Xbox glyphs on pad, Keyboard labels on KB/M).
  - `1` (**Xbox**): always Xbox glyphs (`A`, `B`, `X`, `Y`, `LB`, `RB`, `LT`, `RT`, `LS`, `RS`, `View`, `Menu`, `D-Up/Down/Left/Right`).
  - `2` (**PlayStation**): DualShock / DualSense glyphs (`Cross`, `Circle`, `Square`, `Triangle`, `L1`, `R1`, `L2`, `R2`, `L3`, `R3`, `Share`, `Options`, `D-Up/Down/Left/Right`).
  - `3` (**Keyboard**): always Keyboard/Mouse key names.

### 6.2 Where Controller Glyphs Render
1. **OpenGL Overlays (`saves.rs`, `newgame.rs`, `options.rs`, `overlay.rs` toasts, death/respawn prompts):**
   - Draw crisp **procedural OpenGL button badges** via a shared helper `draw_glyph(g, x, y, size, pad_btn, style)`:
     - **Face buttons (`A/B/X/Y` or `Cross/Circle/Square/Triangle`):** filled 12-segment circle (`glBegin(GL_TRIANGLE_FAN)`) with dark rim + classic accent fill (Xbox: `A` `#28A745`, `B` `#DC3545`, `X` `#1E7EED`, `Y` `#E0A800`; PlayStation: dark slate circle with coloured inner vector symbol `×` blue, `○` red, `□` pink, `△` green). Zero external texture files required!
     - **Bumpers & Triggers (`LB/RB/LT/RT` / `L1/R1/L2/R2`):** rounded pill rect (`glRectf`) with bold label inside.
     - **D-Pad (`D-Up/Down/Left/Right`):** small cross icon with the active arm highlighted bright white/yellow.
   - Footer bars automatically swap copy:
     - `saves.rs` (`F6` screen): Keyboard `Enter: Load/Save   Del: Delete   Esc: Resume` ↔ Controller `(A) Load/Save   (X) Delete   (B) Resume`.
     - `newgame.rs` (Difficulty & Permadeath): Keyboard `[Tab] Toggle Permadeath` ↔ Controller `[LB/RB] Toggle Permadeath`.
     - `death.rs` (Mission Failed wait): Keyboard `Press Enter or Space to continue` ↔ Controller `Press (A) to continue`.
2. **Inventory Quick-Slot Badges (`inv_squares.rs`):**
   - When effective glyph mode is **Keyboard**: draw the rebound key name from `QI_KEY[slot]` (`1`..`6`, `0`, or e.g. `Z` if rebound — replacing the currently hardcoded digit!).
   - When effective glyph mode is **Controller**: rows matching `PG_Q3` (Melee, slot 1), `PG_Q4` (Pistols, slot 2), and `PG_Q6` (Rifles, slot 5) draw the **D-Pad Left / Up / Right** icon badge (`◄`, `▲`, `►`) inside the square; other rows show subtle `LB/RB` or stay clean so controller players see exact D-pad quick-binds!
3. **In-World Action Panel & Context Menu (`hints.rs`):**
   - Because C47's native `CUI` font is an 8-bit bitmap ASCII table without colour sprites, `hints.rs` formats controller prompts using clean bracketed tags that fit the 32-byte pool cap and swap live via `KH_GENERATION` when `LAST_DEVICE` changes:
     - **Xbox:** `"Open door [A]"`, `"Drag [B]"`, `"Take clothes [Y]"`, `"Reload [X]"`
     - **PlayStation:** `"Open door [X]"`, `"Drag [O]"`, `"Take clothes [Tri]"`, `"Reload [Sq]"`
   - *(Note on controller mission binds in `pad_game.rs`: currently `B` (`0x2000`) is `DropItemInHand`; when standing over a body or dragging a body, `B` on pad can trigger `Drag` if near a body and `Drop` otherwise, or `Hold B = Drag` / `Y at menu = Take clothes`, keeping `[Controller]` customizable in the Options page.)*

---

## 7. Implementation Phasing & Headless Tests

### Recommended Build Order (Claude `ui` / `graphics` sessions)
1. **Phase 1 — `hints.rs` v2 + `TakeClothesKey` / `CameraViewKey` + dynamic `inv_squares.rs` labels:**
   - Cache `{node_ptr, text_ptr, base_bytes}`, support all VKs + `Hitman.cfg` scan codes, and draw the actual `QI_KEY[i]` character in `inv_squares.rs`.
2. **Phase 2 — `hud_hide.rs` (HUD Auto-Hide + Centre Dot + Combat Health):**
   - Identify `IngameDisplay` child windows (`Health`, `Weapon`, `CrossHair`), wire `HUDMode=0/1/2` and `CenterDot=1/2/0`, test combat wakeup.
3. **Phase 3 — Controller Glyphs (`glyphs.rs`):**
   - `LAST_DEVICE` + `PromptStyle`, OpenGL vector button badges on `saves.rs` / `newgame.rs` / `death.rs` / `inv_squares.rs`, and `[A]`/`[B]`/`[Y]` live swap in `hints.rs`.
4. **Phase 4 — In-Game Options Tabs (`options.rs`):**
   - Graphics (`HUD & Post FX` tab), Sound (`Subtitles` checkbox), Mouse & Keyboard (`Mod Keys` rebind tab), and `Mod & Controller` page.

### Headless Verification Suite (`tools/tests/`)
- `test_rebind_hints.py`: start `C1_2`, verify `"Drag (B)"` and `"Take clothes (T)"`; call rebind export (`DragKey -> G`, `TakeClothesKey -> K`) mid-mission without reloading, verify locale nodes immediately read `"Drag (G)"` and `"Take clothes (K)"`, and verify `inv_squares` reflects rebound `Quick2Key`.
- `test_hud_autohide.py`: with `HUDMode=1, CenterDot=1`, verify Health and Weapon `ZWINDOWS` have `SHOWN` cleared while `CrossHair` stays shown; deal 5 damage to 47 or alert a guard into combat → verify Health `SHOWN` turns on within 1 frame and hides ~5 s after combat ends; set `CenterDot=0` → verify `CrossHair` hides too.
- `test_controller_glyphs.py`: send `c47menu_fake_pad` input → verify `LAST_DEVICE == 1`, `hints.rs` switches to `"[B]"` / `"[Y]"`, and `saves.rs` / `inv_squares.rs` render controller glyph frames; send a keyboard key → verify instant switch back to `"(B)"` / `"(T)"`.
- `test_options_menus.py`: open Options → Graphics / Sound / Mouse & Keyboard, toggle `Subtitles`, `HUD Size`, `Bloom`, and rebind `Quick1Key`, verify `.ini` files on disk update and `--stock` leaves all native screens untouched.
