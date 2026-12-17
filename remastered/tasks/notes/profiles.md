# Player profiles (feature `profiles`, default off) - built and compile-checked 2026-12-02, NOT run in the game

The engine side, from the research note re-profiles.md (branch re-objectives) and checked further this session:
- **C47 already has profiles.** They are stored in `Hitman.sav` in the game folder, encrypted, so the plugin cannot
  read it from disk.
- **The profile list is the laptop state `StateLoadGame`** (vtable 0x0feb7b94). Its commands (handler 0xfd3c710):
  - 0x2711 OK → vfunc 0xbc = 0xfd3c870. This sets the global-store string `strCurrentProfile` and the int
    `lCurrentProfile`, then switches to StateSelectLevel.
  - 0x2713 New → StateNewGame, the stock name box.
  - 0x2714 Delete → the stock "Confirm" box (yes 0x2715 / no 0x2716).
  - 0x2715 → vfunc 0xc8 = 0xfd3c9e0 deletes the selected profile (name pointer at +0xda).
- **Store calls.** The global store is ZSysInterface+0x59 → vfunc 0x2c.
  - 0xc4(name, 0) = the value exists
  - 0xb0(name, 2) = char*
  - 0x44(name, value, 0xd) = set a string (as lappage.rs uses it)

## What the plugin does (`plugins/c47menu/src/profiles.rs`)

**Profile key.** The engine's profile name, turned into a folder name:
- Letters, digits, `-` and `_` are kept; any other character becomes `_`.
- At most 32 characters.
- If the name had to change, `~` plus 4 hex digits of the name's FNV-1a hash is appended. So "RR Test 1" becomes
  `RR_Test_1~xxxx`, while "Agent47" stays `Agent47`.

**Picker at game start** (`PickAtStart=1`):
- The first time the store exists in a session (frame by frame, during the intros), it writes
  `sStateOverride = ListState` (default `StateLoadGame`).
- The main menu's laptop start (0xfd2dcb0) switches to that state and deletes the value, so the stock profile list
  opens first.
- From there the player picks one (OK), creates one (New, then the stock name box) or deletes one (Delete, then the
  stock Confirm box). That covers create / pick / delete, with the game's own confirmation.
- Esc goes to the normal main menu.

**Current profile.** Every 30 frames the game thread reads `strCurrentProfile`. When it changes, that profile
becomes current:
- `C47Saves\<key>\` is created.
- `profile.ini` gets `Name=`.
- `C47Saves\profiles.ini` gets `[Last] Key=`.

**Migration.** On the very first pick (no `C47Saves\profiles.ini` yet), the flat old saves `C47Saves\m*.*` are MOVED
into that profile's folder, never copied.

**Delete.** The stock confirmed delete is wrapped (slot 0xfeb7c5c, checked to still hold 0xfd3c9e0). After the stock
delete, the profile's folder is renamed `<key>.deleted` (`-1`, `-2`, … if that name is taken). Nothing is ever
removed.

**Mission records** (rating.rs `rt_screen_begin`, stats frozen; `pf_mission_done(tag, time, rating)`):
- `times.ini` `[<tag>]`: `BestMs_<diff>` (when beaten), `BestRating_<diff>` (lower index = better), `Runs_<diff>`.
  The difficulty comes from saves.rs (`c47menu_sv_state` bits 12-15).
- Time trophy: `c47menu.ini [ProfileTrophies] <tag>_<diff>` or `<tag>` = gold,silver,bronze in seconds; the best
  tier is kept in `trophies.ini [<tag>] Tier_<diff>` (1 Gold, 2 Silver, 3 Bronze).
- The tables come from `tools/profile_trophies.py`. They are first guesses, untimed, for the owner to tune after
  timing runs.

**Rating screen** (rt_panel → `pf_panel`). Two lines under the stats:
- "Profile: X   Best: m:ss  NEW RECORD"
- "Time trophy: Gold   (Gold under m:ss)", coloured by tier. When below gold, it names the next tier's limit.

**Flags for challenges / achievements.** `pf_flag(name)` / `pf_has_flag(name)` write `flags.ini [Flags] <name>=1` in
the current profile. Nothing awards them yet; the challenge code will.

**Test exports:**
- `c47menu_profile(out)`: picks | deletes << 8 | migrated files << 16 | profiles on << 30 | list asked << 31; `out`
  receives the key.
- `c47menu_profile_pick(name)`
- `c47menu_profile_last(0 / 1)`

## Data layout
```
<game>\C47Saves\
  profiles.ini              [Last] Key=<key>
  <key>\
    profile.ini             [Profile] Name=<engine profile name>
    m<level>_<NN>.sav/.bmp  the discrete saves - once saves.rs calls pf_append_dir (below)
    times.ini               [C1_2] BestMs_1=312450  BestRating_1=0  Runs_1=3
    trophies.ini            [C1_2] Tier_1=2
    flags.ini               [Flags] <challenge or achievement>=1
  <key>.deleted[-n]\        a deleted profile's data (kept)
```

## Not done here: needs other sessions or the game

- **Done on branch `saves-profiles` (saves.md 2026-12-02 evening).** For per-profile saves, sv_path needs one line, right after the loop
  that appends "C47Saves":
  ```rust
  k = pf_append_dir(out, k, mk);     // profiles.rs: C47Saves\<profile key> (unchanged when profiles are off)
  ```
  The existing `if mk` mkdir then creates the profile folder; pf_append_dir has already created its parent. Without
  that line, saves stay global and everything else works per profile.
- **Clean runs.** A time is recorded on every good end, including runs that loaded a save mid-mission. Whether loads
  should disqualify a best time is an owner decision. The saves session's load count could feed it.
- **The cheat name "Kim Bo Kastekniv"** (all levels unlocked) is not treated specially. Proposal: such a profile
  never earns trophies.
- **Pad-only "New".** The name box needs a keyboard.
- **Leaderboard page.** The local comparison across profiles is not built: read every `C47Saves\*\times.ini`.
- **main is behind nonlethal.** main has nonlethal's earlier merge only (its build_mod has no [Takedowns] line, and
  features.ini still says "plugin side to come"); nonlethal 2614ab4 still needs merging.

## Tests to run (game slots; RUN_ALONE)
- `python tools/tests/run_all.py profiles` (new, `tools/tests/test_profiles.py`):
  - module on
  - a pick creates `C47Saves\<key>\profile.ini` + profiles.ini [Last]
  - a C1_2 good end gives a record + Gold (thresholds forced in its own ini)
  - times.ini / trophies.ini written
  - screenshot `test-results/profiles_screen.png` (look: the two profile lines under the stats, not overlapping the
    "Press Enter" line)
  - cleans its folder
  - `--stock` must FAIL
- To write: `test_profiles_menu` (PickAtStart=1):
  - boot to the main menu → the profile list (StateLoadGame) is the shown state, export bit 31 set
  - New with a typed name → bit 0 count 1, folder exists
  - Delete + Confirm → the folder becomes `<key>.deleted`
  - restart: the list again, the last profile preselected by the game
- Migration: put two dummy `m00000000_01.sav/.bmp` files in `C47Saves\` of a TEST copy with no profiles.ini, pick a
  profile → both moved (export bits 16+ = 2).
- Regression for the touched files: `rating_screen rating_saves laptop_page` (rating.rs: two calls, overlay.rs
  frame line, lib.rs init order).
- Build check: `python tools/build_mod.py` writes [Profiles] Enabled=0 and the [ProfileTrophies] table into
  c47menu.ini.
