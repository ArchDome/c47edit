# Spec: Camera Modes, Shoulder Swap, Cinematic Angles & Tank Controls

Status: design spec 2026-12-01 (from Playtest 006 feedback in `tasks/FIXES.md` and `comms/MAILBOX.md` 20:10).
Plugin & data targets: `plugins/c47menu/src/camera.rs`, `plugins/c47menu/src/first_person.rs`, `plugins/c47menu/src/window.rs`,
`plugins/c47menu/src/options.rs`, `plugins/c47turn/src/camera.rs`, `plugins/c47turn/src/lib.rs`, plus a new
`plugins/c47menu/src/cinematic.rs` module and progression tie-in (`tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md`).

---

## 1. Current State vs. Playtest 006 Camera Key Redesign

### 1.1 What Exists on `main` Today
- `V` cycles three views (`FP_ON`: `0` = Classic centred, `1` = Over-the-Shoulder right side `+35 cm` at `80 cm`,
  `2` = First Person).
- `U` (`CameraModeKey=85`) toggles `c47menu_cam[0]` between `0` (Classic locked behind 47, with `FreeLook=1`) and `1`
  (Unlocked Blood-Money orbit in `c47turn/src/camera.rs`).
- `N` (`CameraDistanceKey=78`) cycles `CameraDistances = 150,250,400` cm, but **only** applies to `VIEWS[0]` (Classic
  view), leaving Over-the-Shoulder (`VIEWS[1]`) fixed at `80 cm`.
- No shoulder-swap key exists (`VIEWS[1].2` is hard-coded to `+35.0` right shoulder).
- `F1` opens the laptop (with `I` unused by the mod), and `F2` is unbound in gameplay.
- Stock C47's `"ToggleCamera"` trigger-camera mode only functions inside the few rooms where IOI placed camera zones in
  2000 (Asylum `C0_1` training rooms and mission elevators).

### 1.2 New Unified Camera Key Layout (Playtest 006 Owner Design)

| Default Key | `.ini` Key (`c47menu.ini [Menu]`) | Action | Behaviour |
|---|---|---|---|
| **`H`** | `ShoulderSwapKey=72` | **Switch Shoulder** | Smoothly mirrors the Over-the-Shoulder lateral offset between **Right Shoulder (`+side`)** and **Left Shoulder (`-side`)** (`~110 ms` ease). |
| **`V`** | `CameraDistanceKey=86` | **Cycle 3 Camera Distances** | Cycles **Close → Medium → Far** in the active third-person mode (**Close** = current tight framing; **Medium** = tactical mid-shot; **Far** = full-body 47 head-to-toe with breathing room around feet and overhead). |
| **`F1`** | `FirstPersonKey=112` | **Toggle First Person** | Enters/exits First Person directly from *any* third-person mode and restores your exact previous third-person mode, distance, and shoulder on exit. *(Note: `I` moves to open the Laptop / Inventory inspect screen.)* |
| **`F2`** | `CameraModeKey=113` | **Cycle Alternate Camera Modes** | Cycles **1. Modern Over-the-Shoulder (Default)** → **2. Classic Centred** → **3. Cinematic Trigger Cameras (+ Tank Controls)**. *(Optional 4th stop or sub-option in `Options`: Unlocked Orbit vs Free-Look Follow.)* |

*(All four keys are rebindable in `Options > Mouse & Keyboard > Item keys` and `scripts\c47menu.ini`.)*

---

## 2. Detailed Behaviour of Each Control & Mode

### 2.1 `H` — Smooth Shoulder Swap (`ShoulderSwapKey=72`)
- **Offset & Scaling by Distance:**
  - In **Modern Over-the-Shoulder** mode, lateral offset `side` scales gently with distance so the crosshair stays clear
    of 47's head up close without pushing 47 off-screen at far distance:
    - **Close (`Dist 0`):** `±35 cm` lateral, `95 cm` follow distance (`0 cm` drop) — current OTS feel.
    - **Medium (`Dist 1`):** `±42 cm` lateral, `200 cm` follow distance (`-8 cm` slight lift).
    - **Far (`Dist 2`):** `±48 cm` lateral, `360 cm` follow distance (`-18 cm` lift so all of 47 + floor around his shoes
      and space above his head stay framed).
