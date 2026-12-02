# Spec: "Best of IOI" Glacier 1 Roadmap & Repeating-Texture Variety Plan

Status: design roadmap 2026-12-01 (owner's Playtest 005 "Later (bigger)" asks).
Sources: general design knowledge of IO Interactive's Glacier 1 titles (*Hitman 2: Silent Assassin* 2002, *Freedom Fighters* 2003, *Hitman: Contracts* 2004, *Hitman: Blood Money* 2006, *Kane & Lynch: Dead Men* 2007, *Kane & Lynch 2: Dog Days* 2010), plus our clean-room project notes in `tasks/OTHER_TITLES.md` and `tasks/FIXES.md`. *(No game code or proprietary data read by Antigravity; engine RE items are explicitly flagged for Claude.)*

---

## 1. Why the Glacier 1 Lineage Fits *Codename 47* So Well

Every IOI release from *Codename 47* (2000) through *Kane & Lynch 2* (2010) evolved on the **same Glacier 1 architecture** before *Absolution* moved to Glacier 2:
- As documented in `tasks/OTHER_TITLES.md`, *Contracts* shares **1,047 strings**, **68 `MSG_*` message IDs** (`MSG_ADDITEMTOINVENTORY`, `MSG_CHANGECLOTHES`, `MSG_CANPICKUPITEM`, ...), **21 core `Z*` classes** (`ZCHAROBJ`, `ZExtCharObj`, `ZActionArbiter`, `ZOMNILIGHT`, `ZWINDOWS`), and the same chunked **`ANM` animation container** as C47.
- *Hitman 2: Silent Assassin* (C47's immediate 2002 successor) exports **103 `ZSaveGame` / `ZLoadGame` symbols** (`operator<< / >>` on `ZGEOM`, `ZGROUP`, `ZSTDOBJ`, `REFTAB`, `LINKREFTAB`, `TIMETYPE`), providing a direct architectural blueprint for full mid-mission saves.
- *Blood Money* preserves **1,344 RTTI class names** plus lockpick, keycard, human-shield, accident, notoriety, and text control-map (`HMControl`) concepts.
- *Freedom Fighters* and *Kane & Lynch 1 & 2* pushed the exact same scene-tree, decal-manager, ragdoll, and rigid-body-debris foundation into heavy squad cover combat and best-in-class **bullet-chipped environmental destruction**.

### Core Modding Rules
1. **Everything is opt-in / customizable:** Every feature maps to an installer checkbox (`features.ini`) and/or an in-game Options toggle (`SPEC_OPTIONS_AND_HUD.md`). Purists can play 100% stock 2000 rules; remaster players can turn on the full IOI suite.
2. **Clean-room & shippable:** Never ship assets from other IOI games. Implement features via ASI engine hooks, `.sdl` scripts, procedural generation, our own original art, or optional install-time conversion from the player's own legally owned local copies (proven with `tools/anm_crouch_port.py` in `tasks/OTHER_TITLES.md`).

---

## 2. What to Borrow From Each IOI Game

| Game | Signature Strengths Worth Bringing Into C47 | Already Started in R&R |
|---|---|---|
| **Hitman 2: Silent Assassin (2002)** | True anytime `ZSaveGame` save/load; Post-mission **Stealth Rating** (*Silent Assassin* .. *Mass Murderer*) & detailed stat screen; Armory weapon collection; **Keyhole peeking**; Non-lethal **anaesthetic / knockout** with wake-up timer; Guards inspecting dropped guns. | Discrete saves v1 (`saves.rs`), suspicion meter (`suspicion.rs`), difficulty rules (`newgame.rs`). |
| **Freedom Fighters (2003)** | **Tactical NPC cover & suppression** (guards duck behind pillars/crates/doorframes, lean out to fire bursts, flank instead of walking single-file into gunfire); punchy shotgun/explosion ragdoll knockback; crisp muzzle-flash omni-lighting. | Time-stepped Verlet ragdolls (`RagdollTime=1`), 16 sound channels. |
| **Hitman: Contracts (2004)** | Brooding **post-processing, rain/fog mood & lighting**; **Crouch-walk & omnidirectional sprinting**; **Silent rear blade/melee stealth kills** (instead of C47's awkward front-stab trading); **Guards bagging & carrying off dead bodies** after alerts cool down; **Weapon frisking** (`Frisk_Search_Gun` alarm reaction). | Crouch & omni-sprint anim port (`anm_crouch_port.py`), `[Post]` shaders (`post.rs`), brothel patdown (`rr_patdown.py`), body-blame cooldown (`rr_body_blame.py`). |
| **Hitman: Blood Money (2006)** | **End-of-mission Newspaper** (headline, sketch, weapon, witness count, Mercer breakdown); **Accident kills** (ledge/railing pushes into water/drops, rigged chandeliers); **Body-hiding containers** (crates, dumpsters, manholes); **Thrown distractions** (coins / empty mags); **Door lockpicking**; **Blood trails** alerting guards; **Weapon upgrades** bought with Mercers; Free-orbit camera. | Unlocked orbit camera (`U`), noise lures via silenced impacts (`rr_lure.py`), water walls removed + drowning (`rr_water_walls.py`, `drown.rs`), `MERCERS` shop label. |
| **Kane & Lynch 1 & 2 (2007 / 2010)** | **Visceral environmental destruction**: concrete pillars & plaster corners **chipping chunk by chunk** under gunfire, persistent bullet holes & spall dust on every surface, shattering glass/tiles/monitors/bottles, splintering wooden doors & cover, shootable fire extinguishers / gas tanks / vehicles, **wounded NPC stumbles & crawls**, optional heavy firefight camera impulse. | Frame-rate-independent glass/debris (`DebrisGravity=1`), 300 s decal timer (`DecalSeconds=300` — needs wall receiver fix, see §4.2). |

---

## 3. Master Roadmap — Ranked by Payoff for Size

Sizes: **`S`** = hours / 1 sitting, **`M`** = 1–2 days, **`L`** = 3–5 days, **`XL`** = multi-week milestone.
**Engine Research column:**
- `None (Python / .sdl / GL)` = buildable with known formats and hooks.
- `Targeted RE (Claude)` = Claude inspects 1–3 specific functions/vtables in `HitmanDlc.dlc` / `EngineData.dll` / `RenderOpenGL.dll` or local Glacier dumps (`tasks/OTHER_TITLES.md`).
- `Deep RE (Claude)` = multi-subsystem reverse engineering & headless probing by Claude.

| Rank | Feature | Inspired By | Size | Payoff | Engine Research Needed? |
|---|---|---|---|---|---|
| **1** | **Universal Bullet Decals + Material Impact Dust/Sparks** *(fix missing `0x200000` receiver mask on walls/floors + spawn plaster/wood/stone bursts)* | *Kane & Lynch 1/2* | **S–M** | **Very High** | **Targeted RE (Claude):** projectile hit query `0xfdd76d0` (`FIXES.md`) & `ZPARTICLE` spawn / `Pack.SPK` class-mask pass. |
| **2** | **Full Mid-Mission Save System v2** *(restore NPC script states, scene ints/floats, doors, world items, clip ammo — no broken F9 alerts/bodies)* | *H2SA* / *Contracts* (`OTHER_TITLES.md`) | **L** | **Transformative** | **Deep RE (Claude):** scene var store path, `ZDOOR` state, script VM state (`PSCR` stack/state) + H2SA `ZSaveGame` comparison. |
| **3** | **Varying Repeating Ground & Wall Textures** *(per-face seamless variants + OpenGL macro/micro detail pass — §5)* | *Contracts* / *Blood Money* / *K&L* | **M** | **Very High** | **Minimal / Targeted RE (Claude):** Python `XTFP`/`Pack.PAL` pass needs **None**; OpenGL detail texture hooks `RenderOpenGL` `glBindTexture` / `GL_TEXTURE2`. |
| **4** | **Silent Rear Knife Kills & Non-Lethal Knockouts** *(rear stealth throat-slit / knock-out blow with sleeping Zzz / timer instead of mandatory lethal gunfights)* | *H2SA* / *Contracts* / *BM* | **M** | **Very High** | **Targeted RE (Claude):** reuse C47 fibre-wire rear-cone check (`0xfde8198` neighbourhood) for knives + unconscious NPC state in `.sdl` / `ZCHAROBJ`. |
| **5** | **Post-Mission Stealth Rating, Witness Counter & Blood Money Newspaper** *(Silent Assassin..Mass Murderer + 640×480 newspaper overlay after missions)* | *H2SA* / *Blood Money* | **M** | **High** | **Targeted RE (Claude):** hook mission-end stats (shots fired, kills by type, alerts triggered, witnesses alive from `suspicion.rs`). |
| **6** | **K&L Destructible Props, Shootable Lights & Pillar Corner Chipping** *(lamps go dark when shot, doors splinter, extinguishers burst, pillar edges shed plaster chunks)* | *Kane & Lynch 1/2* / *Splinter Cell* | **L** | **Very High** | **Targeted RE (Claude):** `ZOMNILIGHT` runtime toggle on hit, `DebrisGravity` shard emitter, shootable prop health vfunc. |
| **7** | **Door Keyhole Peeking & Lockpicking** *(context-menu `"Peek keyhole"` camera view + tension-bar lockpick for locked doors)* | *H2SA* / *Contracts* / *BM* | **M** | **High** | **Targeted RE (Claude):** `ZDOOR` transform + lock flag in `HitmanDlc.dlc` (guided by BM lockpick `MSG_*` names in `OTHER_TITLES.md`). |
| **8** | **Ledge / Water Pushes & Accident Kills** *(push stunned or coastal-standing NPCs off balconies/quays into water; deaths from falls/drowning don't trigger murder alarms)* | *Blood Money* | **M** | **High** | **Targeted RE (Claude):** apply `BecomeRagDoll` impulse (`0xfe009f0`, already found!) on `"Push"` context action + NPC `drown.rs` check + `.sdl` accident flag. |
| **9** | **Body-Hiding Containers & Guard Body-Bagging** *(stash bodies in dumpsters/crates/manholes; guards bag & haul corpses away after alert cooldown)* | *Contracts* / *Blood Money* | **M–L** | **High** | **Targeted RE (Claude):** hide corpse `ZWINDOWS`/`ZGEOM` visibility & AI dead-body sight check (`IsDeadBody` `0xfdfe840`), `.sdl` carry state. |
| **10** | **Throwable Distraction Items (Coins / Empty Shells)** *(physical arc + bounce sound that triggers `rr_lure.py` without needing a silenced pistol)* | *Blood Money* | **M** | **Medium–High** | **Targeted RE (Claude):** spawn small rigid-body / arc projectile or `.sdl` sound-point lure on key press. |
| **11** | **Blood Trails & Character Wound Decals** *(bleeding victims leave floor drops guards can notice; persistent hit wounds on bodies & 47)* | *Contracts* / *BM* / *K&L* | **M** | **Medium–High** | **Targeted RE (Claude):** character `vfunc 0x454` hit-decal path (`FIXES.md`) + floor decal drop from bleeding `ZCHAROBJ`. |
| **12** | **Freedom Fighters / K&L Tactical Cover, Leaning & Wounded Crawls** *(guards step behind cover to reload/fire; leg/gut shots stagger or down NPCs)* | *Freedom Fighters* / *K&L* | **L** | **High** | **Deep RE (Claude):** combat `.sdl` cover-point selection + `ZCHAROBJ` limb-hit callback & stagger animations. |
| **13** | **Shop Weapon Upgrades & Custom Loadouts** *(spend Permanent Mercers on suppressor upgrades, low-recoil slides, extended mags, laser sights)* | *Blood Money* | **L** | **Medium–High** | **Targeted RE (Claude):** laptop shop inventory injection + runtime `ZITEMGROUPWEAPON` stat overrides (`SPEC_DIFFICULTY_AND_PROGRESSION.md`). |
| **14** | **Cross-Game Level Port: Daytime Beldingford Manor** *(installer builds playable C47 mission from player's local Contracts `C02-1_MAIN.ZIP`)* | *Contracts* (`OTHER_TITLES.md`) | **XL** | **Moonshot** | **Deep RE + Tooling (Claude + Antigravity):** Python `.TEX`/`.GMS`/`.PRM` readers (Antigravity) + C47 collision/octree/lightmap bring-up (Claude). |

---

## 4. Deep Dives on Key Roadmap Pillars

### 4.1 Full Save System v2 (Blueprint: `tasks/OTHER_TITLES.md` H2SA & Contracts)
Playtest 005 highlighted why checkpoint-by-replay v1 (`saves.rs` / `checkpoint.rs`) feels incomplete: reloading `F9` restarts the mission script cleanly, so living guards forget or re-trigger alerts weirdly and ragdoll/script state diverges.
- **Why H2SA (`other ioi games` dump, Claude-side only) is the Rosetta Stone:** H2SA is C47's closest engine sibling and exports 103 `ZSaveGame` / `ZLoadGame` functions showing the exact fields IOI serialized per class (`ZGEOM`, `ZGROUP`, `ZSTDOBJ`, `REFTAB`, `LINKREFTAB`, `TIMETYPE`).
- **Incremental Save v2 checklist (in order of player-visible impact):**
  1. **Scene integers & floats (`Com.GetSceneInt` / `SetSceneInt` store):** preserves mission progress flags (safe combinations, invitations seen, objectives ticked, strikes).
  2. **Doors (`ZDOOR`):** open/closed angle, locked/unlocked state, `ChangeOpenMsg` / `ProtectDoor` status.
  3. **World items (`ZITEM*`):** dropped guns, picked-up keys/bombs/poisons, and active magazine round counts (`clip ammo`).
  4. **Living NPC AI state:** current `.sdl` state/thread IP (or routine waypoint index + alert/calm state) + dead bodies' exact settled ragdoll pose so bodies never vanish or re-alert patrols on load.
  5. **Menu integration:** add **`Save Game`** and **`Load Game`** directly into the mid-mission `Esc` menu alongside `F6`, greyed out on Professional (0 saves) and showing `(N left)` on Normal.

### 4.2 Destructible Environments — *Kane & Lynch* Style (3-Tier Plan)
What made *Kane & Lynch: Dead Men*'s lobbies, nightclubs, and bathhouses unforgettable wasn't full terrain voxelization — it was **relentless per-shot feedback**: every round kicked up plaster dust, left a dark crater, chipped tiled pillars, shattered glass, and blew props apart. C47 can achieve 80% of that feel in Glacier 1 across three clean tiers:

- **Tier 1 — Every Bullet Leaves a Mark (`S–M`, immediate visual leap):**
  - *Root cause already found in `FIXES.md`:* C47's bullet impact handler (`HitmanDlc 0xfdd76d0`) queries objects in a 2 m box with class-mask bit `0x200000` (`BulletHole`), and almost no static walls/floors in C47's levels set that bit!
  - *Fix:* Either hook the box query in `0xfdd76d0` so static world meshes qualify for `EngineData` decals (`0xff75530`, already extended to `DecalSeconds=300` and 127 decals/surface!), or set the decal-receiver bit on static `ZGEOM` wall/floor objects in `build_mod.py`.
  - *Character wounds:* Hook character `vfunc 0x454` (or attach small red/dark wound sprites to the closest ragdoll/skeleton bone) so shot bodies and 47 show persistent entry/exit hits.
  - *Impact debris bursts:* Spawn 4–8 tiny `DebrisGravity`-governed chips + a brief translucent dust puff tinted by the hit texture's average `Pack.PAL` colour (grey concrete dust, brown dirt clods, tan wood splinters, white ceramic shards).

- **Tier 2 — Interactive Tactical Destruction (`M–L`, gameplay + spectacle):**
  - **Shootable lights (`ZOMNILIGHT` / lamp meshes):** Shooting a streetlamp, ceiling bulb, or desk lamp shatters the bulb mesh, plays a glass pop, disables its `ZOMNILIGHT` radius, and widens stealth cover in real time (guards nearby investigate the sound via `rr_lure.py`).
  - **Splintering wooden doors & locks:** Shotgun blasts or heavy rifle fire at a wooden door's handle/hinges blows out splinters and forces the door open (loud alternative to lockpicking).
  - **Volatile props:** Fire extinguishers vent blinding white steam clouds (stunning nearby guards for 3 s); red fuel drums / stove canisters / parked cars take cumulative bullet damage, catch fire, and detonate.

- **Tier 3 — *Kane & Lynch* Cover & Pillar Edge Chipping (`L`):**
  - Pre-tag or auto-detect 90° vertical wall/pillar edges in indoor shootout spaces (e.g. `C1_4` restaurant & HQ corridors, `C3_1` Budapest bathhouse tiles, `C4_3` compound).
  - Impacts within `25 cm` of a pillar corner swap or overlay a **damaged/exposed-rebar corner decal strip** and eject larger tile/plaster chunks onto the floor that stay there for `DecalSeconds`.

---

## 5. Plan for Varying Repeating Ground & Wall Textures

### 5.1 Why Repeating Textures Stand Out Now
With 16× anisotropic filtering, uncompressed full-colour textures, widescreen high resolutions, and `c47gfx` SSAO/bloom, C47's 2000-era tiling (`64×64` or `128×128` dirt, grass, cobbles, concrete quays, and brick walls repeated 20–100× across flat expanses in Colombia `C4`, Rotterdam `C2`, Hong Kong `C1`, and Romania `C5`) creates unmistakable checkerboard grids.

### 5.2 Comparing the Three Technical Approaches in C47

In C47's scene format (`tools/c47mesh.py`), each mesh has vertices (`REVP`), quad/tri indices (`CAFP`), face-texture records (`XTFP`, 12 bytes/face where `uint16 f[2]` is `texid`), diffuse UVs (`CVUP` `uv1`), and lightmap UVs (`CVUP` `uv2`).

| Approach | How It Works in C47 | Strengths | Weaknesses / Limits | Engine RE Needed? |
|---|---|---|---|---|
| **A. Per-Face Texture Variant Swaps** (`tools/rr_texture_variety.py`) | Build-time Python pass generates 3–4 subtle variants of high-repeat ground/wall textures in `Pack.PAL`/`Pack.DXT` (edge-preserved so borders still match!) and hashes each face's world centroid `(x, y, z)` to assign `XTFP` `f[2]` (`texid`). | **Zero runtime plugin needed**; works on OpenGL, D3D, and 3DFX; zero GPU/CPU cost; testable game-free in Python. | Only varies across **separate faces**. If one giant wall quad spans `UV 0..16`, swapping its single `texid` still tiles `16×` inside that quad unless subdivided. | **None** (`c47mesh.py` + `c47_unrepeat` already parse `XTFP` & `Pack.PAL`). |
| **B. OpenGL Macro + Detail Texture / Stochastic Shader** (`plugins/c47gfx`) | Runtime `RenderOpenGL` pass modulates tagged repeating world textures (`GL_REPEAT`) with a low-frequency macro noise (`UV * 0.11`, rotated `27°`) + high-frequency micro grit (`UV * 4.7`), or 2-tap stochastic hex-tiling in GLSL. | **Fixes giant single-quad walls (`UV 0..30`) effortlessly**; adds crisp up-close surface grain *and* broad macro dirt/damp patches; zero `.zip` size growth; live slider in Options! | OpenGL renderer only (D3D/3DFX fall back to stock or Approach A); must exclude UI, skyboxes, signs, and characters so faces/posters aren't mottled. | **Targeted RE (Claude):** hook `RenderOpenGL` world-surface draw or tag world `texid` handles at upload. |
| **C. Placed Weathering / Grime Decals** (`Pack.SPK` overlay quads or `EngineData` decals) | Place alpha-blended grime, moss, crack, and puddle quads (`0.5 cm` offset along face normal) at wall bases, alley corners, drains, and footpaths. | **Best artistic grounding** where walls meet streets; hides sharp 90° geometry seams that even SSAO can't disguise. | Not suited for covering entire jungle terrains (thousands of quads = z-fighting / overdraw risk). | **Minimal:** Python `Pack.SPK` mesh append (`c47_transplant.py`) or `EngineData` static decal call. |

### 5.3 Recommended Hybrid Plan (Phased, Best of Both Worlds)

Combine **Approach A** (build-time per-face variants for subdivided terrain/cobbles in all renderers) with **Approach B** (OpenGL macro/detail shader for giant tiled walls and close-up crispness), plus **Approach C** as an optional polish pass:

#### Step 1 — Build-Time Per-Face Variant Pass (`tools/rr_texture_variety.py`, Size: `S–M`, Antigravity + Claude)
1. **Auto-detect repeating terrain/floor/wall textures per level:** Scan `XTFP` + `CVUP`: any opaque texture (`texid`) used on `>= 24` world faces with large cumulative world area (excluding `Characters/`, `Items/`, `Sky*`, signs/posters with non-repeating `0..1` UVs) is a candidate.
2. **Generate 3 seamless variants (`var1..var3`) per candidate:**
   - Apply low-frequency Perlin/value-noise luminance & warmth shifts (`±6–10%` soil dampness, moss tint on jungle grass, subtleaggregate speckles on concrete/asphalt) multiplied by an **edge-feather mask** (`smoothstep` to `0` within `4 px` of `u=0/1, v=0/1` borders — or periodic tileable noise!). Periodic noise guarantees **100% mathematical seam continuity** across every shared UV edge!
   - Append the new entries to the expanded `Pack.PAL` / `Pack.DXT` (`c47_unrepeat`).
3. **Deterministic spatial assignment:** For each face using `texid`, compute `h = hash2d(floor(cx / 200), floor(cz / 200))` so 2–3 adjacent triangles of the same quad/patch share coherent blotches rather than noisy per-triangle checkerboards, and rewrite `f[2]` in `XTFP`.
4. **Switch:** `texture_variety = yes` in `features.ini`.

#### Step 2 — OpenGL Macro & Micro Detail Shader (`plugins/c47gfx/src/detail.rs`, Size: `M`, Claude `graphics`)
1. **Upload one procedural `256×256` RGBA tileable noise texture** at `c47gfx` startup:
   - `R/G`: two octaves of smooth macro cloud noise (for large-scale brightness & warm/cool variation across `8–15 m` spans — breaks up `UV 0..20` brick/plaster walls).
   - `B`: crisp high-frequency micro-grain (concrete pores / soil grit visible within `3 m` of 47, fading out with mipmaps so it never shimmers in the distance).
2. **Tag eligible world textures:** When `RenderOpenGL` uploads a level texture (`glTexImage2D`) whose parameters use `GL_REPEAT` (`0x2901`) on both `S` and `T` and size `>= 64×64` (excluding transparent cutout/UI textures), mark its GL texture ID in a bitset.
3. **Render modulation (before HUD):** On `GL_TEXTURE2_ARB` (leaving `TEXTURE0` diffuse and `TEXTURE1` C47 lightmap intact!), apply `GL_COMBINE_ARB` (`GL_ADD_SIGNED` scaled to `±8–12%` macro at `UV * 0.13` rotated `27°`, plus `±5%` micro grit at `UV * 4.3` faded by distance).
4. **User control (`c47gfx.ini [Post]` + Options → Graphics):**
   - `SurfaceDetail=0|1` (default `0` if keeping `[Post]` strictly original-by-default, or `1` under `texture_variety`), `DetailStrength=0..100` (default `50`).

#### Step 3 — Targeted Wall-Base & Puddle Decals (Stretch `M`, Level Polish)
- Add subtle alpha-blended damp/dirt skirt quads along major street-to-wall intersections in showcase missions (`C1_1`–`C1_4` Hong Kong alleys, `C2_1` Rotterdam docks) where sharp 90° edges benefit most from architectural grime.
