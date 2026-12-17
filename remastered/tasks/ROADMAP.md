# ROADMAP: slow, intentional, one component at a time (owner decision 2026-12-03 evening)

## What worked
- Coordinator + worktree-per-session + branches merged by one person; test automation (lint, sanity, crash catcher, walkthrough
  drivers), research-first reverse engineering, features OFF by default, quick playtest presets, account 2 as QA/integration.
## What did not
- Too many features in flight at once: integration debt, 90-180 min ships, flaky/env failures normalised as "known fail",
  a default-path crash (C1_1 start) shipped in 008/009 because no test started the first mission through the menu.
- Save/restore checked by flags ("alive/dead") not by whole state: the owner found frozen guards, missing bodies, full health after
  a restart, the Uzi retry: the same class of bug again and again.
- Shipping unfinished mechanics (suspicion, first-person smoothing, options pages) and asking the owner to find the problems.
- Sessions doing overlapping work; tokens burned on churn instead of depth.
## New rules
1. ONE lane at a time (two at most if they touch different files). A lane has a gate: Design note -> Build -> Automated tests
   green (incl. an end-to-end test of the owner's scenario) -> Owner playtest green light -> Done. No new feature work in
   other lanes until the gate is passed; research notes are fine.
2. Every playtest tests ONE lane (<= 10 changes) with a short checklist; unrelated features stay OFF.
3. Automated tests check WHOLE STATE (positions, poses, bodies, items, health, script states), not only flags.
4. A stable baseline: playtest 007 (known good start of C1_1), the most recent owner-approved build is the fallback.
5. The coordinator merges, runs the ship, and reports in plain language; failures are never "known" without a written cause.

## Lanes (in order). Each lane: sub-fixes; gate = green tests + owner OK.
### 1. SAVE SYSTEM (current lane)
 1.1 Whole-state restore design (tasks/notes/saves-research.md, re-saves-engine.md): what a load must restore (all actors' script states, walk/track routines, bodies, items, held item, health, mission ints, doors, dialogs).
 1.2 Bodies saved and kept (position, pose, clothes taken, dragged/hidden).
 1.3 Actor routines: patrol guards, walkers (Madam, the female patrol guard), 'following' scripts (Lei Ling).
 1.4 Items: giveall/Uzi drop retry, held item, soup, jade statue not respawning, safe, poison.
 1.5 Health and death restart: restart from the last save restores the saved health.
 1.6 Seamless load: loading curtain, no laptop screens, no level-start flash, mellow track, spinning Silverballer.
 1.7 Crash-free loads in all 13 levels (matrix) + C1_1 start crash fix (UV transplant) verified.
 1.8 Owner scenario: C1_4 whole sequence (safe code -> CIA agent -> safe -> jade statue -> merchant poison -> waiter suit -> soup -> serve), save at EVERY step.
 Gate: walkthrough save test passes at every step + the owner's own save/load in playtest.
### 2. UI (menus + HUD): unified style with the base game (explain base vs mod: tasks/notes/menu-ui.md), blank Esc menu, health HUD in auto-hide, options pages, SA circle, loading curtain look, suspicion bar/warning icon.
### 3. CONTROLS: controller map/rebinding/wheel, Q holster (pickup bug), lean, keys (caps run, F3 orbit), cinematic cursor.
### 4. CAMERA + ANIMATION: first-person jitter (bisect vs 006-009, 165 fps), walk foot placement (zoomed out), crouch walk, steady-turn head follow, pickup head follow.
### 5. SUSPICION / AI: redesign (warning icon, bottom-left fill bar, remove patrol mechanic and arrow), noise/alert/notoriety, detection tuning.
### 6. COMBAT / ITEMS: knife, syringe/sleep, coin, second wind, Derringer sounds, Tzun's Deagle.
### 7. AUDIO: sleeping sounds, EAX tuning, Derringer SFX.
### 8. GRAPHICS: hd textures + filter, stencil shadows, soft shadows, smooth head, water splash, DOF.
### 9. CONTENT: training tips, cut content restores, cutscene fixes (bomb, Smith, taunts).
### 10. TOOLS/PROCESS: quick playtests, ship speed, lint, crash log, dashboard, frame comparison testing (owner 2026-12-05, idea from OpenRow: capture reference frames from the stock game at fixed
    spots per level, then compare mod builds against them automatically to catch visual regressions such as the missing skull or
    the first-person edge strips; per-region tolerances, report a diff image).
