# Ideas for Hitman: Codename 47 — Remastered and Restored

Proposals from code/doc audits for the owner and Claude to pick from. Nothing here is built until picked and moved to `tasks/BOARD.md`.
Format: **what** — why — rough size (`S` = hours, `M` = 1–2 days, `L` = multi-day).

---

## Quality of Life & UX
- **In-game mod controls cheat-sheet overlay (`F1` or pause-menu card)** — The mod adds 15+ new controls (`V`/`U`/`N`, `1–6`/`0`, `Hold E`, `B`, `Tab`, `F`, `Ctrl`, `F5`/`F9`/`F10`, `T`) that don't appear in stock Options → Controls; an optional OpenGL overlay card saves players from alt-tabbing to `PLAYER_GUIDE.md`. — **S**
- **Live `[Post]` on/off comparison hotkey in `c47gfx`** — A quick toggle (e.g. `Ctrl+F2`) lets players flip OpenGL post-processing on/off mid-mission to compare against the original 2000 look and tune `Bloom`/`AmbientOcclusion`/`ColorGrade` without restarting. — **S**
- **Preserve user `.ini` tweaks on installer re-run** — When a player re-runs the installer to toggle one feature, merge or keep their existing `scripts\c47menu.ini` / `c47gfx.ini` / `c47turn.ini` / `c47hud.ini` edits (e.g. custom keybinds or `[Post]` strengths) instead of resetting them to defaults. — **S**
- **Installer presets & optional *Hitman: Contracts* folder picker in `c47rr_gui.py`** — Add one-click preset buttons ("Bug Fixes Only", "Recommended Remaster", "All On") and a *Contracts* folder browse row so players with custom installs never need `--contracts` on the CLI. — **S**
- **Subtle UI audio feedback for mod actions** — Play a quiet stock UI click/chime on `F5` checkpoint save, `V`/`U`/`N` camera mode changes, and cheat activation so mod features feel native to the 2000 engine rather than silent overlays. — **S**
- **Minimal HUD / Photo Mode toggle** — A hotkey to hide the HUD (`IngameDisplay`) while keeping the Unlocked orbit camera active, great for Nexus screenshots and immersive replays with `[Post]` shaders enabled. — **M**

## Gameplay & Level Restorations
- **Reclaimable confiscated weapons after patdowns** — Instead of confiscated weapons disappearing permanently into a frisking guard's pocket, have the guard drop them when eliminated/knocked out (or stash them in a nearby locker/table) like modern *Hitman*. — **M**
- **Campaign-wide patdown checkpoints** — Extend `rr_patdown.py` beyond `C1_4`'s brothel door to other guarded VIP/restricted doors (`C1_2` Wang Fou entrance, `C3_1` hotel security, `C2_1` club door) using the unused Chinese/European `Frisk` voice lines so the fibre wire's concealability shines across the whole campaign. — **M**
- **Rolling auto-checkpoints on mission milestones** — Save an automatic checkpoint in a separate slot whenever a major objective completes (target eliminated, safe code obtained, bomb disarmed) as a stepping stone to Easy-mode autosaves in `SPEC_DIFFICULTY_AND_PROGRESSION.md`. — **M**

## Tooling & Reliability (game-free Python, Antigravity lane)
- **Static pre-ship packaging & wiring checker (`tools/check_packaging.py`)** — Fast game-free script that verifies every `rr_*.py` imported by `build_mod.py` is in `package_nexus.py`, every `on("...")` switch in `build_mod.py` exists in `features.ini`, and `c47rr_install.py` backs up every base file `build_mod.py` reads. Catches installer/packaging regressions in <1 s without using game test slots. — **S**
- **Difficulty-synced mission-start banner** — When `DifficultyFromProfile=1`, flash a brief one-line reminder at mission start (`Normal: 5 saves, 3 respawns` / `Professional: no saves, no respawns`) so players immediately see which ruleset is active. — **S**
- **Steam first-launch `Hitman.cfg` notice in installer** — On a fresh Steam install where `Hitman.cfg` hasn't been created yet, print a clear note in the installer log telling the player to launch once via Steam and re-run if they want the 16-channel sound boost applied. — **S**
- **Save / Checkpoint quick-load prompt on the Mission Failed screen (`death.rs`)** — While `WaitAfterDeath=1` holds the camera on 47, if a mission save or `F5` checkpoint exists, change the prompt to `"Mission failed — F6: Load Save | F9: Checkpoint | Enter: Continue"` so players can reload directly without visiting the failed laptop first. — **S**
- **Re-frisk on street re-entry & weapon stash table (`rr_patdown.py`)** — If 47 unlocks a frisked door clean, steps back outside to pick up a stashed rifle, and walks back in, have the door guard re-frisk when 47 returns from outside with a visible/carried firearm, and place confiscated guns in an adjacent guard room/table so stealthy players can recover them inside. — **M**
- **Automatic `Hitman.cfg` legacy-bind conflict cleaner** — Detect stock `Hitman.cfg` collisions (`TurnLeft`/`TurnRight` on `1`/`2` vs quick-slots, `SelectBinocular` on `5`, `ShowLaptop` + `ToggleMouseControl` both on `F1`) during install and offer a clean one-click fix backed up alongside `NumBuffers`. — **S**
- **Briefing voiceover pause / replay key on the laptop** — Let `Space` pause/replay Diana's briefing audio on the laptop's Briefing page so players studying the map or shop don't miss spoken clues. — **S**
- **Game-free `.sdl` patch linter (`tools/check_sdl_patches.py`)** — Static Python checker for all `rr_*.py` script patchers verifying GSC one-pass function order, balanced `RR_SubOwner` / `Dialog.RemoveText()` guards, no inline arithmetic in native calls (`Com.SetSceneFloat("x", a + b)`), and no short-circuit `&&` assumptions. — **S**
