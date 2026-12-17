# level-editor: research note + plan (2026-12-06)

Goal: an editor for C47 level packs that can't write a broken pack, so the owner can build the airport mission
(`airport-mission.md`). This note covers what the community tool "C47 edit" does and where it breaks, what our own
tools already handle, what's feasible, and the build plan. **Waiting for the coordinator's OK before the big build.**


## Progress (newest first)
- 2026-12-06 C1_4 street civilians (coordinator / owner job) - WORK IN PROGRESS, feature `street_civilians = no`:
  - Done: journal `mod/levels/c1_4_street_civilians.json` (written by `tools/rr_street_civilians.py --write`), build
    step in build_mod (apply_zip after the brothel patdown, C1_1 read from FRESH), new journal ops `setref` (also a
    ref table), `setscript` (a level-script variable by its declared name), `addfile` (a file from another level's
    zip), `c47lvl.open_level(repeat_dir=)`, `tools/c47pf.py` (pathfinder rooms / walkable cells, format from
    c47edit PathfinderInfo.cpp). Tests: `test_street_civilians_journal.py` (static 7/7, --stock FAIL),
    `test_street_civilians.py` (in game).
  - Result now: all 4 men (C1_1's RegularAsianMale_01/02/03, brown suit) spawn on C1_4's streets and WALK their loops
    at 96-135 cm/s, stay south of the restaurant, alive. Not good enough yet: now and then a man pops 5-8 m (biggest
    1 s step 476-825 cm; test wants <= 400) - with coarse routes the pops were 10-47 m.
  - Findings: (1) C1_1's men use Pedestrian.sdl with Path = 0 and PathList2 = a ZConditionList (GeomList = points;
    GetSeqLocation + WalkToRefLocationWait = pathfinder walking). In C1_4 a DUPLICATE of its Lists/Safepoints filled
    with our points does nothing (no teleport to point 0, men stand), while C1_4's original lists work (a man pointed
    at Lists/SafePoints_Guests teleported and walked). Not understood. (2) Path mode (script Path = the ZPATHGROUP,
    Looping 1) walks STRAIGHT legs between points, no pathfinder; a blocked leg (kerb ~20 cm between road and
    pavement, corners) ends in a snap to the next point. Dense points (every 4 m, snapped to pathfinder cell centres)
    shrank the snaps from 10-47 m to 5-8 m.
  - Next (pick one): (a) make the pathfinder mode work: try filling an EXISTING list's GeomList (e.g. a spare one) or
    compare the duplicate's bytes with an original (header, state byte, where it sits) - pathfinder walking would end
    the pops; (b) keep path mode but route every leg on one surface (road centre only, no kerb crossings; points 2 m
    apart), checking each leg against the pathfinder cells; (c) per-second track of where the pops happen
    (test_street_civilians prints biggest steps; add their positions) to see which legs are blocked.
  - Before merging: test_level_face_count + the saves tests on the built C1_4 (not run yet), feature back to yes.
- 2026-12-06 milestones 4-5: editing in the page (`tools/c47ed_web/edit.js`): position/rotation fields, To cursor,
  Duplicate, Delete (refused while referenced), Undo, arrow/PgUp/PgDn nudges, R turns, Shift+drag in top-down,
  Import... (search any clean level, copy into the selected group at the cursor), Place... (copy a character or item
  of this level to the cursor), 47 here, Save (gate), Boot test (headless, muted; waits for a running ship).
  Cursor = world point under the click (RGBA32F pass). Server: move/rotate coalesce (dragging = one op), a move
  returns only the subtree's new world matrices, geometry cached per mesh (duplicate ~0.9 s on C3_1).
  Test `tests/test_level_editor_server.py` (static, 12 checks; --stock FAIL). Checked in the browser pane:
  duplicate + move + rotate, import from C1_1, place a hotel guest, save through the gate.
  Owner guide: `tasks/LEVEL EDITOR.txt`.
