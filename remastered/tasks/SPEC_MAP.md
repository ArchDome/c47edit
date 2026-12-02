# Spec: Modernized Map System (Live Tactical Map & Briefing Map Overhaul)

Status: design spec 2026-12-01 (from Playtest 006 feedback: *"Map: still feels off. Learn from later Hitman maps:
doesn't pause the game, live target tracking, etc."*; `comms/MAILBOX.md` 20:10).
Plugin & data targets: `plugins/c47menu/src/laptop.rs` + new `plugins/c47menu/src/tactical_map.rs` (OpenGL overlay +
input), `tools/build_mod.py` (`c47menu.ini` + `features.ini`), and per-level elevation/bounds table.

---

## 1. What *Codename 47* Has Today vs. What Changes

### 1.1 Stock *Codename 47* (2000)
- **Full-screen pausing Laptop page (`StateLocation`, vtable `0x0feb7798`):**
  - Reached through the pre-mission briefing laptop or mid-mission laptop (`F2` in stock, `F1` in R&R) → **Location /
    Map** (`458×277` viewport at `(140, 135)` inside the centred `640×480` laptop frame).
  - **Freezes the mission:** Pushes the laptop scene over the mission (`scene count > 1`), cutting off world simulation,
    ambient awareness, and patrol movement.
  - **Static snapshot only:** Displays a static top-down architectural/satellite rendering with pre-authored point-of-
    interest pins. Once targets, VIPs, or patrols move from their starting rooms, the map does not track them.
  - **Clunky two-mode toolbar:** Opens in tool mode `0` (`[this+0x46] == 0`) where left-dragging does *nothing* until
    the player manually clicks either the **Hand** button (id `0x65`, mode `1` = drag-pan) or the **Magnifier** button
    (id `0x66`, mode `2` = drag-zoom). Keyboard zoom/pan is limited to `PageUp`/`PageDown` (`±2000/s` via `0x0fd37d40`)
    and arrow keys (`[this+0x9e]`).
  - **Opens fully zoomed out:** Starts at `MaxZoomOut` (`[this+0xab]`, e.g. `10000` on `C1_2`, min `1200`), often framing
    wide dead borders with no legend or floor separation.

### 1.2 Current R&R Mod Additions (`plugins/c47menu/src/laptop.rs`)
- **Mouse-wheel zoom (`build_map_zoom`):** Hooks `StateLocation::Update` (`vtable + 0x8c`, `0x0fd37320`) and steps
  `LOC_ZOOM` (`0x0fd37d40`) one notch per call (`×0.85` in via `MAP_STEP = 600.0`, `×1/0.85` out via `MAP_STEP_OUT`,
  fixed to loop per notch in `0b89ff9`).
- **Widescreen-safe cursor anchor (`map_anchor`):** Writes the cursor's layout coordinates into `[this+0xaf]` and
  `[this+0xb7]` before zooming so `h1w` widescreen resolutions no longer push zoom into a corner.
- **Default Pan Hand (`map_hand_tick` / `map_hand_click`):** Auto-clicks button `0x65` via `WM_CK` when mode byte
  `[this+0x46] == 0`.
- **Audible Back/Power & XInput:** `Backspace` / `Esc` click `ButtonBack` / `ButtonPower` with sound; controller stick +
  `LB`/`RB` drive pan and `PageUp`/`PageDown` zoom.

### 1.3 Why It Still "Feels Off" (Playtest 006 Diagnosis)
1. **Pauses gameplay & hides behind the laptop:** You cannot hold a map up while watching a guard's route or timing
   Lee Hong's walk between the restaurant, brothel, and mansion.
2. **No live tracking:** Targets, guards, VIPs, dead bodies, and enforcers are invisible on the map.
3. **Hard-stepped zoom & edge-clamp drift:**
   - Each wheel notch jumps `15%` in a single frame with no easing (`0 ms` transition), which feels stiff compared to
     modern interpolated maps.
   - Near map edges or near `MaxZoomOut`, `LOC_ZOOM` clamps the camera centre against the map boundary during zoom-out;
     zooming back in at the same cursor spot then lands off-target because the boundary clamp discarded part of the pan
     offset. (Also note `laptop.rs:235` `map_anchor(_out: bool)` currently ignores `_out` despite the comment above it.)
4. **No multi-floor clarity or legend:** Multi-storey missions (`C1_4` dungeon / ground / 2F HQ, `C3_1` Budapest baths /
   floors 1–3 / roof, `C2_2` harbor / ship decks, `C5_1`–`C5_2` wards / underground cloning lab) give no indication
   whether an objective or target is above or below 47, and have no icon legend.

---

## 2. Lessons from Later *Hitman* Games

| Feature | *H2SA* / *Contracts* / *Blood Money* (2002–2006) | *World of Assassination* (2016–2021) | What R&R Takes |
|---|---|---|---|
| **World time** | Mission **keeps running in real time** while looking at the map — patrols walk, targets eat/move, bodies can be found. | Pauses in solo offline, live in ghost/online; translucent framing keeps spatial context. | **Live non-pausing Tactical Map (`M`)** by default (`LiveMapPause=0`), with an option (`LiveMapPause=1`) for players who prefer pause. |
| **Live blips & cones** | Colour-coded live dots with short facing ticks: **Red** = Target, **Orange** = Guard/Police, **White/Grey** = Civilian, **Yellow** = VIP, **Flashing** = Alert/Dead. | Crisp directional chevrons, **white enforcer dot** above NPCs who see through your disguise, `▲`/`▼` elevation arrows. | Full colour-coded live blips + facing ticks + **enforcer dot** + **`▲`/`▼` floor arrows**, scaled cleanly by `Difficulty` / `MapIntel`. |
| **Multi-floor reading** | Per-floor map pages (`1st Floor`, `Basement`, `Roof`) selectable from a floor list; NPCs filtered per floor. | Instant `Q`/`E` or `PageUp`/`PageDown` floor stepping with verticality arrows on off-floor targets. | **Elevation floor bands (`B1`, `1F`, `2F`, `3F/Roof`)** stepped with `Q`/`E` (or `LB`/`RB`), dimming off-floor blips to `25%` alpha while keeping Targets visible with `▲`/`▼`. |
| **Legend & PoIs** | Dedicated toggleable Legend listing every icon colour + PoI markers (`!` point of interest, stairs, exits, power boxes). | Toggleable Legend + filterable icons (Exits, Stairwells, Mission Stories / PoIs). | **Compact `640×480`-safe Legend panel (`Tab` / `L`)** with live target/alert counters and category filter toggles. |
| **Zoom, pan & pins** | Direct pan/zoom per floor. | Smooth ~70 ms eased cursor-centred zoom, LMB drag pan, `Space` re-centre on 47, custom player waypoint pin. | **Smooth eased geometric zoom** (zero round-trip drift even at map borders), instant LMB drag, **`C`/`Space` centre on 47**, and **RMB custom marker**. |

---

## 3. Proposed Two-Part Architecture

Keep the pre-mission **Briefing Laptop Map** (`StateLocation`, upgraded with smooth zoom/pan and legend) for mission
planning before launch, and make **`M` (and Controller `D-pad Down`)** in a mission open the **Live Tactical Map
Overlay** (`plugins/c47menu/src/tactical_map.rs`) without opening the laptop or pausing the world.

*(Note: aligned with Playtest 006's key layout where `I` opens the laptop's inventory/briefing inspect screen, `F1` is
First Person, `F2` is Alternate Camera Mode, and `M` is the dedicated Tactical Map.)*

### 3.1 Why an OpenGL Tactical Overlay (`tactical_map.rs`) Beats Forcing `StateLocation` In-Mission
- **Zero pause, full situational awareness:** The mission scene stays active at `1.0×` game speed (`sysi + 0x398d`
  untouched unless `LiveMapPause=1`). A `12%` translucent margin around the tactical map card lets the player see
  peripheral flashes (combat, footsteps, guard subtitles at the bottom, suspicion whistle/meter at the top) and close
  the map in `1 frame` (`M`, `Esc`, or `B`) if someone approaches.
- **Already-proven live world data in `c47menu`:** `playtest.rs`, `suspicion.rs`, and `c47turn` already iterate
  `ZSysMem`'s object table on the game thread (`SwapBuffers` hook, like `hud_hide.rs` in `aead4b1`):
  - **47:** `hero + 0x8e8` (`x, y, z` in cm), `hero + 0x8c4` (3×3 orientation matrix), camera yaw `c47menu_fpview`.
  - **Every NPC (`TLO_VTABLE = 0x0feca998`):** world position `[[tlo + 0x44] + 8]`, forward vector `[[tlo + 0x44] + ...]`,
    dead flag `[tlo + 0x76e] == 1`, alert/combat state (`saves.rs` / `suspicion.rs` watcher table).
  - **World items & doors:** `saves.rs` already enumerates dropped/world items (`test_saves_items.py`) and door states
    (`test_saves_doors.py`).
- **Widescreen-native & `c47hud`-scaled:** Renders sharply at the player's real resolution (1080p / 1440p / 4K) instead
  of stretching a `458×277` 2000 bitmap viewport, while keeping its layout inside a clean `640×480`-compatible grid.
- **Map background art (100% local / player's own install):**
  - **Tier 1 (Immediate, zero extra art needed):** Auto-generated crisp architectural radar blueprint directly from the
    loaded mission's static collision/room geometry (`ZGEOM` / room bounding polygons sliced by floor elevation `y`, or
    projected wall edges cached once at level load into a single GL texture per floor) + the mission's existing
    `StateLocation` map texture loaded from the player's own `*_Laptop.zip` as an optional satellite/architectural
    underlay (`MapStyle = Architectural / Satellite / Hybrid`).
  - **Needs Claude RE:** Confirm `StateLocation`'s world-to-map affine constants per mission (or extract the texture +
    ortho bounds from `*_Laptop.zip` at level start so world `(x, z)` maps 1:1 onto the stock map image too).

