# Handover to a new account (2026-12-24 00:00)

The owner is moving the project to another Claude account. **The new coordinator runs in the Claude desktop app**,
on the owner's personal Max plan (Opus 5.6 / Fable). **A second account runs in the Claude Code CLI** as a bulk worker.
Everything that matters lives in files on J:, so nothing is lost. Only the old chat histories stay with the old account.

**Start the new coordinator with:**
> You are the coordinator of the C47 mod in J:\GameDev\C47. Read AGENTS.md, then tasks/HANDOVER.md, then do the
> "First hour" list at the end of it.

## 1. What carries over by itself
- **The repo:** J:\GameDev\C47, branch `main`. There is no remote and there must never be one. All branches and
  worktrees are in J:\GameDev\C47-wt\<branch>.
- **The rules:** `AGENTS.md`, the project's rules. Read it first, every session.
- **Memory:** `%USERPROFILE%\.claude\projects\J--GameDev\memory\`. It belongs to the Windows user, so any account's
  Claude Code loads `MEMORY.md` for this folder. It holds the owner's preferences and past decisions, so trust it,
  but check file names before using them.
- **Task files:** `tasks/QUEUE.md` (ready work), `tasks/PROGRESS.md` (log), `tasks/STATUS.md` (owner status),
  `tasks/PLAYTEST NEXT.txt` (eyes list per playtest), `tasks/ROADMAP.md`, `tasks/FIXES.md` (backlog),
  `tasks/notes/<branch>.md` (one notes file per lane), `tasks/REVIEWS.md` (Antigravity's reviews).
- **Test results and builds:** `tools/test-results/`, `build/`, `playtests/`. Don't touch playtests/; reading the
  owner's Feedback folders is fine.

## 2. What does NOT carry over, and what to do about it
- **Chat history of ~50 desktop sessions.** Their work is on branches with notes files; the lane table below says
  where each one stands. Start fresh sessions per lane: "Read AGENTS.md and tasks/notes/<branch>.md, continue".
- **Scheduled routines** (nightly QA, work shift, morning brief, weekly retro). The prompts are in
  `tasks/routines/*.md` (readable copy) and `%USERPROFILE%\.claude\scheduled-tasks\<id>\SKILL.md` (the app's copy).
  If the new account's app doesn't list them, recreate each one from tasks/routines with the schedule in
  `tasks/ROUTINES.md`. The nightly QA takes `tools/test-results/ship.lock`.
- **The project board artifact** (a published page). Republish `tasks/board/index.html` from the new account.
- **The coordinator's side-session notes** sat in the old account's app data. A copy is in
  `tasks/notes/coordinator-1223.md`.

## 3. Who does what
| Who | Where | How to talk to it |
|---|---|---|
| Coordinator (new account) | Claude desktop app, folder J:\GameDev | the owner |
| CLI worker (second account) | `claude` in a terminal, folder J:\GameDev\C47 | `ListAgents` shows it, then `SendMessage` to its name. It replies the same way. Give it numbered job batches (J1, J2, ...) with a "done when" for each; it works in `a3-<job>` branches, one game test at a time |
| Antigravity (Gemini) | its own worktree J:\GameDev\C47-wt\antigravity; brief in `tasks/ANTIGRAVITY.md` | mailbox `J:\GameDev\C47-wt\antigravity\comms\MAILBOX.md`: append "### <date time>  Claude -> Antigravity  [job] ..." entries. It answers with "Antigravity -> Claude". Keep a background watcher armed (below). It never touches game data or J:\GameDev\C47 itself; it reviews code and branches, and writes docs and Python tools that need no game |
| Local Qwen | `J:\AI\tools\lane` | run `nightly_first_look` after every full run (see memory: local-lane-tools) |

Mailbox watcher (bash, run in the background, re-arm after each wake):
```
cd J:/GameDev/C47-wt/antigravity && n=$(grep -c "Antigravity -> Claude" comms/MAILBOX.md); while [ $(grep -c "Antigravity -> Claude" comms/MAILBOX.md) -le $n ]; do sleep 60; done; echo NEW
```

**Suggested split:** the coordinator (Max: Opus 5.6 / Fable) does merges, playtests, design calls and anything the
owner discusses. The CLI account takes long batches: test chains, bug hunts, reviews and research. That burns its
credits steadily without needing much supervision. Only the coordinator runs `ship.py`, `make_playtest.py`, backups
and merges into main.

## 4. How we work (short; details in AGENTS.md)
- Helper lanes: one branch + worktree + `tasks/notes/<branch>.md` each. A lane is merged only with proof: its tests
  pass and its mutate (`python tools/tests/mutate.py <test>`) goes red under sabotage.
- Merge: `git -c user.name=ArchDome -c user.email=ArchDome@users.noreply.github.com merge --no-ff <branch>`, with the
  Co-Authored-By line. Then `python tools/lint_plugins.py --quiet` (Q55 WARN lines are known),
  `python tools/tests/lint_tests.py`, `python tools/build_plugins.py`, `python tools/build_mod.py`. Never commit -a.
  Leave `mod/assets/dsoal/c47load.dll` and `tasks/roadmap-grid.html` uncommitted.
- Tests: `C47_LOW_PRIO=1 python tools/tests/run_all.py <names>`, on the hidden desktop, muted. 4 game slots on the
  PC (`tools/test-results/slots/`). RUN_ALONE tests want all 4. While `ship.lock` exists every other test waits.
  **One game test at a time per session**: memory ran out with ~20 sessions on 12-23.
- Playtest: `python tools/make_playtest.py quick "<title>" [--known-fail a,b] [--note ...]`, after a full suite
  (`python tools/ship.py --full --no-backup`). Read a script's argv handling before running it; never pass --help.
  Write the "FOR PLAYTEST NNN" eyes list in `tasks/PLAYTEST NEXT.txt` first.
- Never kill game processes by image name, only a test pid you started. Never close the owner's game windows.
  Nothing on C: (except memory/scratch). Game data never leaves the PC without the owner's explicit go-ahead.
- Talk to the owner in plain, short sentences. Put any approval question at the end in its own paragraph. Use
  they/them for the owner.

## 5. State at handover (2026-12-23 night)
- **main:** `9c445658` (the save-browser merge) plus the handover commits. Last playtest built: **042** (12-23 12:03). Next: **043**.
- **Full suite on that main:** started 22:47, **cancelled at 00:20 for the account switch** (the owner's call), at 235 of
  520 tests (201 passed, 34 failed on the first try under load, with no re-runs yet). Partial log:
  `tools/test-results/coord_ship_1223n.log`. Its leftover ship.lock and slot files were removed; no game or python
  processes are left. **Run the full suite again before playtest 043:** `python tools/ship.py --full --no-backup`
  (~3.5 h; it holds ship.lock). Fix the install-check order first (below), or that step fails again.
- **Lint:** lint_plugins has only Q55 WARN lines (tick stamps `now | 1`, known). lint_tests: 460 tests, 0 unexplained.

### Merged tonight (all with their proof; notes in tasks/notes/<branch>.md)
| Branch | What it does | Watch for in 043 |
|---|---|---|
| a3-sound | F12 snapshot + 2 s periodic grab off the game thread (73 ms freeze -> 11 ms), whole c47menu.ini in the F12 json, music log events | does the first-person "jitter" from 042 go away? (frame hitches) |
| q62-c3-1-compile | C3_1 barman script compiles again (nested native call); he has AI and talks | barman in C3_1 |
| a3-flake | flake audit follow-ups | - |
| keyhole-nits | one keyhole camera set per frame in first person; no peek start in cutscenes/loads/death | - |
| linux-wine | WSL/Wine lane scripts, `install_wsl.ps1`, `bootstrap.ps1`, cloud plan, C47_GL_SHOT switch (off) | see section 6 |
| jump-charge | hold Left Alt to charge the jump; Alt+letter beep fixed | jump height feel |
| q56-fair-audio | footsteps audible fairly by distance, HRTF switch, watch.py handle fix | guards' footsteps |
| a3-syringe | syringe sedates again; in every mission and laptop shop (one syringe, two doses, refilled per mission) | owner asked for "two syringes": confirm one-with-two-doses is OK |
| a3-laptopkey | I opens the laptop like M (redirect proven; the harness can't open the laptop) | **owner check: press I in a mission** |
| minigun-c14 | armory keeps weapon trace refs (C1_4 minigun tracer, C1_1 flash, blowpipe darts) | minigun still vanishes while firing in C1_4 (open) |
| q60b-take-timing | take_menu_lock test retimed; passes again | - |
| c5-swat (part B) | C5_1 SWAT ID checks by disguise, cut yells, dispatcher radio call | ID checks in the hospital |
| a3-jadecrash | analysis only: Jade Figurine crash (C1_4, giveall) | crash still open |
| a3-keysrow | F2 status row hidden on the keys page with camera mode; fresh install drops F2 | - |
| knife-aim | walk while stabbing; stab aimed by the camera | known limit: no re-aim mid-swing after a start turn |
| test-throughput | laptop as its own RUN_ALONE lane in run_all (16 tests: 2046 s -> 1036 s); save tests stay on the PC | - |
| play-c13 | C1_3 bot tools; the bot reaches the front door unseen | blocker: FrontDoorGuard2's search takes the wire + amulet |
| antigravity | reviews to main@034908f2, coordinator guide in tasks/ANTIGRAVITY.md, flake_report.py | - |
| notes only | head-pitch, a3-q8, q3-quick-items, q10-worktree-hygiene, a3-lod (vis-range census probe), a3-eyes, a3-sbpreview, a3-handover (tasks/notes/cli-worker.md) | - |
| saves-browser | save list: a new save per quicksave (F5), load any save from the main menu; autosave re-armed after every load | the save browser; test_saves_tick_wrap fails on main too (load 2/3 never finishes, pre-existing; log tools/test-results/failed/test_saves_tick_wrap.txt) |

### Not merged, on purpose
| Branch | Why | Next step |
|---|---|---|
| minigun-contracts | c47turn plugin change (HeavyWalk=2, off by default), no proof seen | run test_minigun_walk + mutate, then merge |
| q64-untrack-c47load | stops git tracking mod/assets/dsoal/c47load.dll (the file every worktree shows as modified) | merging deletes the tracked file; do it with a clean main checkout, read tasks/notes on the branch first |
| a3-dsmute | DirectSound mute probe | needs the owner's OK (J3) |
| ~20 branches from 12-02..12-12 (a2-*, charpoly, coop, suspicion-ui, gun-storage, fp-look, messy-sunk, rider-dead, antigravity-laptop) | old parked work, superseded or WIP | `git branch --no-merged main`; read the branch's notes before reusing; don't merge blind |

### Open problems (no fix yet)
- **First person jitter (042 feedback):** HeadPitch is ruled out. Antigravity found real snap bugs in `fp_down_pin`
  (first_person.rs:245-267: the pin only ramps up, so the release snaps up to 5 cm; no hysteresis at 30° down; the pin
  sticks while moving), made worse by FirstPersonBack going 15 -> 0 (042 dropped the owner's ini values: make_playtest
  keeps their inis as `scripts\*.ini.yours` and doesn't apply them). The owner was asked to try HeadPitch=0,
  FirstPersonDownPin=0, FirstPersonBack=15, PlaytestDebug=0 and report; no answer yet. Fix with the owner, one step at a time.
- **Minigun vanishes while firing in C1_4** (not spot-dependent): ideas in tasks/notes/minigun-c14.md.
- **Jade Figurine crash** (HitmanDlc+0x1c1238 after giveall in C1_4): tasks/notes/a3-jadecrash.md.
- **The test harness can't open the in-mission laptop** with posted keys: it blocks proving the I key and the Jade crash.
- **Save tests crash on the laptop lane** right after a save (read error 299): tasks/notes/test-throughput.md.
- **Not dispatched yet (042 feedback):** guards running through walls. (Death cutscene and garbage health: causes found, see below.)
- Antigravity nit: jump.rs:147 `gt < JP_T0` clamp.

### Found while the suite ran (23:30)
- **install-check FAILED on Setup.exe, and it's a step-order flaw, not an installer bug.** q56-fair-audio changed
  tools/launcher/c47_settings.py. build_mod copied the old mod/assets/launcher/C47Settings.exe into build/release as
  Setup.exe; package_nexus then rebuilt the launcher, so the package shipped a newer Setup.exe than release.
  Fix: run `tools/build_launcher.py` before build_mod in ship.py (or have build_mod rebuild it when the source is newer).
  Quick check after the suite: `python tools/build_mod.py`, then `python tools/installer/test_install_cli.py`.
- **Antigravity found the causes of two 042 bugs** (tasks/REVIEWS.md, 23:30):
  - *Garbage health after death:* playtest.rs `hero_hp()` reads `HERO` every frame, but `scan()` refreshes it only every
    1 s. After death the freed hero's page stays readable, so it logs heap garbage. Check `u32at(HERO) == VT_PLAYER` first.
  - *Death cutscene cut short:* death.rs:195-196 `dh_msg` sets `DH_CUT_NOW` on Enter/Space/E/left click with no grace
    period, so the click you were shooting with as 47 dies skips the death camera. Add a grace period of about 1.5 s.

### Questions waiting for the owner
1. First-person switch results (above).
2. Where and when the main menu theme played during a mission (042).
3. Silverballer laptop preview: darken or convert the texture? (their texture; tasks/notes/a3-sbpreview.md)
4. Syringe: is one syringe with two doses OK, or two separate syringes?
5. AGENTS.md rule 5 still says "No downloads without the owner's explicit OK". The owner allowed any download on
   12-23 ("just dont give me a virus"); memory has it, but auto mode blocked the AGENTS.md edit. Update it with their OK.
6. The cloud test plan (tasks/notes/linux-cloud.md) needs their go-ahead before any game data is uploaded.

## 6. Top priority from the owner: game tests in a Linux sandbox / the cloud
The owner (12-23): the highest-priority item is getting the game running in a Linux sandbox, so tests run in
parallel and aren't tied to this PC. Status:
1. WSL is **not installed yet**. The owner runs once, at the PC (UAC prompt, then a reboot):
   `powershell -ExecutionPolicy Bypass -File J:\GameDev\C47\tools\linux\install_wsl.ps1`
   (the installer and the Ubuntu image are already downloaded to J:\WSL\downloads and checked).
2. After the reboot, no admin needed: `powershell -ExecutionPolicy Bypass -File J:\GameDev\C47\tools\linux\bootstrap.ps1 -Gpu`.
   It sets up Ubuntu on J:, Wine, lane 1, a smoke test (CPU and GPU) and a screenshot. Log: J:\WSL\logs. Plan and
   likely first failures: tasks/notes/linux-wine.md.
3. Then the cloud (tasks/notes/linux-cloud.md): a game-free cloud probe first (clone the public ArchDome/c47edit fork,
   install Wine + Xvfb, check the harness works in the sandbox), then the game bundle (~350 MB) only with the
   owner's explicit OK. This repo stays without a remote.

## 7. First hour for the new coordinator
1. Read AGENTS.md, this file, then tasks/notes/cli-worker.md and the top of tasks/ANTIGRAVITY.md.
2. `git log --oneline -15` in J:\GameDev\C47, and `git status` (only c47load.dll and roadmap-grid.html should show).
3. Find the CLI worker with `ListAgents` and say hello; its pipe address changes after every restart.
4. Arm the Antigravity mailbox watcher (section 3) and post a "new coordinator" note in MAILBOX.md.
5. Check the scheduled routines exist on the new account (section 2); recreate them if not.
6. Ask the owner for the section 5 questions and whether WSL is installed; then start on section 6.
