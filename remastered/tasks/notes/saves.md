# saves session notes (newest first)

## 2026-12-02 (morning) - the busy-PC load crash (test_saves_alert "read failed at 1d10a0", 007 blocker): FIXED

- Symptom: passes alone, but on a busy PC (3 copies of the test at once, 20 s apart: 2-3 of 3) the game dies during
  a load at `hitmandlc.dlc+0xe5254` (0xfda5254, FUN_0fda51c0 = the base IK actor's item-message handler, ZIK.cpp;
  it reads `rItem` out of its parameter block, param_3). The read error is the test noticing its game is gone.
  Not the v6 restore (`[Saves] Members=0 TimeRebase=0 ExactStates=0` still crashed) and not debug mode (off).
- Cause, from a crash hook with the game stopped (scratchpad crash_dump.py; the COFF symbols of
  target/.../c47menu.dll for our frames): the receiver is 47 (vtable VT_PLAYER), the message id is 0x4b = 47's own
  `[h+0x2f8]` = MSG_PUSHBUTTON (his ids MSG_PUSHBUTTON .. MSG_RELOADWEAPON = 0x4b..0x52, registered in 0xfda5e80),
  the parameter a bare ref (0x81616), and the call comes from `window::menu_proc -> checkpoint::ck_items`: the
  replay's MSG_REMOVE/ADDITEMTOINVENTORY. msg_id asks `[sysi+0x59]` (the scene manager); while the load's restart
  is between scenes (the briefing laptop / C1_2_Pre coming up) it answers from another scene's table, so our
  "remove item" reached 47 as "push button" with a ref where a parameter block belongs. On a quiet PC the replay's
  1 s "mission running" wait always ended after the scene switch; on a slow one it didn't.
- Fix: `checkpoint::hero_ids_ok(nv, h)` = msg_id("MSG_PUSHBUTTON") == 47's [h+0x2f8]. No message to 47 while it
  fails: WM_CK 1 (47 placed, kills, ck_items) goes back to phase 2 (another minute to give up); WM_CK 2 (ammo,
  bodies) only after step 1 and retries in 500 ms; WM_SV 2 (sv_place_living: living characters, world items' pick
  up / drop) is posted again in 400 ms, up to ~25 s, then "load failed" (SV_ERR 9) instead of a crash.
  Export `c47menu_ck_defer` (steps put off: WM_CK 1 | WM_CK 2 << 8 | WM_SV 2 << 16), printed by test_saves_alert.
- Results: 3 rounds x 3 copies at once after the fix: 0 crashes in 9 games (before: 8 of 12); one run shows the
  guard working (WM_CK 1 put off once, then the load completed and passed). (A run whose own save was deleted by
  a parallel copy - all copies share C47Saves - fails "saved"; that is the stress set-up, not the plugin.)
- Tried first and reverted (no effect): restart.rs pressing its death-screen Enter only while the laptop isn't up /
  47 exists - keys weren't the cause.
