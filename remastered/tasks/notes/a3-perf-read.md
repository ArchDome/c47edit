# a3-perf-read: what our code adds to start-up and level-load time (2026-12-24, reading only)

Branch a3-perf-read (from swarm-next 3692ee2b). No code changed, no game run. Everything below comes from reading the
plugins, build_mod.py, the installer and the launcher, plus the owner's own records in playtests 041 / 042
(Feedback\startup_*.txt from c47gfx startlog.rs, and session_*.jsonl with the engine's "Alloc Sequence ok in" timer).
Left out as briefed: throw_any.rs, disarm.rs, takedown.rs, rr_enforcers.py, the ab-p-* / ab-l-* branches.

## In plain words
- **Level loads:** the one big, proven cost is the owner's texture replacement (hd_textures / the playtest presets; it
  is OFF in the release build, `hd_textures = no`). Same preset (playtest023), two playtests: 041 had TextureReplace=1
  but an empty textures folder, 042 has the 3218 textures and a 1.3 GB cache. C1_4 took 0.97-1.13 s in 041 and
  1.75-1.79 s in 042 (warm), 5.36 s for the first C1_4 of the 042 session; each laptop 0.29-0.39 s vs 0.47-0.67 s.
- **F9 / respawn:** the saves route still has fixed wall-clock waits (timers, not "wait until X") on top of the engine's
  reload. They exist for robustness; their sum per F9 is not measured.
- **Start-up:** our plugins do almost all their work on their own threads, so they don't hold up the main menu. What
  does sit on the game's thread at start-up is small or only on a failure path. The settings window (Setup.exe) is a
  one-file PyInstaller exe: 1-3 s before its window, but only when the player starts through it.
- The biggest start-up lever is not ours: the intro logo scene (~2.4-3.1 s of game time before the menu, every start).

