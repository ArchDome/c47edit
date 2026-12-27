# C47 AI scripts: how they run, and how we could change them (spike, 2026-11-28)

## Findings
- Level AI runs from **precompiled bytecode** in the scene: SPK chunk `PSCR` (C1_4: 718 KB).
  The `.sdl` files in the level zips are leftover source; the release engine ignores them.
- Removing `PSCR` loads the level fine but **silently disables all AI** (nobody moves or shoots). No error.
- `PSCR` = header (size, 0x3F000000, count=30) + one block per script *instance class*, each a **fully linked
  image**: e.g. `C1_4_Zun.sdl` block contains Being/Man/ArmedPerson/Guard/C1_4_Zun states, handlers,
  property table (`MaxHitpoints`, `GuardPoint`, ... `refPosHQ_Zun1` with offsets), ~30 KB.
- EngineData.dll: the scene loader has a `packed` flag; the unpacked (from-source) path is compiled out:
  `ERROR: Game Release only supports packed scenes` (func 0x0FF6DB40 at image base 0x0FF40000-ish).
  So there is no developer switch to make the game compile `.sdl` itself.
- gsc.dll (GSC = Glacier Script Compiler, `Z:\Engine\GSC\Source\GSCDll.cpp`) still contains the **full compiler**
  (`Compiler_t`, CompileError, "Compiling: %s") and the precompile API on its script-DLL object
  (vtable at 0x0FC32294 when loaded at its preferred base 0x0FBF0000):
  - `[32]` PreparePrecompileScripts (sets flag at +0xA1), `[33]` GetPrecompileBlock(a, b) (requires the flag)
  - `[14]` returns the global compiler/runtime object; `[16]-[21]` forward to it
  - `Create()` export builds the object; it needs `Globals.dll` (`g_pSysInterface`, `g_pSysCom`) and the native
    interfaces (`ITEM`, `GeomUtils`, `EngineData`) to resolve calls like `TrackLinkObj.GetSuit` at compile time.
- No public tools cover this (re47 decompilation skips gsc.dll; 47tools has no script support).

## Options
A. **Use the compiler inside the running game** (recommended): the game already has gsc.dll + natives initialised.
   From Python: attach to hitman.exe, run a small injected x86 stub (keystone-assembled) that calls the script-DLL
   methods (prepare precompile -> compile our .sdl -> GetPrecompileBlock), copy the block out, splice it into the
   level's `PSCR`. Needs a few sessions of dynamic RE to pin down the exact compile call and block format.
B. **Patch bytecode directly** for small tweaks (constants, state jumps). Cheaper per change, but can't add new
   logic like dialog or escorting.
C. Stay data-only (what the mod does today).

Everything script-based on the wishlist depends on A: Tzun's warnings, restricted-area warnings for all guards,
escorting trespassers out (Hitman WoA-style), Ivan noticing bodies, guard small talk, suspicion meter logic.


## SOLVED (2026-11-28, same day)
- The engine **does compile missing scripts at level load**: if a script's entry is absent from `PSCR`, the game
  compiles the `.sdl` from the level zip (zip wins over loose files) with its real native resolver. Earlier
  "no AI" results were caused by compile errors in my test script (one failing script = no AI).
  **So a modified script ships as: new `.sdl` in the zip + its entry removed from `PSCR`** (`tools/pscr.py`).
  No injection needed on players' machines. Done in `build_mod.py` for `tzun_warnings`.
- `tools/re/gsc.py` = in-game compiler for development: attaches to hitman.exe, installs a print logger
  (captures "Compiling", errors with line numbers) and a native-import resolver, and calls
  `gscobj->vtable[8](name, resolver, 0, 1)`. The resolver struct is `[vtable][list obj]`: vtable slot0 int,
  slot1 float, slot6 (5 args, ret 0x14) for interface refs; list = per-object native interfaces (25-byte
  entries `TrackLinkObj`, `GeomObj`, `Ctrl`, copied live via `find_nif.py`; pointers change per session).
  `compile_text(g, source)` compiles text via a loose file in the TEST install. Use it to check syntax fast.
- Round trip: original Tzun recompiled -> same size as shipped (31228 B), 113 bytes differ (initial values);
  the other 29 entries byte-identical.
