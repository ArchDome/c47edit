# Linux test lanes (WSL2 + Wine): proof of concept

Findings and status: `tasks/notes/linux-wine.md`. Nothing here changes the Windows harness. The lanes use
headless.py's existing env switches.

**One command** once WSL is installed (steps 2-4 below + lane 1 + smoke tests + the real-loader game run, logged to
`J:\WSL\logs`, evidence copied to the checkout's untracked `tools/test-results/linux-wine/`):
`powershell -ExecutionPolicy Bypass -File tools\linux\bootstrap.ps1 [-Checkout J:\GameDev\C47] [-Gpu] [-Until smoke]`

One-time setup by hand (Windows side, needs the owner at the PC: UAC prompt + a reboot):
1. `powershell -ExecutionPolicy Bypass -File tools\linux\install_wsl.ps1` (asks for admin; installs the pre-downloaded,
   signature-checked WSL MSI + Virtual Machine Platform), then reboot. Or elevated `wsl --install --no-distribution`.
2. Copy `tools/linux/wslconfig.txt` to `%USERPROFILE%\.wslconfig`.
3. `wsl --install Ubuntu-24.04 --name C47-Ubuntu --location J:\WSL\c47-ubuntu` (create the Linux user when asked).
4. `wsl -d C47-Ubuntu -u root bash /mnt/j/GameDev/C47-wt/linux-wine/tools/linux/setup_ubuntu.sh`

Per lane (inside `wsl -d C47-Ubuntu`):
- `bash tools/linux/lane_setup.sh 1 [checkout]`: Wine prefix + copies of the checkout's tools, plugins and TEST install.
- `bash tools/linux/lane_game.sh 1 [--gpu] C1_4 40`: the game with the mod's own loader, like a Proton player. Takes a screenshot.
- `bash tools/linux/lane_run.sh 1 [--gpu] re/smoke.py C1_4 --lock --secs 30`: any harness script in the lane.
- `bash tools/linux/lane_stop.sh 1`

Rules: lanes copy a checkout's `build/Hitman Codename 47 TEST`, never the owner's PLAYTEST copy or `playtests/`.
Lanes have no audio driver (silent). Everything stays in the WSL VHDX on J:.