### 3.2 Upgrading `StateLocation` (Pre-Mission Briefing Laptop Map)
Even in the pre-mission laptop (`StateLocation`), apply the same feel improvements in `laptop.rs`:
1. **Smooth zoom easing (`τ = 65 ms`):** Keep `target_dist` exact (`target_dist *= 0.85` / `target_dist /= 0.85`), and
   each frame step `[this+0xa3]` smoothly toward `target_dist` through `LOC_ZOOM` using `dt` (`GetTickCount`), snapping
   at `< 0.2%`.
2. **Clamp-drift memory:** Record `(start_dist, start_pan_x, start_pan_y, cursor_px, cursor_py)` when a wheel zoom
   sequence starts; compute pan relative to the unclamped anchor curve and only reset the reference when the cursor
   moves `> 4 px` or the user drags. Scrolling out past `MaxZoomOut` or a border and scrolling back in returns to the
   exact starting centre (`< 0.5` world units).
3. **Sensible initial framing:** Open at `0.75 × MaxZoomOut` centred on the mission area rather than `1.0 × MaxZoomOut`
   dead-space borders (switchable).

---

## 4. Live Blips, Icons, Elevation & Difficulty Rules

### 4.1 Blip & Marker Visual Language
All vector icons are drawn procedurally in OpenGL (`GL_TRIANGLES` / `GL_LINES` with 1 px dark outline for contrast on
both light blueprints and dark satellite maps), scaled by `c47hud`'s scale factor:

