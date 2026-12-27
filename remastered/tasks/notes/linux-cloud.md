# C47 tests in a Claude cloud session: options and plan (2026-12-23)

Goal (owner, 12-23): the game running in a Linux sandbox, so tests run in parallel and aren't tied to this PC's
desktop. Ultimately in Claude cloud sessions. This builds on `tasks/notes/linux-wine.md` (Wine lanes in WSL).
**Nothing here has run yet**: WSL isn't installed on the PC. Numbers marked *est.* are estimates.

## The constraints
- A cloud session runs on Anthropic's servers, starts from a **GitHub clone**, and runs an environment **setup
  script** (as root, before the session) with configurable network access and environment variables (secrets).
- This local repo has no remote and must never get one (AGENTS.md rule 4).
  **But our code is already on GitHub:** `tools/backup_to_fork.py` mirrors an allowlist (tools/, plugins/ source,
  tasks/*.md, mod/features.ini, README) to the fork `ArchDome/c47edit`, branch `remastered-restored`, folder
  `remastered/`. A fork of a public repo is public, so that code is public already. A cloud session can clone that
  fork without giving this repo a remote. It has no game data and no built .asi files (rule 2 and the allowlist).
- Game data must not leave the PC without the owner's explicit OK. Every cloud option below uploads game data
  somewhere: that is the owner's decision, not ours.

## What a test run needs (measured 2026-12-23 on main's TEST install)
| Piece | Size | Where it comes from |
|---|---|---|
| Built TEST install, test-only (no Music, intro video, Setup/uninstaller/3dfx files, test leftovers) | **~350 MB** (levels are already zip-compressed: ~300 MB *est.* as .tar.zst) | `build/Hitman Codename 47 TEST` after `build_mod.py` |
| ...the full TEST install | 527 MB (the folder is 1.3 GB with leftover per-test level copies and profiles, which aren't needed) | |
| Rebuilding the install in the cloud instead (for level-script changes) | GOG FRESH 327 MB + `mod/handmade` 190 MB + `mod/assets` (textures 1.8 GB) | clean install + mod inputs: all game data |
| Plugins (.asi) | <1 MB | built in the cloud from source (rustup + i686-pc-windows-gnu), or shipped in the bundle |
| Windows CPython + numpy, Pillow, pefile | ~150 MB | python.org embeddable + pip wheels (cloud has internet; not game data) |

Recommended bundle: the **test-only built install (~350 MB)**, rebuilt on the PC by each ship. Tests of plugin changes
build the .asi files in the cloud. Tests of level-script changes need a fresh bundle from the PC (or the 2.3 GB of
build inputs, which isn't worth it at first).

## What the setup script installs (Ubuntu 24.04 image)
`dpkg --add-architecture i386; apt-get install wine wine32 wine64 xvfb xauth mesa-utils libgl1-mesa-dri:i386
imagemagick zstd`. Ubuntu's own `wine` 9.0 comes from the Ubuntu archive, which the default network allowlist should
include (to check). WineHQ's dl.winehq.org may not be on it. Then: `wineboot -i` into `/opt/c47/prefix`
(~30 s, once), Windows Python into the prefix, `pip download` numpy/Pillow/pefile win_amd64 wheels, rustup +
`i686-pc-windows-gnu` (only if plugins are built there), then fetch and unpack the game bundle (below). Then
`tools/linux/lane_run.sh` runs as in WSL. *Est.* 3-5 min per new environment, mostly apt + bundle download.

## Likely speed (llvmpipe, no GPU) *est.*
The PC runs C1_4 in lockstep at ~600 fps on the RTX. This is an 800x600, year-2000 low-poly scene: llvmpipe on 2-4
cores should manage ~100-250 fps. So a 30 s smoke (~965 frames) takes ~5-10 s of frames plus ~10 s of Wine and level
start-up. A typical behaviour test (4-9 s on the PC) would take ~10-25 s, 1.5-3x slower per test. The gain is in
parallel runs: one lane per session or per container, no slot limit, menu tests no longer run alone.
**The WSL llvmpipe run (`bootstrap.ps1`, CPU mode) measures the same renderer**, so it will replace these guesses.

## Options for getting the game data there
| # | Option | Game data goes to | Owner needs to | Notes |
|---|---|---|---|---|
| A | Code from the existing public fork + an **encrypted bundle in a second private GitHub repo** (chunks <100 MB, or a release asset). Key in the cloud environment's secret env var | GitHub (encrypted) + Anthropic's container (decrypted, temporary) | OK the upload; create the private repo; give the Claude GitHub app access to it; put the key in the environment config | No new services. The cloud's GitHub access can already reach it |
| B | Code from the fork + the bundle on **owner-controlled storage** (own server/NAS over HTTPS with a token, or a private bucket: R2/B2/S3 signed URL) | that storage + Anthropic's container | OK the upload; run or rent the storage; add its host to the environment's network allowlist; token as a secret | More moving parts; the host must be allowlisted |
| C | **Owner's own Linux machine / VPS** running the same Wine lanes (a Docker image of tools/linux), driven by `run_all` like the laptop (`remote.py`) | the owner's own box only | provide the box (or keep the WSL lanes on this PC) | Not a Claude cloud session. But no data leaves the owner's hands, and any number of lanes is just hardware |
| D | Cloud fetches the game itself from GOG (lgogdownloader) and builds there | GOG -> container | put GOG credentials in the cloud: **no** | Credentials in a third-party sandbox; not recommended |
| E | Make this local repo's history public / give it a remote | - | - | **Ruled out** by AGENTS.md rule 4 |

## Recommendation
1. **Now (no upload):** prove Wine in WSL with `tools/linux/bootstrap.ps1` once WSL is installed. It answers whether
   the game, the plugins, the debugger API and screenshots work under Wine, and how fast llvmpipe is. The cloud
   uses the same stack, so the answers carry over.
2. **Then a game-free cloud probe (no game data, no owner upload decision):** a cloud session from the fork runs the
   setup script and a tiny Win32 check under Wine: start a 32-bit exe suspended, read/write its memory, a debug event
   loop, a hardware breakpoint. This answers the one unknown the PC can't: **does the cloud sandbox allow ptrace**,
   which Wine's debugger and thread-context calls need. If it doesn't, cloud lanes are a no-go and option C wins.
3. **If both pass: option A**, with the owner's OK: an encrypted ~300 MB bundle in a private repo, refreshed by
   `ship.py`. It's the smallest change and keeps everything inside GitHub + Anthropic. If the owner won't put game
   data on third-party servers at all, **option C** (own Linux box) gives the same parallel lanes with nothing uploaded.

## What headless.py assumes about Windows (changes a Linux runner needs)
The runner runs the harness as **Windows Python inside Wine**, so all ctypes Win32 calls stay. Needed / to check:
| Assumption | Where | Linux lane |
|---|---|---|
| Hidden desktop "C47Tests" (CreateDesktop/SetThreadDesktop) | `test_desktop()` | `C47_DESKTOP=0`: each lane's own Xvfb is the hidden screen. **Done** (lane_run.sh) |
| Screenshots by glReadPixels only on the hidden desktop, else PrintWindow (black for GL under Wine, *expected*) | `_patch_render`, `_shot` | **Done:** new `C47_GL_SHOT=1` switch (default off, Windows unchanged) uses the in-game glReadPixels without a desktop |
| Machine-wide slots = named mutexes `Local\C47HeadlessPlace%d` | `_Slots` | per Wine prefix (own wineserver) = per lane; `C47_SLOTS=1`. Cross-lane limits belong to the dispatcher. **Done** |
| `J:/GameDev/C47/...` defaults for the slot dashboard and ship.lock | headless.py 387, 442 | env overrides in lane_run.sh (**done**); in the cloud the J: paths just don't exist (harmless) |
| Export RVAs read from `C:\Windows\SysWOW64\*.dll` on disk (kernel32, user32, ntdll, opengl32) | headless.py 619, 930, 1239, 1276, 1288, 1472; inject.py 114 | Wine 7+ puts real PE builtins in the prefix's syswow64, the same files the game loads. **To verify** (if Wine left "fake" DLLs there, read the export from the loaded module in memory instead) |
| `Wow64Get/SetThreadContext` from 64-bit Python on the 32-bit game | inject / lockstep / watch | Wine implements them. **To verify**; fallback = 32-bit Windows Python (a new download) |
| Debug API + DR0-7 hardware breakpoints (`crash=`, `crash_bp`, `watch`) | watch.py | Wine implements them through ptrace. **To verify** in WSL, and in the cloud sandbox (ptrace allowed?) |
| Job object kill-on-close | `_JOB` | Wine supports job objects. **To verify**; fallback `lane_stop.sh` (`wineserver -k` ends only that lane's prefix) |
| `tasklist` to find stray games | mem.py 12, run_all.py 247 | Wine ships a tasklist.exe; or skip it under a lane env var |
| `git` for the run ledger's commit id | run_all.py 106 | no git.exe in Wine, so OSError gives "?" (already handled); the dispatcher passes the commit in |
| Menu cursor scale from the system DPI | `MENU_SCALE` | Wine reports 96 dpi (0.4); `menu_point` measures it anyway |
| Wall-clock timing tests (RUN_ALONE "timing") | many tests | still sensitive to CPU sharing: give each lane pinned cores (`taskset`) or run those one per container |
| Process priority (`C47_LOW_PRIO`, SetPriorityClass) | headless.py 71 | `nice -n 19` in lane_run.sh |
| Run dispatch (`run_all.Dispatch` uses this PC + laptop slots) | run_all.py, remote.py | a new target "linux lane": sync the bundle, `wsl.exe ... lane_run.sh N tests/x.py`, parse the result. ~1-2 days |

## Downloads
Owner 12-23: any download from official sources is OK (check signatures). Pre-fetched and verified on J:\WSL\downloads:
the Ubuntu 24.04.5 WSL image (Canonical, gpg-signed SHA256SUMS) and the WSL 3.0.5 MSI (Microsoft, Authenticode).
Earlier list, for the record:
Already approved 12-22, nothing new: the WSL package (C:, the owner's install), Ubuntu 24.04 (~350 MB, J:), WineHQ
stable + i386 libs (~400 MB), xvfb / mesa / xdotool / imagemagick (~150 MB), all inside the VHDX on J:. The Python
download was dropped (the PC's Python 3.15 is copied). The cloud probe (step 2) downloads only inside Anthropic's
container (Ubuntu packages, python.org, PyPI wheels), not on this PC, and holds no game data.
