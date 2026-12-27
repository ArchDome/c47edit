# Review of everything so far (started 2026-12-20)

Owner, 2026-12-20: "finish where we start, then move on"; review all the work done so far, agree policies, prune as we
go, keep the mod customizable but as lean as possible. No new features until a feature area is reviewed and closed.

## Policies (approved by the owner 2026-12-20)
1. **Finish before starting.** A feature area is open until its test card is approved; no new features meanwhile.
2. **Lean.** A feature the owner doesn't want is removed: code, ini switch, tests, notes pointer. An option stays an
   option only if the owner wants players to choose it. "Off by default, maybe later" is not a state; it is either an
   option or removed.
3. **Three checks per player-visible feature, kept quick:**
   - numbers decide pass / fail (positions, angles, flags read from the game);
   - a full-size "look here" picture at the key moment, camera placed so the thing is in frame, captioned with what to
     look for (owner and Claude judge the same picture; fine detail at 1440p plus a full-detail crop);
   - a reference from Contracts / Hitman 2 where the target is "like the originals" (local only, never shipped).
   Plumbing tests (ini, hooks, save data) need numbers only, no pictures.
4. **A test must agree with its own log.** No PASS with "mission not up after 90 s" in it.
5. **Known-fail list only shrinks.** Each entry has an owner decision or a plan; otherwise it's fixed or removed.

## Tooling (QA guards, 2026-12-20; how-to in tools/re/HEADLESS.md "QA guards")
- **Every test can fail.** `tools/tests/lint_tests.py` has no unexplained findings for a new / changed test (an
  accepted exception goes in `lint_tests_allow.txt` with its reason). A test with a feature switch declares `MUTATE`
  and `tests/mutate.py NAME` shows "passes normally, red under every sabotage" before its card is approved; quote that
  line in the handoff. "red (crash)" is a weak proof: prefer a sabotage that reaches the test's own verdict.
- **Log agrees with verdict (policy 4) is enforced** by run_all (`FAIL(log)`). Fix the test or harness; `LOG_OK`
  only with a comment saying why the phrase is harmless there. `NORUN` (exit 0 after `SKIP:`) is not a pass.
- **No blank picture passes.** `Game.shot()` raises on a one-colour capture; `blank_ok=True` only where the black
  frame is the thing being checked.
- **Flakes are counted, not forgotten.** Every result lands in `test-results/history.jsonl`; read `tests/flakes.py`
  at session start. Over 10 % flaky over the last 20 runs -> `tests/QUARANTINE.txt` (still runs, shown apart, doesn't
  block a ship) + a fix card; it leaves after 20 clean runs. Max 4 quarantined; above that, fix flakes first.

## Order
1. **Movement: walk / run / sneak / crouch, every direction, vs Contracts** (first test card, below).
2. The 74 "check" tests from the GIF review (tools/test-results/review/index.html), action tests first.
3. Every `= no` feature in mod/features.ini (47 of them): keep as option / finish / remove, one decision each.
4. Area by area through the rest (saves, AI and suspicion, weapons, HUD and menus, graphics, audio, levels).

## Pruning list (owner approves each removal)
| item | why | status |
|---|---|---|
| garrote_drag (rr_garrote_drag.py, test_garrote_drag, test_garrote_real) | owner since playtest 003: no auto-drag; 2026-12-20 "keep it out of the game" | approved in principle; remove code + tests, keep a plain "real strangle ends" check |

## Test card 1: movement vs Contracts
Every movement state, side by side: Contracts in game | the mod in game | skeleton overlay (Contracts clip vs what the
mod draws), with the numbers (speed, cycle, hips / chest turn, stride, hip height, foot pops) and a verdict per row.
States: walk, walk back, strafe L / R, diagonals; run; sneak (Space) in 6 directions; crouch walk (Ctrl) in 6
directions; standing / crouch turns; starts and stops.
Already measured (tasks/notes/walk-compare.md, 2026-12-17): walk, diagonals, strafe left, walk back match Contracts;
**open:** strafe right pops (11.6 cm pose error, 27 cm foot jump), crouch hips 11-17 cm too high and legs cycle too
slow, sneak stride 22 % short, mirrored sneak W+D 42 cm foot jump; crouch right-foot kneel question (4c) waits on owner.
Failing tests in this area: test_strafe_pose, test_crouch_pose, test_foot_stance, test_walk_feet (recording run).
Missing: real Contracts in-game footage of each state (tools/re/hclib.py can screenshot Contracts; capped at 60 fps).

## Board
Live Kanban board (private to the owner, task titles and notes only): https://claude.ai/artifact/KtWSJkDWCp1uAPY2hgQSGL
(slug 98f591a4-bede-493f-b58a-d4a7bda4cfc5, source tasks/board/index.html, cards in its db collection `cards`).
Claude reads it at the start of a session and after each piece of work, and moves its own cards.
