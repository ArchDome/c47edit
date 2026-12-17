# How to manage this project (owner + Claude), 2026-12-03

## 0. The shape of the work
- You decide WHAT (priorities, feel, "is it good"). Claude does HOW and keeps the machinery honest.
- One active lane at a time (tasks/ROADMAP.md). A lane is done only when: design note agreed -> automated whole-state tests green
  -> you played it and said green. Everything else waits in the backlog (tasks/FIXES.md, IDEAS INBOX.txt).

## 1. Your weekly rhythm (about 4 touch points, ~30 min each plus play time)
1. MONDAY PLAN (10 min): look at ROADMAP.md, pick the ONE lane for the week (or confirm the current one). Say it in one line.
2. DESIGN SIGN-OFF (per lane, 15 min): read the lane's design note (plain-language summary from me), say yes / change X.
3. PLAYTEST (per lane, 30-60 min play): one playtest, one lane, <= 10 changes, a short checklist. Write notes as you go; use F12 for
   snapshots and just say roughly when a crash happened (the crash file and load_diff file tell me the rest).
4. GATE DECISION (5 min): green light, or "not yet: these 3 things". Only then the next lane starts.
Also: drop ideas into IDEAS INBOX.txt any time; I sort them into the backlog after each build (they never interrupt the lane).

## 2. My rhythm (coordinator), every day
- Morning: read the lane status, test results, usage windows (WINDOW_LOG.md): tell you in 5 lines where we are.
- During: keep at most 2 active sessions on the lane (builder + tester), everything else parked with a note.
- Every ship/quick playtest: lint -> build -> sanity -> package + installer -> tests; failures get a written cause (no silent "known").
- Every usage reset (5 h): log it, archive finished sessions, one process fix.

## 3. Lane procedure (copy for each lane)
1. DESIGN NOTE (1 page: what changes, what the player sees, what is NOT done, how we test it). You approve.
2. TESTS FIRST: write the end-to-end test of YOUR scenario (e.g. the C1_4 sequence with a save at every step) so it fails now.
3. BUILD in small steps: each sub-fix gets its own test turning green before the next.
4. INTEGRATE: merge the lane branch, full ship, installer test.
5. OWNER PLAYTEST of just that lane. 6. GATE: green light -> merge to the stable line, close the lane.

## 4. The order of lanes (proposal)
1 SAVES (now) -> 2 UI (menu style, Esc blank, alt-tab, HUD) -> 3 CONTROLS -> 4 CAMERA/ANIMATION (first-person jitter, foot placement)
-> 5 SUSPICION/AI (redesign, light meter) -> 6 COMBAT/ITEMS -> 7 AUDIO -> 8 GRAPHICS/TEXTURES/MODELS -> 9 CONTENT -> 10 TOOLS.
Alt-tab and the texture upscale run beside the saves lane because they do not touch the same code (rule: only disjoint files).

## 5. Rules of thumb
- Never more than 10 changes in a playtest; unrelated features stay OFF.
- A playtest that crashes in the first mission is a process failure: every build starts C0_1 and C1_1 through the menu in the ship.
- Two accounts: account 1 = coordinator + builders, account 2 = testers/QA (it checks, never designs). Keep both under their caps.
- When unsure: ask me for a 5-line status or a 'what would you do' answer; you never have to read code.
- Stable fallback: the last owner-approved playtest (currently 007 for C1_1) stays the baseline.

## 6. Decisions I need from you (once)
- Windowed or fullscreen when you play? (alt-tab bug)
- Which lane after saves: UI, controls, or camera/animation? (my pick: UI, because the blank Esc menu and alt-tab hurt every session)
- How much play time per week? (sets how many playtests per lane)

## 7. Owner answers (2026-12-03 night)
- Mode: does not know; playtests use Hitman.ini 'Resolution 1600x1200' (fullscreen-style). Wants PROPER BORDERLESS WINDOW support (UI lane, with a focus log for alt-tab).
- Next lane after saves: UI.
- Time: 4 h per day, much more on weekends: plan 2-3 playtests per lane per week; one 60-90 min playtest block on weekdays, two longer ones on the weekend.