- test_saves_alert also prints the traceback, whether the game lives and its last 25 log lines when it stops early.
- Open: (1) the other message senders to 47 outside a load (playtest.rs's inventory() for F12 snapshots, death.rs
  respawn's load runs through the same guarded steps) don't check hero_ids_ok - fine while the mission runs, worth a
  look if a crash like this shows up elsewhere. (2) All saves tests share the test install's C47Saves folder and
  delete it at their start, so two of them at once can break each other (RUN_ALONE keeps run_all safe). (3) The
  dropped-item exact spot still waits on the owner's 007 feedback.

## 2026-12-02 (night) - save format v6: script member variables + script time (c47menu `saves.rs`)

- **Members**: a character's script members are the gsc VM's data block `[vm+0xe0, vm+0xe4)` (buffer object at vm+0xdb,
  filled from the class's initial image, gsc 0xfc1c6e8; the interpreter FUN_0fc16efe addresses a member as block +
  operand). String members are std::strings inside it, their offsets listed at vm+0xc2 (count vm+0xca, the VM destructor
  0xfc1c769). Two fresh loads give identical blocks except heap pointers, so refs are stable in a fresh copy of the level
  between two fresh processes (`tools/scratch/gsc_members_probe.py`) - but a reload IN the same process gives objects new
  generations (ref = generation << 18 | index: a guard's 0x80210 became 0x10077d). A save keeps each living character's
  block (up to 2 KB) with every word that names a character (its track-link object, its group, or 47) replaced by a tag
  (0x7fa00000 | kind << 16 | index in the save's list: a NaN pattern); a load turns tags into that character's ref now
  (found by name) and writes back only **floats** (positions, timers; 0 over a float) and **character refs** - not
  strings, pointers, ints or other refs. Copying ints / raw refs lost the game in test_saves (2 runs in 3, then 3 of 3):
  some ints climb with time and differ per guard (+0xd4 / +0x410 / +0x2c4: engine handles or sequence numbers), and refs
  to objects made during play name something else in a fresh level (`tools/scratch/members_diff_probe.py`,
  `ref_probe.py`). Not restored therefore: int members (enums, counters, bools), refs to non-characters.
  Then each script is switched to its **exact** saved state (`[Saves] ExactStates=1`, default on; a v5 file, or a
  character whose block didn't fit, gets the old mapping: Alert.Attacked / StandDown / GuardAlert). With raw refs it lost
  the game 3 of 3; with the ref tags test_saves x2, test_saves_alert and test_saves_members pass with it on.
- **Script time**: System.GetTime (gsc 0xfbf6c50) = (float) the engine's double at `[sysi+0x37c5]`, which a fresh level
  starts again (measured: 32 s at the save, 3 s after the load). GetTime is rerouted (a jmp at 0xfbf6c50) to add
  `SV_TOFS` = script time at the save - engine time at the load; a fresh mission start sets it back to 0. Fixes members
  and scene floats that hold times (RR_SpeechUntil, last-seen times).
- ini `[Saves] Members=1`, `TimeRebase=1`, `ExactStates=1`, `RespawnsNormal=5` (now in build_mod.py's ini; 0 = off, a safety switch). Format v6 (v5 files still load without members).
  Exports for tests: `c47menu_sv_members`, `c47menu_sv_tofs`. Test: `tools/tests/test_saves_members.py`.
- **Dropped-item spot: not fixed.** C47 has a QRigidBody too (`ZGEOM_QRigidBody`, vtable 0xfebc95c; geom vfunc
  0x248(name, create) returns it; the engine moves bodies with geom vfunc 0x160 + rigid-body vfunc 0xc events 1 / 2 and
  0x80 "Activate"). Setting 0x160 alone doesn't move a resting item even for a frame; sending the rigid-body events from
  a probe thread ended the game, and C47's body has no position field like Blood Money's CRigidBody +0x68
  (`tools/scratch/item_rb_probe.py`). Next try would be on the game thread, after reading the vfunc 0xc handler.
- ReVa (Ghidra MCP) was not loaded in this session (it started before .mcp.json); used the decomp files + capstone
  (`tools/scratch/disasm.py`).

## 2026-12-02 - one save system: F5/F9 = quicksave, respawn = load the newest save (c47menu `saves.rs`)

Owner decisions 2026-12-01 (spec section 8 updated to match):
- **F5 / F9** (`[Menu] CheckpointSaveKey` / `CheckpointLoadKey`) are this system's **quicksave** slot: `C47Saves\m<level>_99.sav`
  (+ `.bmp`), same file format, "Quicksave" in the F6 list (Load / Delete there, like the Autosave row). F5 grabs a fresh
  thumbnail, then saves; it counts against Normal's 5; Professional: F5 says "Professional: no saves". F9 loads the quicksave
  of this mission and difficulty through the full restore (living characters, states, doors, world items, scene values).
  Both refuse while 47 is dead, a load / restart runs, or the laptop / a menu is up. The old checkpoint-by-replay
  (`checkpoint.rs` ck_save, `c47_checkpoint.bin`) now only runs with the saves feature off (`[Saves] Enabled=0`).
  Under the hood a load still restarts the level the game's way and then sets everything (there is no other safe way to
  get a fresh level); the black curtain now says "Loading".
- **Respawn** = when 47 dies and the failed end is held (death.rs), the line reads "Enter: respawn at the quicksave /
  the autosave / the latest save / the mission start (N left)   Backspace: give up". Enter (pad A, click) loads the newest
  save of this mission and difficulty, any kind; none -> the restart route from the mission start. Counts: Easy unlimited,
  Normal `[Saves] RespawnsNormal=5`, Professional none (the plain "Mission failed" line, Enter = the game's own end).
  A respawn uses up no save (the load keeps the larger save count). A fresh mission start resets both counts.
  `respawn.rs` (the engine's own "Continue") stays off (`[Menu] Respawns=0`, known bug) - don't turn both on.
  New code: `ck_start(h, kill)` in checkpoint.rs (ck_load = ck_start(h, true)); death.rs dh_text asks `sv_death_text()` first.
- **Fix (Antigravity)**: "+ New save" picks a slot no FILE uses (any difficulty); it used to look only at the current
  difficulty's list and could overwrite another difficulty's `m<level>_<slot>.sav`.
- **Thumbnails** (owner: "grainy"): 384 x 216 (was 160 x 90), box-filtered from the frame (up to 8 rows x 4 columns per
  pixel, one read per thumbnail row), drawn as a linearly filtered texture (was a pixel zoom). Older 160 x 90 `.bmp`s show
  grey; their saves still load.
- Tests: `test_saves_respawn.py` (new), `test_checkpoint.py` (now the quicksave's F5 / F9, incl. a new process loading the
  file), `test_saves.py` (thumbnail size).
- Results 2026-12-02: test_saves_respawn PASS (5/5; `--stock` FAIL), test_checkpoint PASS (same game + new process, 4 cm,
  items, curtain), test_saves, test_saves_alert / doors / items / scene, test_death_wait, test_death_reload,
  test_signatures PASS (HUDMode as shipped). Note for tests: a fresh own_profile starts on Professional (no saves) -
  set the difficulty with `c47menu_sv_set_difficulty` first.