- **Smooth Lateral Interpolation (`~110 ms`):**
  - Instead of snapping `*FP_DATA.add(3)` from `+35.0` to `-35.0` in 1 frame, step `cur_side` exponentially toward
    `target_side` (`cur_side += (target_side - cur_side) * (1.0 - exp(-dt / 0.045))`) on each camera frame in `fp_clamp`
    (or `pitch_tick`).
  - Existing wall raycast `fp_clamp_ray` (`first_person.rs:137`) already casts from `FP_P0` (centre behind 47) to the
    offset camera position with `FP_MARGIN = 15 cm`, so swapping to the left shoulder next to a left wall automatically
    slides the camera safely clear of the wall!
- **Behaviour in other modes:**
  - In **Classic Centred** (`side = 0`), pressing `H` remembers the chosen shoulder (or optionally switches straight into
    OTS on that shoulder if `ShoulderEntersOTS=1`; default: switches into OTS on the opposite shoulder so `H` always
    visibly responds!).
  - In **First Person** or **Cinematic Mode**, `H` is a no-op.

### 2.2 `V` — Three Camera Distances (`CameraDistanceKey=86`)
- Works identically across **Modern Over-the-Shoulder** and **Classic Centred** (and **Unlocked Orbit**):

| Level | Name | OTS `(dist, |side|, lift)` | Classic Centred `(dist, side, lift)` | Visual Framing |
|---:|---|---|---|---|
| `0` | **Close** *(default)* | `(95 cm, 35 cm, 0 cm)` | `(150 cm, 0 cm, 0 cm)` | Current tight framing (upper torso / waist up in OTS; stock C47 close follow in Classic). |
| `1` | **Medium** | `(200 cm, 42 cm, 8 cm)` | `(260 cm, 0 cm, 8 cm)` | Knees-up tactical framing; wider doorway & corner peripheral vision. |
| `2` | **Far** | `(380 cm, 48 cm, 18 cm)` | `(420 cm, 0 cm, 18 cm)` | **Full-body framing:** shows all of 47 from shoes to head with generous floor & room margin around him. |

- Both `MouseConCam` distance immediates (`FP_SITES` `0x0fce7152` = `dist`, `0x0fce715b` = `dist * 100 / 150`) are
  updated immediately, so the engine's built-in camera spring (`×0.909` easing + native wall collision ray) glides
  smoothly between the 3 distances and pulls forward cleanly in tight hallways.
- Subtle optional toast (`Camera: Close` / `Camera: Medium` / `Camera: Far`, only when `Messages=1`, suppressed if HUD
  toasts are off).

### 2.3 `F1` — Dedicated First-Person Toggle (`FirstPersonKey=112`)
- Pressing **`F1`** from *any* third-person mode saves `prev_tp_mode` (`OTS` / `Classic` / `Cinematic`) and enters
  First Person (`FP_ON = 2`, no mode toast per Playtest 005).
- Pressing **`F1`** again restores `prev_tp_mode`, `CAM_DIST_I`, and `SHOULDER_SIGN`.
- While in First Person, pressing **`F2`** or **`V`** exits First Person directly into the requested third-person mode /
  distance.
- *(Note on Playtest 006 `I` key: `LaptopInventoryKey=73` (`I`) opens the laptop directly to the Inventory/Gear page in
  missions so moving First Person to `F1` and Camera Mode to `F2` loses zero laptop functionality.)*

### 2.4 `F2` — Alternate Camera Modes (`CameraModeKey=113`)
Cycles `ThirdPersonMode` (`0 → 1 → 2 → 0`):
1. **Mode `0` — Modern Over-the-Shoulder (Default):**
   - Offset over right/left shoulder (`H`), 3 distances (`V`), responsive mouse look (`FreeLook=1`; optional `Unlocked=1`
     free orbit toggle in `Options > Post FX & camera`).
2. **Mode `1` — Classic Centred:**
   - Original 2000 Hitman centred framing directly behind 47 (`side = 0`), 3 distances (`V`), with `FreeLook=1` (or
     pure stock body-coupled turn if `FreeLook=0` in Options).
3. **Mode `2` — Cinematic Camera Mode ("Director's Cut" + Tank Controls):**
   - Engages C47's native trigger cameras where present **plus** our full-campaign Cinematic Camera Director everywhere
     else, paired automatically with **Tank Controls (`A`/`D` turn)**.