## Real start-up timeline (playtest 042, 13:13:49 and 13:05:27 starts)
c47gfx worker starts (renderopengl + system.dll already mapped, so dsound.dll = c47load came in after them) ->
+16-32 ms our RenderOpenGL / System patches -> +172 ms game window in front -> +2.4-2.5 s HitmanDlc mapped and patched
-> session log "Execute Pop Scene" (the intro ends) at 7 s process uptime (gt 2.9-3.1) -> main menu.
The 2.2 s between "window in front" and "HitmanDlc" is the engine's renderer / mode switch / data set-up: nothing of ours
waits there on a normal start (see S3). No stock baseline exists, so our share of it is unproven.
Measuring gap: startlog's "first frame (post pass ran)" fires only at the first GRADED 3D frame (the first level, 21-25 s
in 042), never at the main menu. A one-line `stage_once` on the first SwapBuffers (or c47menu's first menu frame) would
give "double click -> main menu" in every owner start record.

## Ranked (biggest likely cost first)
| # | what (where, which thread) | estimate and how | sure? | plain fix (not done) | measure with |
|---|---|---|---|---|---|
| 1 | Texture replacement data per load (c47gfx texrep.rs load_png / cache_read / upload / world; game thread). Owner preset only. | +0.7-0.8 s per C1_4 load warm, +4.4 s for the session's first C1_4, +0.15-0.3 s per laptop (041 vs 042 logs above; load-speed.md: C1_4 cache = 887 files, 331 MB of raw BGR(A) read per load, engine CPU mip chain for 32-bit replacements, glTexImage + glGenerateMipmap per world texture) | certain | keep the cache as DXT/BC with its mips (glCompressedTexImage2D): 4-8x less to read and upload, no CPU mips; an optional size cap ([Render] TextureMaxSize=1024 = 4x less); build the cache at install / in the settings window so no player load is the decode run | `python tools/re/load_timing.py --level C1_4 --runs 3` on the owner preset, then `--env C47GFX_TEXCACHE=0` and `--plugins none`; it prints the texrep timers (c47gfx_texrep 16-27: file, decode, engine upload, GL, cache) |
| 2 | F9 / respawn fixed waits (restart.rs rs_tick: 2500 + 800 + 1200 + 500 + 250 + 1500 ms on the death route; QL_UP_MS 1000; checkpoint.rs steps of 400-500 ms, CK_RUN_GAME_MS 1000; saves.rs SV_LOAD_AT +400). Worker thread, but the player waits. | QuitLevel F9: likely 2-4 s above the engine's reload; the death route up to ~6.8 s of timers (sum of the constants) | certain they exist; sum unproven | replace each timer by its condition (button shown, scene pushed, the click pumped - lk_click_pumped already does this for one step); files are owned by the saves session | `python tools/re/respawn_timing.py` (written 12-08, unfinished: F9 stalled at the laptop in that harness); or the 1 s session-log stamps of an owner F9 |
| 3 | Settings window = Setup.exe (tools/build_launcher.py: PyInstaller `--onefile`), only when started through it (Steam's launch prompt) | 1-3 s before the window: a one-file exe unpacks Python to %TEMP% on every start (more with a virus scan) | likely (that path only) | `--onedir`, or a small native window | `Measure-Command { & "<install>\Setup.exe" --selftest }` (builds the window hidden and exits; no game) |
| 4 | Post-processing shaders (c47gfx post.rs build(): 7 GLSL programs + LUT, game thread, at the first graded frame = the first level load of each run, again after a renderer reload) | 50-350 ms once (5-50 ms per program in a legacy GL context, driver dependent) | likely | build at the first main-menu frame when any effect is on (the menu stays ungraded, only the compile moves) | `python tools/re/load_timing.py --level C1_4 --sample` (first load: post.rs frames on the game thread); there is no timer around build() |
| 5 | Door scans on save and load (saves.rs doors_scan via door_capture / door_restore): every committed private read-write region through ReadProcessMemory, a u32 compare per word | 0.1-0.5 s per save and per load restore (500 MB-1 GB of private heap with hd textures, ~1-2 GB/s for copy + compare) | likely | remember the doors' heap region at level start and scan only that; or take doors from the object table | none today; a QPC counter export next to c47menu_sv_doors |
| 6 | Bigger level zips (build_mod level packs: C1_4.zip 5.5 -> 22.9 MB on disk, 17 -> 49.6 MB unpacked; Pack.PAL 16 MB, ANM 6.7, DXT 4.5, WAV 3.6 now inside the level zip; all level folders C*\*.zip 59 -> 495 MB, du) | +0.05-0.25 s per load (load-speed.md: mod data, no plugins 0.74-0.99 s vs fresh 0.70-0.74 s; stored instead of deflated: no gain) | certain (measured), small | only trimming content would help | `python tools/re/load_timing.py --level C1_4 --plugins none` vs `--game "<GOG FRESH copy>" --plugins none` |
| 7 | DSOAL (eax_reverb = yes): the game's DirectSoundCreate opens OpenAL Soft (dsoal-aldrv.dll, WASAPI device + mixer thread) on the game thread at sound start-up; c47load's DllMain loads every scripts\*.asi under the loader lock at that moment | +0.05-0.3 s over the system dsound (device enumeration + open) | possible, unmeasured | none needed unless measured big; alsoft.ini could pin the backend (`drivers = wasapi`) to skip probing | two real starts with eax_reverb on / off (installer), compare startup_*.txt and the session's first "Execute Pop Scene" uptime; ALSOFT_LOGLEVEL=3 ALSOFT_LOGFILE=<J: path> for OpenAL's own steps |
| 8 | texrep per-texture overhead besides the data (texrep.rs): 2 GetFileAttributesExA per texture without a PNG (N_MISS), 6-8 kernel32 export-name walks per texture (k32() resolves by a linear name search on every call), wglGetProcAddress per world texture | 0.05-0.2 s per load with TextureReplace=1 (~1000-2500 lookups x 20-60 us) | possible | list the texture folder once at setup into a sorted name table; keep the function pointers in statics (QPC already is) | load_timing.py timers 16 (file, misses included) and 23 (misses) |
| 9 | First curtain of a session (loadscreen.rs ls_show -> st_load + turntable.rs tt_pick, called from saves.rs sv_load_from / sv_respawn on the game thread): reads Sounds\LoadScreen.wav (16.4 MB) and LoadScreen\Silverballer.c47tt (6.9 MB) whole | ~10 ms warm, 50-500 ms from a cold disk, once per run | possible | read both on the worker when the first mission starts | none; test_saves_load_theme prints the curtain counters only |
| 10 | c47turn find_clip (lib.rs 150, from clips() on the game thread at each new 47 set-up: level load, restart): 32 clip names, up to 2 x 1024 records each, one VirtualQuery per record | 5-40 ms per set-up (~20-60k VirtualQuery calls at 0.5-1 us; the set size is not known statically) | likely, small | one VirtualQuery for the region, then plain reads (as nearest_body does), and one pass over the records for all 32 names | `python tools/re/load_timing.py --level C1_4 --sample` (c47turn frames right after the load); c47turn_clips only shows the found bits |

## Also seen (no player wait on a normal PC, or tiny)
- **hero() has no "no 47" cache** (restart.rs 31-41): the 500 ms cache only keeps a LIVE 47, so in menus and during loads
  every call is a full 0x40000-slot object-table scan (86 call sites in c47menu). Mostly on the worker thread: CPU, not a
  wait, on 4+ cores; a 2-core laptop may feel it in loads. Fix: remember the miss for 100-250 ms. Measure:
  `python tools/re/scan_rate.py --secs 10` (menu / mission / pause scenes; written 12-24, not run yet).
- **hints.rs scan()**: once per level (worker, 300 ms after the context-menu object appears, up to 3 tries) it reads every
  private read-write region up to 64 MB and compares bytes; it stops early only when NC copies of each text are found,
  so in practice it walks all of it. With hd textures that is 0.5-1.5 GB: roughly 0.5-3 s of one core right after the
  level starts. Not a load wait on this PC; a hitch risk on the minimum-spec laptop. Fix: search only the region where
  the first copy was found, or stop after the first copy.
- **keyhole.rs doors_scan**: the same whole-heap walk, on the game thread, but only on the K key (and every 1 s while a
  level has no doors, backing off after 4 empty scans). A gameplay hitch, not a load cost.
- **ini reads**: at start-up ~160 key reads in c47menu (c47menu.ini is 53 KB), ~60 in c47turn, ~30 in c47gfx, all on
  the plugins' own threads (GetPrivateProfile* re-reads the file each call: ~30-90 ms in total, off the game thread).
  Per level: hunt.rs reads Cells + up to 9 keys of the 127 KB c47hunt.ini, rating.rs ~12 keys: ~5-20 ms per level.
- **Display mode gate** (c47gfx focus.rs g_cds, game thread): waits for the ini (READY, set within ms of the worker's
  start; at most 3 s) and retries a REFUSED switch 12 x 250 ms. Zero on a normal start, up to 3 s only on a failure.
- **pixfmt.rs** (up to 400 DescribePixelFormat calls) only with BetterDepth / MSAA (both off by default).
- **c47hud** wakes every 1 ms forever (Sleep(1) loop): CPU only.
- **c47load**: maps 5-6 small DLLs (c47menu.asi ~1 MB) under the loader lock; each plugin's DllMain only starts a thread.
- **PlaytestDebug=1** (owner playtests only): the engine log goes to c47menu's window by SendMessage, one WriteFile per
  line, ~100 lines per load: a few ms.
- **The ~0.21 s floor**: every _Pre scene and OptionsScreen shows "Alloc Sequence ok in 0.21-0.22" with no data at all.
  Probably the engine's own (fresh C1_2 is 0.31 s in load-speed.md), not checked against stock:
  `python tools/re/load_timing.py --level C1_2 --plugins none` vs the default run would settle it.

## Unproven / for later (all need a game run)
- Items 2-5 and 7-10 are estimates from the code, not measurements; only 1 and 6 are measured (logs / load-speed.md).
- 042's 5.36 s first C1_4: whether the cache files were cold on disk or being written (decode run) is not in the log.
- The C3_1 briefing laptop's 12-13 s outlier (load-speed.md, "32-bit memory pressure?") is still open.
- Our share of the 2.2 s "window -> HitmanDlc" stretch at start-up: needs a stock start record to compare.
- No file of another session was touched; the saves-owned items (2, 5, 9) are written here for the saves session.