- 2026-12-06 milestone 3: viewer. `python tools/c47ed_server.py airport` -> http://127.0.0.1:8747/ (127.0.0.1 only).
  Plain WebGL2 (`tools/c47ed_web/`): all meshes in world space in one buffer, one draw per texture (C3_1: 10147 objects
  drawn, 484 textures), textures decoded server-side to PNG (Pack.PAL paletted/RGBA, Pack.LGT), colour-ID picking,
  subtree highlight (ids are depth-first, so a subtree is an id range), free camera + top-down, object tree with
  search, properties panel (members, local pos/rotation, who refers to it). Toggles: textures, helper boxes
  (untextured trigger/room/sound volumes, hidden by default: they cover the floor plan), clip library.
  Checked by eye in the browser: C3_1 facade + scanner, top-down floor plan, street sign not mirrored (the game's
  frame is left-handed; the view flips Z). Not drawn yet: lightmaps, skinned characters (bind pose only).
  `mod/levels/airport.json` created (empty journal on C3_1 -> C3_BudapestHotel/Airport.zip).
- 2026-12-06 milestone 2: `tools/c47ed.py` = journal (`mod/levels/<name>.json`, replayed on the clean GOG level,
  deterministic: two builds are byte-identical) + CLI (new/list/add/undo/ops/build/boot/bisect). `add` applies the
  op once and refuses a bad one; `bisect` finds the first op that breaks the gate (or with --boot, the game).
  Test `tests/test_level_journal.py` (static, 8 checks; --stock FAIL). `boot` checked on C3_1 + duplicated,
  rotated scanner (alive). Later (airport milestone): build_mod builds journals from FRESH; check how the mod's
  texture upscale treats a level whose PackRepeat.PAL became a full Pack.PAL (import expands it).
- 2026-12-06 milestone 1 (branch level-editor): `tools/c47lvl.py` (pos/rotation, duplicate, delete, cross-level
  import incl. textures, lightmaps, texture animations, sound/message ids by name) + `tools/c47lvl_check.py` (gate).
  Tests: `tests/test_level_edit_ops.py` (static, 9 checks, --stock = old-tool damage -> FAIL),
  `tests/test_level_edit_boot.py` (in game: C1_1 + imported C3_1 scanner; C3_1 with a duplicate + a delete).
  **Found on the way:** Pack.LGT holds lightmap textures keyed by texture id; c47spk's remap of it (since 2026-11-29)
  scrambled the built laptops' lightmaps (C1_1/C2_1/C4_3/C5_1 _Laptop). Fixed in c47spk; test_insert_object now
  wants Pack.LGT byte-identical.
  Limits left: sounds the target level doesn't have are nulled with a warning (copying ANDS audio objects + Pack.WAV
  entries = later); line objects (flag 0x400) not importable yet; scripts (.sdl) named by imported characters are
  not copied yet (needed for NPC imports from other levels).

## 1. C47 edit (AdrienTD, GPL-3) - what it does

Source and builds are already on disk: `editors/c47edit-master` (source, ~5.7k lines C++ + ImGui/OpenGL),
`editors/c47 edit/` (v0.0.76 x86, v0.1.109 x64 = latest release, Apr 2025, plus two private "Release 3-24/3-25"
builds). Nothing had to be downloaded. The author says development has mostly stopped.

Features: object tree, 3D view (free camera, arrow keys + mouse, render one subtree at a time), ImGuizmo move/rotate,
property editor for every DBL member (classes.json), duplicate, safe delete (refuses if anything references the
object), drag to re-parent, create an object of any class, model import/export (assimp), texture import/export,
sound import/export, "subscene" extract/import between levels (objects + textures + sounds + message ids), ZDefines
window, pathfinder graph display, remove precompiled scripts (PSCR).

How it saves: it parses the WHOLE scene into its own object graph and writes every chunk back from scratch (new
PHEA/MANP/SOPP/XTMP/LBDP, meshes deduplicated, references renumbered from pointers). Repeat.* packs are expanded into
full per-level Pack.PAL/.DXT on save.

## 2. Why it's buggy (what goes wrong, from its source + our own findings)