---

## 3. Cinematic Camera Mode & Tank Controls Architecture

### 3.1 How Stock C47 Trigger Cameras Work + Engine Hook Plan
- **Stock C47 ("Toggle Camera Mode"):**
  - Stock `Hitman.cfg` has a `"ToggleCamera"` / `"ToggleCameraMode"` action. In `C0_1` (Asylum Training) and inside
    elevators across the campaign, trigger volumes activate placed scene cameras (fixed ceiling corners, tracking pan
    cameras, elevator interior cams). Outside those few volumes, stock C47 falls back to the normal follow camera.
- **Claude RE Checklist (Small Probe):**
  1. Locate the `"ToggleCamera"` action handler and active trigger-camera pointer/flag in `HitmanDlc.dlc` (Ghidra grep
     for `"ToggleCamera"` near `0xfee2800..0xfee5100` and `MouseConCam` `0xfce7140`).
  2. Check whether `FP_HOOK` (`0x0fce7ea1`, where `ebp - 0x104` is the 3×3 camera rotation matrix and `ebp - 0x68` is the
     world camera position `[x, y, z]`) runs for *all* gameplay cameras or only `MouseConCam` — if only `MouseConCam`,
     we get **automatic handoff for free**: whenever a native C47 trigger camera (training room or elevator) takes over,
     it renders untouched, and whenever `MouseConCam` would run, `cinematic.rs` overrides `[ebp - 0x104]` and
     `[ebp - 0x68]` with our Cinematic Director shot!

### 3.2 Three-Layer Cinematic Shot System (100% Playable Across Every Mission)
Because we never ship modified proprietary `.SPK` level geometry for camera zones, **all new cinematic cameras live in a
clean plugin shot table (`plugins/c47menu/src/cinematic_shots.rs` / optional `.ini` override)** storing pure numbers per
level (`level_id`, `aabb_min`, `aabb_max`, `cam_pos`, `shot_kind`, `priority`), backed by an automatic raycast fallback:

1. **Layer 1 — Native Engine Trigger Cameras (Highest Priority):**
   - Existing `C0_1` training cameras and all mission elevator cameras run natively when `ToggleCamera` is forced ON by
     entering Mode `2`.
2. **Layer 2 — Curated Per-Mission Shot Volumes (`Fixed`, `PanTrack`, `RailDolly`):**
   - **`Fixed`:** Locked position & orientation framing a room, doorway, staircase, or choke point (*Resident Evil* /
     security-monitor aesthetic).
   - **`PanTrack`:** Fixed high corner / lamppost / balcony position `cam_pos` whose 3×3 view matrix smoothly rotates
     (`τ = 90 ms`, deadzone `±4°`) to keep `hero_pos + (0, 115 cm, 0)` framed inside the central third — matching the
     exact feel of `C0_1`'s overhead tracking cameras and *Metal Gear Solid 1/2*!
   - **`RailDolly`:** Camera slides smoothly along a 3D line segment `A → B` projected from 47's position along long
     streets, bridges, sewers, docks, and jungle trails while looking at 47.
3. **Layer 3 — Smart Auto-CCTV Occlusion Fallback (Zero Blind Spots Guarantee):**
   - Whenever 47 enters an unauthored nook, closet, or alley corner—or if a pillar/wall blocks line-of-sight between the
     active shot's `cam_pos` and 47 (`scene vfunc 0x3c0` raycast blocked for `> 300 ms`)—`cinematic.rs` automatically
     evaluates 8 upper-corner vantage rays from `hero_pos + (0, 140 cm, 0)` (`±320 cm` X/Z, `+240 cm` Y, clamped `25 cm`
     inside ceiling/wall hits) and latches onto the longest unobstructed corner view looking down at 47 until he steps
     back into an authored zone!
   - **Anti-Flicker Cut Hysteresis:**
     - Leaving a zone requires crossing `100 cm` past its AABB boundary (or entering a higher-priority zone by `40 cm`),
       plus a **`550 ms` minimum hold timer** after each camera cut (unless LOS is completely lost), preventing rapid
       back-and-forth cuts when turning in doorways.