| Entity | Shape & Direction | Colour (RGB) | Special States |
|---|---|---|---|
| **Agent 47 (You)** | Filled chevron + `60°` translucent view cone | Cyan-White `(235, 250, 255)` | Cone follows live camera yaw; chevron points 47's body heading |
| **Mission Target** | Larger circle (`6 px` at 1×) + facing tick + outer ring | **Crimson Red** `(230, 45, 45)` | Slow pulse (`1.2 Hz`); becomes dark grey **`✕`** when dead |
| **VIP / Rescue (Smith, Lei Ling, U'wa)** | Diamond (`◆`) + facing tick | **Gold** `(245, 200, 60)` | Pulses white briefly when moving/escaping |
| **Guard / Police / SWAT / Clone** | Circle (`4.5 px`) + short facing tick | **Amber-Orange** `(235, 135, 35)` | **Enforcer** of 47's current outfit: small white dot above blip. **Suspicious / Alerted:** bright yellow `(255, 230, 50)` / flashing red-orange. **Dead:** dim grey `×` |
| **Civilian / Staff** | Smaller circle (`3.5 px`) + tiny tick | **Light Grey** `(205, 210, 215)` | **Alerted / fleeing:** pale yellow; **Dead:** dim grey `×` |
| **Point of Interest (`!`)** | Framed `[!]` badge | **Sky Blue** `(95, 185, 255)` | Hovering cursor shows short caption (e.g. `Fusebox`, `Kitchen Window`, `Safe`) |
| **Stairs / Elevator / Ladder** | Framed `[≡]` / `[⇅]` icon | **Muted Teal** `(110, 195, 180)` | Marks vertical connectors between floors |
| **Extraction / Exit** | Framed `[EXIT]` / arrow door badge | **Muted Green** `(80, 150, 95)` → **Bright Green** `(75, 235, 110)` | Lights up bright green once mandatory objectives are met |
| **Player Custom Pin** | Diamond pin (`♦`) with crosshair | **Magenta / Violet** `(215, 105, 255)` | Placed/cleared with `Right-Click` on the map (1 active pin) |

### 4.2 Verticality (`▲` / `▼`) and Multi-Floor Slicing
- **Height threshold:** Any tracked entity with `entity.y - view_floor_y > +220 cm` draws a crisp **`▲`** badge beside
  its blip; `< -220 cm` draws **`▼`**.
- **Floor bands:**
  - By default (`Auto` floor mode, toggled with `F` or clicking `[AUTO]` on the map), the active floor band follows 47's
    current `y` elevation automatically!
  - Pressing **`Q` / `E`** (or `PageDown` / `PageUp`, or controller `LB` / `RB`) steps manually through the mission's
    defined floors (` Basement `, ` 1F Ground `, ` 2F Upper `, ` 3F / Roof `).
  - **Same-floor NPCs & walls:** `100%` opacity.
  - **Other-floor NPCs:** Guards/Civilians dim to `22%` opacity so overlapping floors (like `C3_1` Budapest hotel wings
    or `C1_4` restaurant + basement) never turn into unreadable soup; **Targets, VIPs, Exits, and Player Pins** stay at
    `75%` opacity with bold `▲`/`▼` indicators so you never lose track of a target on another floor.
- **Per-mission floor presets (authored in a small Rust/ini table, no game data shipped):**
  - Single-storey outdoor missions (`C1_1`, `C1_2`, `C4_1`, `C4_2`) default to `1F` (+ `Roof` / `Underground` where
    applicable, e.g. `C1_1` sniper rooftops, `C1_2` sewers).
  - Multi-storey missions (`C1_3`, `C1_4`, `C2_1`, `C2_2`, `C3_1`, `C4_3`, `C5_1`, `C5_2`) define 2–5 `y`-split planes
    in centimetres (calibrated via `playtest.rs` / headless probe).

### 4.3 Difficulty Integration & Customizability (`MapIntel`)
Following *Blood Money* and `tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md`:
- **`MapIntel = 0` (`Auto — Follow Difficulty`, default):**
  - **Easy (`Difficulty=0`) & Normal (`Difficulty=1`):** Full live satellite intel — 47, Targets, VIPs, Guards (with
    enforcer dots + alert states), Civilians, Dead Bodies, PoIs, and Exits all update live.
  - **Professional (`Difficulty=2`):** Classic *Blood Money* Professional rules — shows **47, Static PoIs, Stairs/
    Elevators, Exits, and Player Pin**, while hiding live moving NPC/Guard/Target blips (forcing reliance on sight,
    sound, and patrol knowledge).
- **Player overrides (in `Options > Mouse & Keyboard > More settings` and `c47menu.ini`):**
  - `MapIntel = 1` (`Full Live Intel` — always show all blips regardless of difficulty; note: if Professional trophies
    require strict Pro rules, flag in `SPEC_DIFFICULTY_AND_PROGRESSION.md` or lock to `0` during Trophy/Permadeath Pro
    runs, or treat `MapIntel=1` on Pro like lowering difficulty).
  - `MapIntel = 2` (`Targets & PoIs Only` — *WoA* Master-hybrid: live Targets + 47 + PoIs, no regular guard radar).
  - `MapIntel = 3` (`Paper Map Only` — static architecture + PoIs + Exits, not even 47's GPS dot, for hardcore purists).

---

## 5. Controls, Feel & `640×480` Layout

### 5.1 Map Controls (Keyboard, Mouse & XInput Controller)
While the Tactical Map (`M`) is open, **47 can either stand still** (if `MapLockMovement=1`, default when mouse-panning)
**or keep walking** (`MapAllowWalk=0/1` — optional hold-`M` peek mode; default `M` toggles the map and intercepts mouse
+ `WASD` for smooth map navigation so you don't walk into a guard while panning!):

| Action | Mouse / Keyboard | Controller (XInput) | Behaviour |
|---|---|---|---|
| **Open / Close Tactical Map** | `M` (or `Esc` to close) | `D-pad Down` (or `B` / `Start` to close) | Instant (`< 50 ms` fade-in); world keeps running (`LiveMapPause=0`) |
| **Pan Map** | **LMB Drag** (or RMB/MMB drag) or `W`/`A`/`S`/`D` / `Arrows` | **Left Stick** | 1:1 cursor grab on drag + subtle `60 ms` release glide; `WASD`/Stick pans smoothly at zoom-scaled speed |
| **Zoom In / Out** | **Mouse Wheel** (toward cursor) or `+` / `-` | **`RT` / `LT`** (toward crosshair) | Geometric `0.85×` / `1.176×` per notch, exponentially eased (`τ = 65 ms`), zero round-trip drift |
| **Switch Floor** | **`Q` / `E`** (or `PageDown` / `PageUp`) | **`LB` / `RB`** | Steps down/up floors; **`F`** (or **`Y`**) re-locks `AUTO` (follow 47's floor) |
| **Re-centre on 47** | **`Space`** or **`C`** | **`RS Click` (`R3`)** | Smoothly pans back to 47 and re-enables `AUTO` floor |
| **Place / Clear Waypoint** | **Right-Click** (click, not drag) | **`A`** (at centre crosshair) | Drops/removes purple `♦` pin (hovering an existing pin clears it) |
| **Toggle Legend / Filters** | **`Tab`** or **`L`** | **`X`** | Collapses/expands right-side Legend & cycles filter (`All` → `Targets & Guards` → `Minimal`) |

### 5.2 `640×480` Reference Layout (Scales Cleanly to 16:9 / 16:10)
Designed to fit comfortably inside `640×480` with `36 px` live-world peek margins on all sides (and wider side peek
margins on 16:9 widescreen so you can see guards approaching in peripheral vision):

```text
+----------------------------------------------------------------------+
|                         [LIVE MISSION VIEW]                          |
|  +----------------------------------------------------------------+  |
|  | C1_4: LEE HONG ASSASSINATION    [B1] [1F*] [2F] [AUTO]   LIVE  |  |
|  +-----------------------------------------------+----------------+  |
|  |                                               | LEGEND   [Tab] |  |
|  |         +-----------------------+             | -------------- |  |
|  |         |    RESTAURANT HALL    |             |  ^  Agent 47   |  |
|  |         |                       |             | (o) Target (1) |  |
|  |         |     o (Staff)   [!]   |   +------+  |  ◆  VIP / Ally |  |
|  |         |          \            |   |BROTH.|  |  o  Guard      |  |
|  |         |           ^ 47        |   |  o*  |  |  o* Enforcer   |  |
|  |         |                       |   +--+---+  |  .  Civilian   |  |
|  |         +----------+ +----------+      |      | [!] Interest   |  |
|  |                    | |                 |      | [⇅] Stairs/Elv |  |
|  |       [EXIT]  <----+ +-----------------+      | [>] Exit       |  |
|  |                                               |  ♦  Your Pin   |  |
|  |                    (o)▲ LEE HONG (2F HQ)      | -------------- |  |
|  |                                               | ▲/▼ Above/Blw  |  |
|  |  [Hover: Kitchen Poison Point]       [Scale]  | Alerts: CALM   |  |
|  +-----------------------------------------------+----------------+  |
|  | [Wheel] Zoom  [Drag/WASD] Pan  [Q/E] Floor  [Space] 47  [RMB]♦ |  |
|  +----------------------------------------------------------------+  |
+----------------------------------------------------------------------+
```

---

## 6. `.ini`, `features.ini`, and Options Menu Mapping

### 6.1 `mod/features.ini` & Installer Switch
- `tactical_map = yes` *(new switch under Gameplay / UI; default `yes`; unticking keeps stock `M` / laptop map with the
  fixed wheel zoom & pan-hand defaults).*

### 6.2 `scripts\c47menu.ini` Keys (One Key Per Line per `AGENTS.md`)
Under `[Map]` (or `[Menu]` if keeping flat section reading):
```ini
[Map]
TacticalMap=1
TacticalMapKey=77
LiveMapPause=0
MapIntel=0
MapStyle=0
MapLegend=1
MapSmoothZoom=1
MapWaypointCompass=0
```
- `TacticalMap` (`0`/`1`, default `1`): `1` = `M` (`TacticalMapKey`, default `77` = `VK_M`) opens the live non-pausing
  tactical map; `0` = stock map behaviour.
- `TacticalMapKey` (`VK`, default `77` = `M`): exposed in **`Options > Mouse & Keyboard > Item keys`** alongside `F1`
  First Person / `F2` Camera Mode / `I` Inventory.
- `LiveMapPause` (`0`/`1`, default `0`): `0` = world continues running in real time; `1` = freezes mission time scale
  (same safe `freeze()` helper used by `saves.rs`, preserving bullet time scale on close).
- `MapIntel` (`0`..`3`, default `0`): `0` = Follow Difficulty (`Easy`/`Normal` = Full, `Professional` = Classic Minimal),
  `1` = Full Live Intel, `2` = Targets & PoIs Only, `3` = Static Map Only.
- `MapStyle` (`0`..`2`, default `0`): `0` = Hybrid (architectural floor lines + satellite underlay where available),
  `1` = Clean Blueprint, `2` = Classic Satellite.
- `MapLegend` (`0`/`1`, default `1`): remembers whether the player left the Legend panel expanded or collapsed (`Tab`).
- `MapSmoothZoom` (`0`/`1`, default `1`): `65 ms` exponential zoom/pan smoothing on both Tactical Map and Briefing
  `StateLocation`.
- `MapWaypointCompass` (`0`/`1`, default `0`): optionally projects the player's `♦` pin bearing onto the HUD compass.

### 6.3 In-Game Options Rows (`options.rs`)
Add to **`Options > Mouse & Keyboard > More settings`** (`Mod & Controller` page):
- `Tactical map` : `< Live (no pause) | Paused | Classic laptop >`
- `Map intel` : `< By difficulty | Full live | Targets only | Static >`
Add to **`Options > Mouse & Keyboard > Item keys`**:
- `Tactical map` : `[ M ]`

---

## 7. Engine Research Needed (Claude RE) & Phased Build Order

### 7.1 Claude RE Questions (Small Probe Scripts)
1. **Target & VIP identification per mission:** Check the cleanest runtime rule to distinguish **Mandatory Targets** and
   **VIPs** from ordinary guards/civilians in `ZSysMem` (e.g. matching actor/class names or script refs per mission code
   `C1_1`–`C5_2` — a tiny 12-mission static name-prefix table in Rust is ~40 lines and 100% deterministic!).
2. **`StateLocation` world-to-image transform (`*_Laptop.zip`):** Read `StateLocation` (`0x0feb7798`) fields around
   `+0x90..+0xd0` in Ghidra / `probe_map_screen.py` to see how stock C47 maps world `(x, z)` onto the `458×277` map
   quad, and whether `StateLocation` holds pre-placed PoI marker coordinates we can surface automatically.
3. **Wall silhouette extraction:** Check whether iterating static room/collision boxes once on level load gives clean
   per-floor 2D wall outlines in `< 5 ms` (similar to how `playtest.rs` inspects scene objects).

### 7.2 Incremental Build Steps (One Testable Commit Each)
1. **Step 1 — Briefing & Zoom Feel Polish (`laptop.rs`, Size S):** Smooth `65 ms` eased geometric zoom + unclamped
   anchor memory so border clamps never cause round-trip drift; extend `test_map_zoom.py` & `test_map_zoom_anchor.py`.
2. **Step 2 — Live Non-Pausing Tactical Map Core (`tactical_map.rs`, Size M):** `M` opens OpenGL tactical overlay on the
   game thread (`SwapBuffers`), mission keeps ticking (`LiveMapPause=0`), draws floor-sliced architecture/bounds + live
   47 chevron/cone + Targets/VIPs/Guards/Civilians/Bodies + `▲`/`▼` elevation + `Difficulty`/`MapIntel` filtering.
   Headless test `test_tactical_map.py`: open `M` in `C1_2`/`C1_4`, verify game time advances while map is up, verify
   walking guard blip coordinates change over 2 s, verify zoom/pan round-trip and `Space` re-centre.
3. **Step 3 — Legend, Floor Stepping (`Q`/`E`), Enforcer Dots & Custom Waypoint (`♦`) (Size S–M):** Interactive Legend
   panel (`Tab`), per-mission floor bands (`B1`/`1F`/`2F`/`Roof`), RMB custom pin, and `options.rs` rows.
