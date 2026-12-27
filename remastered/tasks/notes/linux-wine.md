# Linux / Wine lanes: IT WORKS (2026-12-24)

WSL is installed (3.0.5, after the 00:22 reboot). The game + the 4 plugins run under Wine 11.0 with **software rendering
(llvmpipe)**: no GPU, no desktop. RUN_ALONE tests run next to each other, one per lane.

**60-test sample** (40 RUN_ALONE + 20 others, random, all 5-60 s and last result PASS on Windows; list in
`tools/test-results/linux-wine/sample60.txt`), 4 lanes in WSL capped at 4 CPUs / 8 GB:
| Run | Passed | Test time | Wall |
|---|---|---|---|
| batch 1, files missing in the lanes | 36 / 60 | 1614 s | 422 s |
| batch 2, same file list as the laptop (remote.py) | **49 / 60** | 2384 s | 624 s |
The same 60 take about 1440 s on the PC one after another (median of recorded passes), so a lane is ~1.65x slower per test.

The 11 failures of batch 2:
- `test_gun_choice`, `test_strafe_pose`: `import calendar` fails, Wine's C runtime has no %OB. Worked around in lane_setup.sh.
- `test_post_bloom` (no golden pictures in the lane; already PC-only in remote.LOCAL_ONLY), `test_msaa_text` (frames too slow
  in software), `test_dpi_aware` (Windows DPI feature): keep on the PC.
- `test_saves_scene` (passed in batch 1), `test_saves_ammo`: the game dies right after a save, read error 5. The laptop lane
  has the same symptom (tasks/notes/test-throughput.md, read error 299). **Not explained yet.**
- `test_wheel_items`, `test_recoil`, `test_camera_keys`, `test_menu_overlap`: not explained yet.

**Batch 3** (7 of the 11 again, only 2 lanes busy): `test_gun_choice` passes now (so 50 / 60). `test_strafe_pose` needs the
Contracts install (PC only). `test_recoil`, `test_camera_keys`, `test_wheel_items`, `test_saves_ammo`, `test_saves_scene` fail again
with half the load, so these are repeatable Linux differences, not load flakes. Next: fix those 5 + `test_menu_overlap`.
In batch 2, 33 of the 40 RUN_ALONE tests passed with three other games running next to them.

**Update 02:00, the six leftovers, also run on Windows (current main):**
- `test_recoil`, `test_camera_keys` FAIL on Windows too: regressions or stale tests on main, not Linux. Recoil: PageDown x3 after
  giveall now ends on the syringe, not the Silverballer (a3-syringe is the likely cause, unproven). Camera: classic far is 42 cm
  sideways, the limit is 0.08 * 422 + 5 = 39 cm, so it misses narrowly.
- `test_wheel_items`: passes with 2 lanes busy (LP_NUM_THREADS=2), fails with 4. Wall-clock timing; flaky on Windows before too.
- `test_menu_overlap`: labels a little too wide. No Arial in the prefix; fonts-liberation halves the failing rows.
- `test_saves_scene`, `test_saves_ammo`: the game dies around the save / load, 8 of 8 with 4 lanes busy: c0000005 at eip 0x29,
  stack refs inside IsBadReadPtr. +seh tracing hides it. On branch a3-wine-saves.

**Fixed on the way:** 32-bit libGL / libEGL were missing (SelectPixelFormat failed); `wineserver -w` hung lane_setup;
Wine has no Wow64SuspendThread (re/thread_sampler.py falls back to SuspendThread); dsound=n,b so the install's loader wins;
J:\\GameDev\\C47 exists in every lane; `tools/linux/lane_batch.sh` runs a list over N lanes.
**Seen once, not reproduced:** smoke.py C1_4 with plugins exited 1 with no result line (first run after the libGL install).
Don't edit a lane script while it runs (bash reads it as it goes), and start batches with stdin from /dev/null.

---
(older notes, from before WSL was installed)

## In daily use (12-24)
- `run_all.py` uses the four lanes by itself when 8 or more of its tests are in `tools/tests/LINUX_OK.txt` (353 tests that passed there
  once). `C47_LINUX="1 2"` picks lanes, `C47_LINUX=0` turns them off. A lane failure never counts: the test runs again on Windows
  and that result is used; the lane's output is in `test-results/failed/linux_<test>.txt`.
- First whole suite on the lanes alone: 394 of 461 jobs passed in about 2 h; 62 files failed there, mostly focus / alt-tab, death camera,
  SWAT, post effects. A pass there is good proof for logic, weak proof for pictures and timing (software rendering).