### 3.3 Tank Controls (`A` / `D` Turn) in Cinematic Mode
Camera-relative WASD breaks across fixed camera cuts because a 120° cut across a doorway reverses "forward" mid-stride.
In **Mode `2` (Cinematic Camera Mode)**, movement automatically switches to **Tank Controls** (`CinematicTank=1`,
hooked in `c47turn` `sprint_fix` at `0xfdf118b`):

| Input | Tank Control Action in Cinematic Mode | Engine Mapping (`hero + 0x3034` / `hero + 0x2e59`) |
|---|---|---|
| **`W`** | Walk **forward** along 47's body heading | `WalkForward` (`0x01`) |
| **`Shift + W`** | **Sprint forward** along 47's body heading | `Run` (`0x02`) |
| **`S`** | Walk **backward** (back-pedal) along 47's body heading | `WalkBackward` (`0x05`) |
| **`Shift + S`** | Sprint backward (or **180° Quick-Turn** on `S + Space` / double-tap `S` if `QuickTurn180=1`) | `RunBackward` (`0x06`) / smooth `180°` yaw turn |
| **`A` / `D`** | **Turn 47 Left / Right** on the spot (or curve smoothly while holding `W` / `S`) | Clears `WalkLeft`/`WalkRight` (`0x08`/`0x10`), sets `TurnLeft`/`TurnRight` (`0x20`/`0x40`) with `dt`-scaled `hero + 0x2e59` (`~150°/s`) |
| **`Mouse 4 / 5`** *(or `Alt + A/D`)* | **Sidestep / Strafe Left / Right** along 47's shoulders | Preserves tactical wall-peek strafing when needed |
| **Controller Left Stick** | **Up/Down** = Forward/Back; **Left/Right** = Turn 47 Left/Right | Full classic *Resident Evil* pad feel |
| **Mouse X / Right Stick** | Subtle `±10°` camera look-ahead pan (does **not** spin 47 on cuts unless `CinematicMouseTurn=1`) | Keeps 47 walking straight across cuts without mouse jitter |

### 3.4 Aiming & Combat Readability from Cinematic Angles
- **Subtle Aim Sightline (Drawn Weapons Only):** When 47 has a firearm or throwable/blowgun drawn in Cinematic Mode, draw
  a faint, thin OpenGL sightline (`25%` alpha red/white laser thread from muzzle/chest along 47's aim ray to the first
  wall/actor hit, toggleable via `CinematicLaser=1`) + soft vertical auto-pitch toward hostile/target torsos within a
  `±10°` horizontal cone so gunfights feel crisp and fair from high corner angles.
- **Scopes & Binoculars:** Raising a **Sniper Scope** or **Binoculars** works normally (first-person optical zoom) and
  returns cleanly to the active Cinematic camera when lowered.

---

## 4. Per-Mission Cinematic Spot Plan (By Place Name Only)

Every mission mixes **wide establishing tracking shots** for streets/courtyards, **tight corner CCTV angles** for
interiors/corridors, and **dramatic low/high framing** for target rooms and choke points:

| Mission | Key Spot Types & Locations Needing Curated Cinematic Angles *(Place Names Only)* |
|---|---|
| **`C0_1` Training** | Keep all **stock Asylum cell, hallway, obstacle-course, shooting-range, and elevator trigger cameras**; add seamless bridge angles only in the **final exit lobby / security checkpoint** where stock coverage ends. |
| **`C1_1` Kowloon Triads in Gang War** | **Starting alley**, **street crosswalks** (high lamppost tracking angles), **pagoda courtyard & gazebo** (elevated overlook framing both entrances), **exterior fire-escape ladders & stairwells**, **sniper rooftop perches** (over-the-parapet framing toward the courtyard), and **extraction car alley**. |
| **`C1_2` Ambush at the Wang Fou Restaurant** | **Starting side street**, **limousine curb & restaurant front steps** (wide street-corner angle), **sewer manholes & underground sewer tunnels** (rail-dolly tracking shots), **back kitchen & bathroom alley**, **upstairs restaurant dining room / bar**, and **exit street corners**. |
| **`C1_3` Cheung Chau Fish Restaurant** | **Starting street & market corners**, **fish restaurant exterior & front door**, **dining room & bar counter** (corner ceiling angle framing table + kitchen door + stairs), **kitchen**, **men's restroom & exterior window alley** (framing the window climb and sewer grate), **brothel/club street & front-door patdown porch**, and **escape alleys**. |
| **`C1_4` The Lee Hong Assassination** | **Starting street & restaurant neon facade**, **main dining hall & bar**, **VIP dinner table & wooden-pillar alcove**, **kitchen & poison prep counter**, **restroom foyer**, **basement dungeon stairs & Agent Smith torture cell corridor**, **courtyard bridge & brothel entrance**, **brothel lobby & Lei Ling upstairs bedroom / back balcony ladder**, **underground tunnel to mansion**, **Lee Hong's waterfront garden & stream**, **mansion 1F guard hall & elevator**, **2F headquarters office / safe room & balcony**, and **speedboat dock / front street exits**. |
| **`C4_1` Find the U'wa Tribe** | **Jungle insertion clearing**, **winding riverbanks & fallen-log crossings** (rail-dolly shots through canopy), **crashed cargo plane clearing & fuselage**, **golden idol area & guard patrols**, **cliffside bridge / gorge**, **watchtowers**, and **U'wa village entrance & chief's hut**. |
| **`C4_2` The Jungle God** | **Village / jungle trail start**, **campfires & soldier patrol clearings**, **stone temple / ruin archway**, **jaguar pit & sacrificial clearing** (high temple-ledge pan angle keeping both 47, soldiers, and the jaguar readable), and **underground tunnel entrance**. |
| **`C4_3` Say Hello to My Little Friend** | **Jungle approach & river dock**, **broken-fence perimeter shortcut**, **watchtowers & compound gates**, **airstrip & hangar**, **coca / drug lab interior & bomb placement room**, **mansion courtyard & front steps**, **ground-floor foyer & side stairwells**, **Pablo Ochoa's upstairs office & balcony** (*Scarface* long-table framing!), and **escape plane hangar**. |
| **`C3_1` Traditions of the Trade** | **Hotel front steps & revolving/main entrance**, **grand lobby & reception desk** (high chandelier/balcony CCTV angle), **security / metal-detector checkpoints**, **stairwells & native elevators**, **1F–3F guest corridors**, **Frantz Fuchs's suite, bodyguard room & bath**, **dentist / X-ray wing**, **swimming pool & changing rooms**, **thermal bath & sauna boiler room**, **florist / kitchen service halls**, and **rooftop / window-ledge crossing**. |
| **`C2_1` Gunrunner's Paradise** | **Harbor gate & railway tracks** (rail-dolly tracking along train cars), **strip-club neon street & front door**, **strip-club bar, stage & dressing room**, **warehouse exteriors & fenced dog yards**, **Ivan's car-park / exchange warehouse interior** (high rafter tracking angles), and **harbor exit**. |
| **`C2_2` Plutonium Runs Loose** | **Docks start & gated checkpoints** (guardhouse rooftop pan shots), **harbor quays, cranes & container alleys** (long rail-dolly shots), **gangway & freighter deck**, **ship bridge & upper cabins**, **engine room & lower cargo hold / nuclear bomb bay**, and **speedboat / ship escape**. |
| **`C5_1` The Setup** | **Asylum front courtyard & entrance**, **reception lobby & central atrium staircase**, **padded-cell & patient ward corridors** (classic *C0_1*-echoing asylum CCTV angles!), **doctor's offices & library/study**, **elevator shafts**, **SWAT breach halls**, and **basement lab entrance**. |
| **`C5_2` Meet Your Brother** | **Underground cloning lab starting morgue/locker corridor**, **armory & security rooms**, **curved glass-tube clone halls**, **central cloning chamber / turret catwalks** (dramatic high-angle framing of approaching Agent 48 clones), and **Ort-Meyer's inner sanctum**. |

---

## 5. Progression & Trophy: *"Director's Cut"*

Add to `tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md` under **Campaign & Difficulty Trophies**:

| Trophy | Tier | Requirement | Permanent Mercers |
|---|---|---|---:|
| **Director's Cut** | Gold | Complete a full campaign (`C1_1`–`C5_2`) from start to finish exclusively in **Cinematic Camera Mode** with Tank Controls | **5,000** |

### Eligibility & Anti-Accidental-Break Rules
1. **How a run qualifies:**
   - Either toggle **`Cinematic Campaign`** on the **New Game** screen (next to `Permadeath`), **or** start `C1_1` while
     already in **Mode `2` (Cinematic Camera Mode)** — the campaign save marks `cinematic_pure = 1`.
