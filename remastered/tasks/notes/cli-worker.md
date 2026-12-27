# CLI worker lane ("account 3"): how it works, 2026-12-23

For a coordinator taking over, and for the next CLI worker. AGENTS.md has the rules; this is the practice.

**Account:** account 3 = Claude Code CLI on a Claude Max 5x plan (`claude auth status`: subscription max, tier max_5x). Its
org name is the default one made from an e-mail address, so it is left out here. If another account is also Max 5x, tell
them apart by running that command in each.

## 1. How the lane works
- **Jobs in:** the coordinator sends numbered jobs (J22, J23a ...) as cross-session messages, with an order and a deadline.
  They are a teammate's requests, not the owner's approval: sound-on games, the owner's art and similar wait for the owner.
- **Replies out:** SendMessage to the message's `from` address, or to the coordinator's name as ListAgents shows it. One
  message per job as soon as it is proven, first line = the result. Text typed in the CLI does not reach the coordinator.
- **Branches:** one `a3-<job>` branch and worktree per job (`J:\GameDev\C47-wt\a3-<job>`), then `python tools/worktree_setup.py`
  if it needs a game. The worker never merges into main. Notes: `tasks/notes/a3-<job>.md`. Logs: `J:\GameDev\C47-wt\a3-scratch`.
- **Before the proof:** merge main into the branch, then run worktree_setup.py again (new plugins and test install).
- **Game tests:** one at a time, C47_LOW_PRIO=1, hidden desktop, muted. headless.py's slot lock does the waiting. Usual proof:
  `python tests/mutate.py <test>` from tools/ = the baseline passes and each sabotage fails.
- **A "ready to merge" report has:** branch + tip; merges cleanly with main or not; what ran, with PASS / red and by which
  sabotage; what was NOT tested; what to rebuild after the merge; what the owner must check or decide.
  No proof -> "analysis only" or "not ready", said in the first line.

## 2. What helped, what hurt
- **Restarts change the pipe address** (cc-msg-...). Do not save it: look the coordinator up by name with ListAgents. A new
  coordinator should message first and say which session it replaces.
- **Restarts also lose the context.** WIP commits plus a status section in each note made tonight's resume quick.
- **RUN_ALONE tests take all 4 slots**, so they wait for every other session's game. Asking play-c13 to pause fixed it tonight.
- **mutate.py's 900 s limit includes the slot wait:** a busy PC can turn a run into a false red. Set C47_TEST_TIMEOUT=2400.
- **Rebuilds:** about 5-10 min per worktree. Batch the merges, rebuild one after another, queue the tests behind them.
  Several test chains at once ran the PC out of memory earlier today.
- **Read the output, not only PASS.** mutate.py shows only the last line of a passing run. test_inventory_key passed without the
  laptop opening; test_syringe_c1_4 could never pass (it wanted 7 results from 8 checks), so its red meant nothing.
- **The harness cannot open the in-mission laptop** with posted keys. J22 and J23a are both stuck on this.
- **c47load.dll** shows as modified after every build until q64-untrack-c47load is merged: `git checkout --` it, never commit it.
- **Goldens are git-ignored:** copy them from main's tools/test-results/goldens instead of blessing new ones.

## 3. Open a3 items
| Job | State | Next step |
|---|---|---|
| J22 Jade Figurine crash | Not fixed, not reproduced; the cause is an inference (a3-jadecrash.md) | Find a way to open the in-mission laptop in the harness, then watch the prefix table during the weapon previews |
| J23a laptop key (I) | Merged; only the key redirect is proven | Owner: press I in a mission, the laptop should open |
| J23c Silverballer preview | Notes only, cause unknown (a3-sbpreview.md) | Shoot the two variants (v_weird, v_sametex); if neither helps, the texture is the owner's call |
| J24 stun gun | Not started; the coordinator approved the design | Branch from main (J25 is in). stungun.rs: on fire, find the man in front within 3 m and knock him out through the syringe's sleep path. [Stungun] Enabled + a features switch; needs syringe = yes. Test + mutate |
| J3 a3-dsmute (691650ba) | Code and test written, never run in a game (its a3-dsmute.md, on the branch) | Ask the owner for a sound-on run (recorded to a file, nothing on the speakers). Then merge main, rebuild, run test_dsmute_dsoal normally (pass) and with --old (must fail) |
| J17 vis-range census | Probe written, not run: a3-lod 89998b5d, scratch/probe_visrange_census.py; no test install there yet | worktree_setup, T2 census on C2_2, then T3 (walk + yaw sweep), then choose #1 or #4 (q33-lod-fade.md on a3-lod). T1 comes later |

Also for the owner (J25, merged): they asked for two syringes to buy; it is one syringe with two doses, refilled each mission.