- Trap: `wsl.exe -- bash -c '... $1'` lets a Linux shell expand `$1` first. `lanes.py` uses `--exec`. Without it every call ran empty.
- WSL holds about 7.5 GB while the lanes run. `run_all.py` waits when the PC has under 4 GB free.

# Linux / Wine: C47 + the mod under Wine, and a Linux test lane (2026-12-22) - blocked: WSL not installed

**2026-12-23 19:45: BLOCKED. WSL is still not installed.** The PC rebooted at 19:37, but `wsl --version` still
says "not installed". There's no `C:\Program Files\WSL`, no WSL app package, and no vmcompute/WslService service.
**Next step:** the owner runs `wsl --install --no-distribution` once at the PC (UAC prompt), and reboots if it asks. Then
`tools/linux/README.md` from step 2 on (no admin needed). Asked the coordinator 19:45. The coordinator says the
install waits until after midnight (a reboot tonight would cut the merge-night test runs).

### Hand-over: exact next steps (for whoever picks this up)
**Pre-downloaded 2026-12-23 (owner: any official download OK), all verified:** `J:\WSL\downloads\ubuntu\ubuntu-24.04.5-wsl-amd64.wsl`
(389 MB, Canonical; SHA-256 OK against SHA256SUMS, whose gpg signature is good from the Ubuntu CD Image signing key
843938DF228D22F7B3742BC0D94AA3F0EFE21092), and `J:\WSL\downloads\wsl-msi\wsl.3.0.5.0.x64.msi` (368 MB, github.com/microsoft/WSL
release 3.0.5; SHA-256 = the release's published digest; Authenticode Valid, CN=Microsoft Corporation). bootstrap.ps1
imports the Ubuntu image with `wsl --import`, so step 3 downloads nothing. Wine and the other packages come from apt
inside the distro (WineHQ key fingerprint checked by setup_ubuntu.sh).
**Short version (12-23 20:00):** after step 1 below, everything else is one command, re-runnable, and it continues where
it stopped: `powershell -ExecutionPolicy Bypass -File J:\GameDev\C47-wt\linux-wine\tools\linux\bootstrap.ps1 -Gpu`
(log in `J:\WSL\logs`). Checked so far: it parses and stops cleanly at "WSL is not installed". The cloud plan and the
list of headless.py's Windows assumptions are in `tasks/notes/linux-cloud.md`. The steps by hand:
The scripts are on branch `linux-wine` (worktree `J:\GameDev\C47-wt\linux-wine`, not merged into main). Paths below use
that worktree. If it was merged or removed, use `/mnt/j/GameDev/C47` instead.
1. **Owner, at the PC (one UAC prompt):** `powershell -ExecutionPolicy Bypass -File J:\GameDev\C47-wt\linux-wine\tools\linux\install_wsl.ps1`,
   then reboot. It installs the pre-downloaded WSL 3.0.5 MSI (re-checked: SHA-256 + Microsoft signature) and turns on
   Virtual Machine Platform. (Or `wsl --install --no-distribution`, which downloads it again.) Check: `wsl --version`.
2. PowerShell: `Copy-Item J:\GameDev\C47-wt\linux-wine\tools\linux\wslconfig.txt $env:USERPROFILE\.wslconfig`
   (approved small C: file), then `wsl --shutdown`.
3. `wsl --install Ubuntu-24.04 --name C47-Ubuntu --location J:\WSL\c47-ubuntu` (approved download, ~350 MB). Create
   any user when asked. If `--name` is refused, leave it out: the distro is then `Ubuntu-24.04`, so use that in `-d`.
4. `wsl -d C47-Ubuntu -u root bash /mnt/j/GameDev/C47-wt/linux-wine/tools/linux/setup_ubuntu.sh` (approved: Wine +
   xvfb + mesa, ~550 MB, into the VHDX on J:). Stops if WineHQ's key fingerprint doesn't match.
5. `wsl -d C47-Ubuntu bash /mnt/j/GameDev/C47-wt/linux-wine/tools/linux/lane_setup.sh 1 /mnt/j/GameDev/C47`
   copies main's TEST install (~1 GB), tools, plugins, and the PC's Python 3.15. `python.exe` must be reachable through
   WSL interop. If it isn't, set `C47_WINPY=/mnt/c/.../pythoncore-3.15-64` (no name in committed files).
6. **The game with the mod, like a Proton player:** `bash .../tools/linux/lane_game.sh 1 C1_4 40`, then again with `--gpu`.
   Evidence = `~/c47/lane1/out/game_C1_4_*.png` + `.log` (the log's loaddll lines show whether dsound.dll loaded native
   and which .asi plugins loaded). Copy the PNGs to `tools/test-results/linux-wine/` (untracked: game imagery stays out of
   git and the GitHub backup) and describe them here.
7. **One harness smoke test, one game at a time:** `bash .../tools/linux/lane_run.sh 1 re/smoke.py C1_4 --lock --secs 30`,
   then with `--gpu`. Record the wall times and the frames/s smoke prints, next to the Windows time for the same
   command (`python tools/re/smoke.py C1_4 --lock --secs 30` on the PC, when a slot is free).
8. If 7 works: `lane_run.sh 1 tests/test_first_launch.py 1` (a RUN_ALONE test). Then two lanes at once (set up lane 2,
   run a menu test in each) to prove that menu tests stop needing to run alone.
9. Write the results here: what works, what doesn't, lane cost (RAM: `free -m` during a run; CPU: `top`), go / no-go.
Likely first failures and where to look: Python can't start under Wine (try `wine ~/c47/winpython/python.exe -c
"print(1)"`); `Wow64GetThreadContext` errors in headless.py (needs a 32-bit Python = new download, ask first); black
screenshots (check `glxinfo -B` in lane_run's first lines; shot() uses glReadPixels, not PrintWindow); job objects
(`AssignProcessToJobObject` false: the game outlives Python, so `lane_stop.sh 1` cleans up).

Status (2026-12-23): **owner approved** the downloads below ("yes approved, reboot after 042 ships", relayed by the
coordinator 12-22). Scripts are ready in `tools/linux/` (README there). Waiting for the coordinator's go after 042 ships
for the admin steps (`wsl --install`, Virtual Machine Platform, reboot), which need the owner at the PC.
Not yet proven: nothing here has run under Wine yet. Sections marked *(expected)* are reasoning from the code, not tests.

Change to the approved list: **no Python download.** headless.py needs numpy, PIL and pefile, and the embeddable zip
has no packages, so it would have needed pip downloads too. `lane_setup.sh` instead copies the PC's own Windows
Python 3.15 (the version the Windows harness runs, with those packages already in it) into the WSL VHDX, slimmed to
what the harness imports. If 64-bit Python can't debug the 32-bit game under Wine (`Wow64GetThreadContext`), a win32
Python plus 32-bit numpy/Pillow would be a NEW download to ask about.

## Why
217 of 420 tests are `RUN_ALONE` and take all 4 PC game slots. Their stated reasons (grep of `RUN_ALONE = True`
comments) fall into three groups:
1. **Menu / cursor / activation** ("real menu route", "menu clicks"): every game shares one window-station-wide
   namespace: the window class "ZSystemClass  0", global atoms, `RegisterWindowMessageA`, `FindWindowA`, the
   foreground/active window. HEADLESS.md documents games starting each other's levels.
2. **Wall-clock plugin timing** (poll / grab / FocusGraceMs intervals): CPU contention with other games.
3. **Shared files in the TEST install** (F5 quicksaves into `C47Saves`, `Hitman.sav`).
4. `tests/mutate.py` proof runs (alone so their red/green result is unambiguous).

A Wine **prefix** has its own `wineserver`, so it has its own mutex, atom, window-class, desktop and foreground
namespace. Each prefix on its own X display (Xvfb) is a fully separate "PC". With one copy of the TEST install per
lane, reasons 1 and 3 go away completely; reason 2 shrinks if each lane gets pinned cores.

## What this PC has (survey 2026-12-22)
- **WSL is not installed.** `wsl -l -v` / `--version` / `--status`: "The Windows Subsystem for Linux is not installed".
  Only the inbox `C:\Windows\system32\wsl.exe` stub exists.
- No `vmcompute` service, so the **Virtual Machine Platform feature is most likely off**. (Checking it needs an
  elevated shell; this session isn't elevated.) The hypervisor that is running comes from VBS (`EnableVirtualizationBasedSecurity=1`).
  **Turning VMP on needs admin rights and a REBOOT of this PC.**
- Ryzen 7 7700X (8 cores / 16 threads, firmware virtualization on), 31 GB RAM, RTX 5070 + AMD iGPU.
- Free space: C: 19 GB, J: 184 GB, F: 551 GB.
- Renderer in the TEST install: `DrawDll RenderOpenGL.dll` (OpenGL). `ddraw.dll` = DDrawCompat, `dsound.dll` = ASI
  loader (or c47load when the eax_reverb switch is on), DSOAL in `mod/assets/dsoal/`.

## The harness: what is Windows-only (tools/re/headless.py, mem.py, inject.py, watch.py)
The harness is CPython + ctypes against Win32. Calls in use: process creation suspended, `Read/WriteProcessMemory`,
`VirtualAllocEx/ProtectEx/QueryEx`, `CreateRemoteThread`, the debug API (`WaitForDebugEvent`, `ContinueDebugEvent`,
`DebugActiveProcess`, `Wow64Get/SetThreadContext`, debug registers for `watch`/`crash_bp`), Toolhelp snapshots,
psapi module lists, job objects (kill-on-close), named mutexes (`Local\C47HeadlessPlace%d` slots), `CreateDesktopW` /
`SetThreadDesktop` / `EnumDesktopWindows` (the hidden "C47Tests" desktop), `PostMessageW` input, `PrintWindow`, and
`glReadPixels` inside the game (shot() wraps RenderOpenGL's SwapBuffers import).

**Two ways to run it on Linux:**
- **A. Windows Python inside Wine (recommended).** Run the Windows `python.exe` (embeddable zip) inside the same Wine
  prefix as the game. Every call above is a Win32 call that Wine implements, and the game's own DLLs are native
  32-bit code that runs unchanged. headless.py stays almost as it is. Expected changes:
  - `C47_DESKTOP=0`: the lane's Xvfb is already invisible, and a second Wine desktop opens a new virtual-desktop window.
  - `PrintWindow` on a GL window is likely black under Wine. shot() already reads pixels with glReadPixels in the game, so it's not needed.
  - Look out for: job-object kill-on-close (Wine supports it, untested here), `Wow64GetThreadContext` from 64-bit
    Python (fall back to a 32-bit Python if it fails), and hardware breakpoints for `watch.py` (Wine sets DR0-7
    through ptrace; only `crash_bp` / RE tools use them).
  - DPI: Wine reports 96 dpi, so `MENU_SCALE` is 0.4. The first `menu_point` measures the scale anyway.
- **B. Native Linux driver** (xdotool/XTest input, `/proc/pid/mem`, ptrace). This rewrites most of headless.py, a
  2000-line file with 420 tests built on it. Not worth it.

**Lane layout (A):** one lane = one Xvfb display + one `WINEPREFIX` + one copy of the TEST install (a reflink/hardlink
copy inside the ext4 VHDX, about 1 GB each) + one Windows Python. `run_all.Dispatch` treats a lane like a laptop slot,
the way `tools/remote.py` does: sync the bundle, run one test, return the result.

## The mod under Wine *(expected, to be proven)*
- **ASI loader / c47load as `dsound.dll`:** Wine loads its OWN builtin dsound.dll, not the game folder's copy, unless
  told otherwise. **Without `WINEDLLOVERRIDES="dsound=n,b"` no plugin loads**: no c47menu, c47gfx, c47hud or c47turn.
  This is the #1 player gotcha. Same for DDrawCompat's `ddraw.dll` (`ddraw=n,b`). The game uses OpenGL, so DDrawCompat
  probably isn't needed under Wine and may be better left builtin.
- **DSOAL:** dsoal.dll + OpenAL Soft run as Windows DLLs. OpenAL Soft outputs through Wine's WASAPI/winmm
  (PulseAudio/PipeWire), so EAX reverb should work. Tests are muted anyway.
- **Plugins:** they find APIs by walking the PEB loader list and kernel32's export table. Wine fills in both
  (`PEB_LDR_DATA`, InLoadOrderModuleList), so this should work. Code patches on HitmanDlc/System.dll are in native game
  code and are unaffected. c47gfx's IAT redirects of RenderOpenGL's `SwapBuffers` / gl* imports point into Wine's PE
  opengl32 (a PE DLL since Wine 7), which is fine.
- **c47gfx focus / DPI / borderless:** `SetProcessDpiAwarenessContext` exists in Wine. Borderless and focus gating
  may behave differently under a window manager (Gamescope on Steam Deck).
- **Steam Deck / Proton players:** launch option `WINEDLLOVERRIDES="dsound=n,b" %command%`. Reports from Proton users
  say: the black screen on Deck was fixed with Proton 7.0-6, the game wouldn't start before Proton 5.0-10, and music
  needs `dmusic32.dll` (protontricks). The installer is a PyInstaller .exe; on a Deck it would run through
  `protontricks-launch` or as a non-Steam game. A plain "copy the release folder over the game" path would be simpler for Deck users.

## Plan (needs the owner's OK; after playtest 042 ships)
1. Enable the WSL feature (Virtual Machine Platform). Elevated `wsl --install --no-distribution`, then a **reboot**.
   This is the owner's call, after 042 ships: a reboot ends every running session's games.
2. Install Ubuntu 24.04 with `--location J:\WSL\c47-ubuntu`. `.wslconfig` caps it at `processors=4`, `memory=8GB`,
   `swapFile=J:\WSL\swap.vhdx`, so nothing big lands on C:.
3. Inside it: WineHQ stable (i386 + amd64), xvfb, mesa (llvmpipe + d3d12 for WSLg's GPU), xdotool, imagemagick.
   All under `nice -n 19`.
4. Windows CPython: the PC's own 3.15 install, copied into the VHDX by `lane_setup.sh` (no download).
5. Copy `build/Hitman Codename 47 TEST` into the VHDX (stays on this PC). Never the PLAYTEST copy or `playtests/`.
6. Launch with the mod under `xvfb-run` and WSLg. Take a screenshot (`import -window root` and the in-game glReadPixels shot).
7. One smoke test end to end (`re/smoke.py C1_4 --lock` or test_first_launch). Time it with llvmpipe
   (`LIBGL_ALWAYS_SOFTWARE=1`) vs the GPU (`GALLIUM_DRIVER=d3d12`).

## Downloads it needs (for the owner's OK)
| What | Source | Size (download / on disk) | Lands on |
|---|---|---|---|
| WSL package (incl. WSLg) | Microsoft (`wsl --install --no-distribution`, GitHub/Store MSIX) | ~250 MB / ~600 MB | **C:** (system package, unavoidable) |
| Virtual Machine Platform | Windows optional feature (no download) | - | C: (Windows), **reboot** |
| Ubuntu 24.04 rootfs | Canonical, via `wsl --install Ubuntu-24.04 --location J:\WSL\c47-ubuntu` | ~350 MB / ~1.5 GB | J: |
| WineHQ stable + i386 libs | dl.winehq.org apt repo + Ubuntu archive | ~400 MB / ~1.5 GB | J: (VHDX) |
| xvfb, mesa-utils, libgl1-mesa-dri, xdotool, imagemagick | Ubuntu archive | ~150 MB / ~500 MB | J: (VHDX) |
| ~~Python 3.12 embeddable~~ not needed: the PC's Python 3.15 is copied | - | 0 / ~150 MB | J: (VHDX) |
| TEST-install copies (not a download) | `build/Hitman Codename 47 TEST` | ~1 GB per lane | J: (VHDX) |

## Cost of a Linux lane *(estimate, to be measured)*
- Per lane: ~1 GB disk, ~0.5-1 GB RAM (game + wineserver + Xvfb), ~1 core under llvmpipe for the 640x480 / 800x600
  frames. On the GPU (WSLg d3d12) less CPU, but every lane shares one WSLg compositor.
- Inside WSL on this PC: all lanes share the same 16 threads as the Windows slots. **More lanes don't mean more
  throughput.** The win is that menu tests stop running ALONE, so the 4 Windows slots aren't idle while one menu test runs.
- In the cloud (later, owner's OK first: it uploads game files): Linux containers have no GPU, so llvmpipe; N lanes =
  N containers with no slot limit. A Claude Code cloud session also needs a GitHub repo, and this repo must never get a
  remote (AGENTS.md rule 4). A cloud lane would be a separate container host the owner sets up, not a Claude cloud session.

## Recommendation (preliminary, before any run)
**Go for a proof of concept after 042 ships, if the owner accepts the reboot.** Estimate:
- Proof (game + mod on screen, one smoke test, speed numbers): ~half a day.
- Linux lane backend (`tools/wine_lane.py` + a `run_all.Dispatch` target like remote.py, lane setup script, headless.py
  Wine switches behind an env var so Windows behaviour is unchanged): ~2-3 days.
- Moving RUN_ALONE tests to lanes and re-checking their timing assumptions: ~1-2 days.

Player support (Proton/Deck) is separate and cheap to try: a README section with the launch option, plus one check
that the plugins load under Proton.

Sources (player reports): Steam discussion for app 6900 (Deck black screen, Proton 7.0-6), Habr article 854114
(Proton 5.0-10, dmusic32.dll).