1. ~~Pack.LGT object ids are never renumbered~~ **Correction (same day): wrong, C47 edit is right here.** Pack.LGT's
   NLAP chunks are lightmap TEXTURES keyed by texture id (C3_1: 5..3301 = IXTP, disjoint from Pack.PAL), not object
   records. It was OUR c47spk that renumbered them after inserts, which scrambled the built laptops' lightmaps
   (C4_3_Laptop: 39 lit faces without their lightmap). Fixed in c47spk; `c47lvl_check.py` catches it. So the
   duplicate crashes (#14) have some other cause; candidates are the ZDEF scene globals (C47 edit does renumber
   those) and the duplicated object types themselves (author: "certain objects make the game crash if duplicated").
2. **Rotation writes cast a negative float straight to unsigned** (`(uint32_t)(m._31 * 2^30)`, gameobj.cpp:555). That's
   undefined behaviour in C++. What you get depends on the compiler and the build (x86 vs x64, the /fpcvt setting): some
   builds wrap correctly, others clamp negatives to 0, which flattens the rotation. Not confirmed on the owner's builds
   yet; it would explain GitHub #18 ("weapon orientation changes after import"). Our writer packs with signed ints.
3. **Whole-scene rewrite.** Any field it doesn't model exactly comes out changed: -0.0 becomes 0.0 (harmless, but it
   made our hand-made levels hard to diff), Repeat.* textures copied into every level (bigger zips, texture ids no
   longer comparable between levels), meshes deduplicated (offsets move).