- **SDL ordering rules** the compiler enforces (all originals follow them): members, then `Constructor`,
  then functions, then states, then `HandleEvent`. Breaking it gives a bare "parse error" at the first
  out-of-place declaration.
- More found 2026-11-30 (branch levels; `tools/scratch/compile_member.py module:function` compiles a patched script
  text in a running game and prints the errors): (a rule noted here before, "local declarations only at the top of a
  block", is wrong: 306 stock ones stand in mid block, checked twice 2026-12-25); `while (x) stmt;` without braces = parse error; a negative literal or any expression as an
  argument to a SCRIPT function (`MyFunc(-750.0)`, `MyFunc((0.0 - 750.0))`) = parse error, native calls
  (`TrackLinkObj.RunToAbsolute(-750.0, ...)`) take them - pass a variable. Clip objects made at run time (the pieces
  of a broken DynShatter) are not found by `GetObjectRef(name)` (returns 0).
- A scene int that holds an object's number is named `l<..>Ref<..>`, or listed in `plugins/c47menu/src/scene_ref.rs`: a load
  gives every object a new number and must not write the old one back (`tools/tests/test_scene_refs.py` checks it).
- `PSCR` header: u32 size, f32 0.5, u32 count; entries = C-string name + image, contiguous (`pscr.split/join`).
- The compiler is one-pass: a **function must be defined before it is called** ("Cannot call unknown function").
  States can be referenced before they are defined.
- `Dialog.ShowText(res)` works without `Dialog.Enter()` (subtitle + voice, no camera) and returns the line length;
  the subtitle stays until `Dialog.RemoveText()`.
- Scene ints (`Com.GetSceneInt/SetSceneInt`) are shared by all scripts and work for cross-guard coordination
  (`RR_Escorter`, `RR_TrespassWarnings`).
- **Size limit**: compile aborts with `Fatal: cannot allocate segment space` once a script's linked image passes
  ~39.6 KB (measured: C1_2_BlueLotusMember 39055 B ok, +530 B ok at 39584, +~900 B fails). Nested `handleEvent`
  blocks with `switch` cost a lot. Measure with an in-game compile + `GSC.precompile_block()` (pscr.split, find
  the entry). Biggest originals: C1_4_RestaurantGuard 38.8 KB, C1_2_BlueLotusMember 37.6 KB (PSCR sizes).
- Not a precompiled-vs-source issue: compiling a whole level from source hits the same limit (and C4_1 has a
  leftover source that no longer compiles), so only changed scripts and their includers are recompiled.
- Each PSCR entry is a fully linked image, so a subclass can keep its precompiled code while its parent's source
  changes (used for C1_4_RestaurantGuard).
- In-world speech: `Dialog.ShowText` + `sleep` + `Dialog.RemoveText` without `Dialog.Enter` = voice + subtitle,
  no camera change, player keeps control (`tools/rr_free_speech.py`).
- **Limit cause and fix**: `Compiler` object (`[0xfcb2554]`) has two segments {ptr, used, cap} at +0x575 / +0x581,
  both built by `0xfc030ac(size)` with `mov edi, 0x7530` (0xfc04771, file offset 0x14771). `0xfc030f3(n)` adds n to
  used and throws "cannot allocate segment space" when used >= cap. +0x581 holds the code (29968/30000 used after
  C1_2). Instruction table at 0xfca50e0 (80-byte entries: index, length, operand size, name): call/jmp/jmptrue/
  jmpfalse/switchstate all take 4-byte operands, so code past 32 KB is addressable. Patched to 0x20000
  (`build_mod.patch_gsc`, feature `script_size_limit`). 0x7530 appears nowhere else in gsc/EngineData/system/
  Globals/hitman.exe. Verified: 41.7 KB C1_4_RestaurantGuard compiles and runs.
- NIF calls are type-checked strictly: `Com.SetSceneFloat("x", System.GetTime() + f)` fails with "Signature mismatch
  for NIF call"; pass a float variable. A compile error in an #include'd change makes every dependent script fail.
- `&&` / `||` do NOT short-circuit: every operand runs, so `if (a && SideEffect())` calls SideEffect() even when a
  is false. Found when C1_4's escort started for guards who merely saw 47 outside restricted zones (2026-11-29). Put
  calls with side effects (state switches, timers, HUD) in a nested `if`.
