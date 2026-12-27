# Rules for helpers (coordinator, 2026-12-26 evening)
Read AGENTS.md in J:/GameDev/C47 first and keep its rules. On top of it:
- Own new worktree J:/GameDev/C47-wt/<branch>, off f6bf0a9c (next-046; a test queue runs in that worktree: read only). Never write in the main
  checkout or in other worktrees. Everything new sits behind its own switch, default OFF.
- Do not read, change or merge disarm.rs / throw_any.rs (locked until the owner has picked). Leave mod/assets/dsoal/c47load.dll uncommitted.
- No merge, no playtest build; playtests/ read only; nothing on C: except the scratchpad; no uploads, no downloads; no personal details.
  Nothing taken from Hitman 2 / Contracts / Blood Money into the mod or git: no files, no code, no text lines. Behaviour, numbers and ideas in our own words are fine.
- Never open tasks/Levels.xlsx or CONTRACTS.xlsx. No --help on project scripts. Do not spawn helpers.
- Games: the PC is FULL (four places, many waiting). Read, design, build and test statically first; use a game only for what nothing else can show.
  ONE at a time, headless harness, silent, hidden, never the owner's mouse. env C47_SLOTS=4 C47_LOW_PRIO=1 C47_ALONE=0 C47_REMOTE=0
  PYTHONIOENCODING=utf-8 C47_GAME=<your worktree's own TEST install>. Before EVERY start check that the owner isn't playing
  (tools/re/ownergame.py, as wait_owner in next-046/tools/game_queue.py) and wait if so. Stop only processes you started, by id.
  At most one build_mod.py, and only when fewer than two others run.
- Every feature: a test that is red without it; F5 / F9 / F11 thought through; what a script needs of the engine's script size limit.
- Pictures for the owner: 1280x720 or 1920x1080, c47hud loaded, Scale=auto; look at them yourself first.
- Commit as ArchDome <ArchDome@users.noreply.github.com>, message ending "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"; no commit -a.
- Say what is proven in the game, what is only read or guessed, and what fell. Plain short sentences.
At work now, stay out: detect-clear (bar, warnings, trespass, disguise loss), guards-045 (guards fight and search), look-045 (textures, decals, colour grade), figure-045 (47 model, strafe, bandana), camera-045 (scope, first person, right mouse), death-045 (death screen, second wind, music, map page), owner-first (test runners), mansion-046 + garden-046 (C1_4), coin-046, respawn-item (respawn.rs, death.rs, C5_1 shop row), retirement (trophy, ending after C5_2), blood-trail (trails, napkin, wall_blood.rs), laptop-dates (TIME button), economy (money, notoriety, cleaners, difficulty numbers), armory-all (armory.rs, shop list, unlock screen), item-wheel (wheel.rs, items.rs), suspicion-gestures (suspicion.rs, NPC animations), action-menu-2 (action_menu.rs), rating-on-laptop (rating.rs rt_panel, laptop pages, death.rs), hud-tv (c47hud, text sizes),
menu-load-lock (saves.rs, load_lock.rs), silos + c2-1-suit (levels C2_2, C2_1), and the four of this evening: bm-watch, guards-clean-up, body-stack, target-manhunt.

THE OWNER'S START (12-26, it happened): Codename 47, Contracts, Blood Money (and probably Hitman 2) share the single-copy mutex "Hitboy". A
game of ours that holds it makes the owner's playtest quit silently. Start other Hitman games only with the name changed in the process before
WinMain makes it, and check while it runs that OpenMutex("Hitboy") finds nothing. No such games at all while the owner plays or wants to play.

- **Guards, suspicion, detection, disguises (owner 12-27):** J:/GameDev/C47/tasks/SUSPICION.md decides. Read it before building or testing; name the kind (A to D) and the stages in your report. No shortcut through another feature's switch just to get a green test.