4. **Subscene import is incomplete** (the author says so; GitHub #6 "reference error"): it throws if an object refers
   to anything outside the copied subtree, and copies only the first LGT chunk ("TODO: Improve").
5. **No validation.** It saves whatever is in memory. A bad duplicate or delete gives no warning until the game crashes.
   Closed GitHub bugs: duplication crashes (#14), C5_1/C2_2 crash after mesh import (#21).
6. Usability: the level isn't drawn until you shift-click a root; editing anything other than position, rotation and
   colour is "may crash".

## 3. What we already have

- `tools/c47spk.py`: chunk round trip asserted byte-identical, edits only what changed (unchanged chunks are copied
  byte for byte). `insert_object` inserts anywhere (clip or main tree) and renumbers T_REF / T_REFTAB, nested script
  DBLs and the ZDEF globals, and copies the tag state byte. `clone_subtree` = Duplicate. `unshare` splits
  shared DBLs. Tested in game: `test_insert_object.py`, `test_clip_insert.py`.
- `tools/c47_transplant.py`: copies a mesh + its textures into another level (header face count kept right, lightmaps
  copied or dropped, verified by reading back). Limit: the object must already exist in the target.
- `c47mesh.py` (mesh read), `c47_glb.py` (glb -> game mesh, byte-identical to C47 edit's import), `c47_textures.py`.
- Static checks: `test_level_face_count.py`; headless boot: `re/headless.py` (`Game(level)`, muted by default, mouse
  stubs) and `re/smoke.py` (OK / CRASH / HANG per level).

Missing: object delete, matrix (rotation) read/write, cross-level copy of NEW objects (a subtree with its meshes,
textures, sounds, scripts, message ids), and any GUI.

## 4. Feasibility

| thing | verdict |
|---|---|
| open / view / select / move / rotate / duplicate | Feasible, small. Positions are SOPP floats; rotation = XTMP 4 x int32 (2 rows of the matrix at 2^30, sign of z in bit 0; read code is clear). |
| delete | Feasible. Inverse of insert: renumber refs and ZDEF down; refuse (like C47 edit) when anything still refers to it, with a list of who does. |
| copy objects in from another level (metal detectors from C3_1) | Feasible, medium. `Security scanner` in C3_1 is one ZGROUP (routine `ZGROUP_MetalDetector`) + 10 children (scanner, AlertBox, monitor, floor, lamps, spotlight, glow). Needs: insert subtree + transplant meshes/textures into the NEW objects + remap sound refs and message ids by name + copy .sdl scripts the objects name. Lightmapped faces: copy if LGT is identical, else drop the lightmap (looks flatter). |
| place NPCs / items / 47's start | Feasible inside an existing level's walkable area: duplicate an existing character/item subtree, move it, change its script/properties. NPCs walk only where the level's pathfinder (ZPathFinder2 rooms) already covers. |
| brand-new geometry (walls, rooms) | Meshes yes (`c47_glb`, Blender), but NEW walkable areas need pathfinder data, rooms/portals (ZGATE) and collision that nobody has decoded. **Not in scope**; the airport is built by re-dressing an existing level (see airport-mission.md). |
| save can't produce a broken pack | Yes: every save runs the checks below and refuses to write if one fails. |
| boot check | Yes: headless, muted, off-screen, mouse stubs (existing `re/smoke.py` path). |

## 5. Plan (for the coordinator's OK)

**Architecture: Python backend + browser front end, nothing to download.** This machine's Python has numpy and
tkinter only (no Qt / OpenGL / pyglet). So: `tools/c47ed/` = a small local web app.
- `server.py`: `http.server` on 127.0.0.1 only (nothing leaves the machine, no game data in git). All level logic is
  `c47spk` (one code path for editor, build and tests).
- `index.html` + `viewer.js`: plain WebGL2, no libraries. Top-down (ortho) and free-fly camera, colour-picking for
  selection, move/rotate handles + numeric fields, object tree with search, property panel (classes.json names).
  Textures as DXT straight to WebGL (S3TC extension), flat colours as fallback.
- Opens in any browser (or the app's browser pane). RAM: one level parsed ~200-400 MB in Python, well under the 5 GB cap.
- Alternative if the owner prefers a native window: ask to `pip install` pyglet/moderngl (needs an OK: download).

**Edits are a journal, not a hand-edited zip.** Every action is appended to a JSON file
(`mod/levels/<name>.json`: base level, then ops like `move "<path>" x y z`, `rotate`, `duplicate`, `delete`,
`import C3_1:"<path>" under "<path>"`, `set "<path>" Member value`). Save = replay the journal on a fresh copy of the
clean GOG level and write the zip. So:
- builds stay reproducible from FRESH (like `c47_handmade_split`), `build_mod.py` can build the airport level the same
  way, and the JSON (names + numbers, no game data) can live in git;
- undo/redo = drop/restore ops; a bad op can be found by bisecting the journal.

**Save gate (every save, refuses to write on failure):**
1. chunk round trip of the output; 2. scene header face count = XTFP records (test_level_face_count rule);
3. every T_REF / T_REFTAB / ZDEF ref in range and pointing at the same-named object as before (except retargeted
   ones); 4. Pack.LGT lightmap textures present for every lit face, ids not shared with Pack.PAL; 5. PHEA in depth-first order, TORP/PLCP counts = object counts,
   tag state bytes = parent/sibling; 6. lightmap UV slots (`c47mesh.uv2_overruns`); 7. textures referenced by faces
   exist in PAL/DXT, IXTP >= max id; 8. scripts named by routines exist in the zip.
   Plus a "Boot test" button: headless muted run, 20 s game time, OK / CRASH / HANG + a screenshot.

**Milestones (each its own commit + test, reported as a mergeable piece):**
1. `c47spk`: matrix get/set, `delete_object`, `import_subtree(from_level, ...)` (+ sound/msg/script remap), and a
   `validate(level)` module with the checks above; static tests (`tests/test_level_edit_ops.py`) and one in-game test
   (C3_1 metal detector copied into C1_1, moved; level boots).
2. Journal format + `c47ed_cli.py` (apply / validate / boot), usable without the GUI.
3. Web viewer: load, draw, pick, tree, properties (read-only).
4. Editing in the viewer: move/rotate handles, duplicate, delete, import-from-level browser, place NPC/item/spawn
   (= duplicate a template), save through the gate, boot button.
5. Owner hand-over doc (`tasks/LEVEL EDITOR.txt`, plain words).

Effort guess: 1-2 = one session day; 3-4 = one to two more. Rough order of game-slot use: one boot test per milestone.

## 6. Open questions for the coordinator / owner
- OK to build as a local web app (no downloads)? Or pip-install a GUI library (needs the owner's OK)?
- Journal JSON in git (`mod/levels/`): fine? It holds object names and coordinates only.
- The airport's base level (airport-mission.md proposes C3_1, the Budapest hotel: big lobby, guests, guards, metal
  detectors already in it).