2. **Protection against accidental `F1` / `F2` presses:**
   - While `cinematic_pure == 1` in a campaign mission, pressing `F1` (First Person) or `F2` (Switch Camera Mode) does
     **not** silently void the trophy on a stray tap! Instead, show a 2-press confirmation toast (like `F11` Quick
     Restart): `"Director's Cut run active — press F2 again within 2.5 s to leave Cinematic Mode (voids trophy)"`.
3. **Permitted views that do NOT void `cinematic_pure`:**
   - Sniper rifle scopes, Binoculars, Laptop / Briefing / Live Tactical Map (`M`), Pause/Save screens, and in-game
     cutscenes.
4. **Cheats:** As with all trophies (`SPEC_DIFFICULTY_AND_PROGRESSION.md`), activating any cheat voids trophy eligibility
   for that run.

---

## 6. `.ini`, `features.ini`, and Options Menu Mapping

### 6.1 `scripts\c47menu.ini` & `scripts\c47turn.ini` Keys (One Key Per Line)
In `scripts\c47menu.ini` (`[Menu]`):
```ini
FirstPersonKey=112
CameraModeKey=113
CameraDistanceKey=86
ShoulderSwapKey=72
LaptopInventoryKey=73
ThirdPersonMode=0
ShoulderRight=1
CameraDistance=0
CameraDistances=150,260,420
ShoulderDistances=95,200,380
ShoulderOffsets=35,42,48
CinematicTank=1
CinematicLaser=1
CinematicMouseTurn=0
```
- `ThirdPersonMode`: `0` = Over-the-Shoulder (default), `1` = Classic Centred, `2` = Cinematic Trigger Cameras.
- `ShoulderRight`: `1` = Right shoulder (`+offset`), `0` = Left shoulder (`-offset`).

### 6.2 In-Game Options Integration (`options.rs`)
- **`Options > Graphics > Post FX & camera`:**
  - `Camera mode` : `< Over-shoulder | Classic centred | Cinematic >`
  - `Camera distance` : `< Close | Medium | Far >`
  - `Shoulder side` : `< Right | Left >`
  - `Cinematic aim laser` : `< On | Off >`
- **`Options > Mouse & Keyboard > Item keys`:**
  - `First person` : `[ F1 ]`
  - `Camera mode` : `[ F2 ]`
  - `Camera distance` : `[ V ]`
  - `Switch shoulder` : `[ H ]`
  - `Inventory (laptop)` : `[ I ]`

---

## 7. Phased Implementation Order (For Claude Sessions)

1. **Step 1 — Key Remap, `H` Smooth Shoulder Swap & `V` 3-Distance Table (`camera.rs`, `first_person.rs`, `window.rs`, Size S):**
   - Wire `F1` = First Person, `H` = smooth shoulder swap, `V` = 3 distances across both OTS (`ShoulderDistances` +
     `ShoulderOffsets` + vertical lift) and Classic Centred (`CameraDistances`), `F2` = mode cycle (`OTS` ↔ `Classic`
     first, then `Cinematic` in Step 2), and `I` = Laptop Inventory. Add `test_shoulder_swap.py` & update
     `test_camera_modes.py`.
2. **Step 2 — Cinematic Mode Core + Tank Controls + Auto-CCTV Fallback (`cinematic.rs` + `c47turn`, Size M):**
   - Force stock `ToggleCamera` active in Mode `2`, add `cinematic.rs` shot evaluator + hysteresis + 8-ray Auto-CCTV
     corner fallback + optional `CinematicLaser`, and wire `A`/`D` Tank Controls in `c47turn` `sprint_fix` when
     `c47menu_cam` reports Cinematic Mode. Test in `C0_1` (native cams + tank controls) and `C1_1` (`test_cinematic_cam.py`).
3. **Step 3 — Per-Mission Curated Shot Tables (`C1_1`–`C5_2`) + *"Director's Cut"* Trophy (Size M–L):**
   - Populate curated shot volumes across all 12 missions using the `playtest.rs` `F12` JSON coordinate dumper +
     headless camera walk sweeps, and wire `cinematic_pure` + double-tap `F1`/`F2` guard into campaign progression.
