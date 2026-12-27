# QA research: how good game QA is done, and what to change in ours (2026-12-20)

Research only (web + our own files). No game runs, no code changes. Read with REVIEW_PLAN.md (our 5 QA policies),
tools/re/HEADLESS.md (the harness), tools/tests/run_all.py (the runner) and tools/tests/testdeps.py (skip-unchanged).

Where we stand (from those files): 390 test_*.py files; nearly all end `sys.exit(0 if ok else 1)` after `check(...)`
calls, but 16 files contain an unconditional `sys.exit(0)` (worth a look: candidates for "can never fail"). The runner
re-runs a failure alone and calls a pass then FLAKY (counted in the summary, not kept as history). testdeps.py hashes
each test's inputs so unchanged tests are skipped (up to 7 days). Lockstep makes runs frame-exact. Known fails go
through `C47_TEST_EXCLUDE` / make_playtest `--known-fail`.

---------------------------------------------------------------------------------------------------------------------

## 1. What the professionals do (short, with sources)

### 1.1 How QA is organised
- **Layers of tests, run at different rates.** Rare (Sea of Thieves): mostly small unit tests, plus integration tests
  in purpose-built test maps; small tests run about every 20 minutes, big multiplayer / performance tests overnight.
  A failing change is pulled out of the build and the screens go red until it is fixed.
  [Game Developer, Rare part 4](https://gamedeveloper.com/design/how-rare-automates-testing-for-ai-and-more-in-sea-of-thieves-part-4-of-4-),
  [GDC 2019 talk](https://gdcvault.com/play/1026366/Automated-Testing-of-Gameplay-Features)
- **Human testers do what machines can't.** At Rare, QA and insider players focus on polish and feel, not on things
  tests already catch (same source). For us: the owner's playtest should be for feel, not for catching regressions.
- **Severity and priority are separate.** Severity = what the bug does to the player (blocker = crash or progression
  stop; a softlock counts as a blocker); priority = when we fix it, set at triage, not by the person who filed it.
  [Packt, Modern Game Testing](https://subscription.packtpub.com/book/game-development/9781803244402/10/ch10lvl1sec49/severity-versus-priority),
  [Bugnet severity guide](https://bugnet.io/blog/bug-severity-classification-for-game-developers)
- **Soak tests** = run the game a long time / many times to find crashes, leaks and hangs.
  [Unity Automated QA, Game Crawler](https://docs.unity3d.com/Packages/com.unity.automated-testing@0.7/manual/GameCrawler.html)
- **Crash triage is partly automatable** (group by stack), but some crashes still need a human.
  [Unity Crash Analyzer](https://blogs.unity3d.com/technology/the-story-of-crash-analyzer-the-quest-of-automating-crash-handling-at-unity);
  Ubisoft studies which crash types "go viral" to prioritise them
  [ICSE-SEIP 2025, Ubisoft crash reports](https://rebels.cs.uwaterloo.ca/papers/icse2025seip_weeraddana.pdf)
- **Golden files / approval tests:** capture output, compare with a checked-in reference, fail on difference, a human
  reviews the diff and either fixes the bug or approves the new reference. The review step is the whole point; a
  snapshot accepted without review, or one full of timestamps / per-machine noise, loses credibility.
  [approval testing guide](https://qaskills.sh/blog/approval-testing-golden-master-guide),
  [Golden tests notes](https://desertthunder.github.io/garden/engineering/general/golden-tests/)
- **Performance is measured as frame-time distribution, not average fps.** 1% / 0.1% lows (average of the slowest
  frames), the full percentile curve, and how steep it rises at the top end.
  [NVIDIA: analysing stutter](https://developer.nvidia.com/content/analysing-stutter-%E2%80%93-mining-more-percentiles-0).
  Frame time alone misses animation hitches: GamersNexus added "animation error" (animation time vs display time).
  [GamersNexus methodology](https://gamersnexus.net/gpus-gn-extras-cpus/problem-gpu-benchmarks-reality-vs-numbers-animation-error-methodology-white)
- **Performance budgets inside automated tests:** with the profiler on in tests you can set a time budget per
  function / system and fail when it is blown.
  [World of Tanks Blitz automated perf testing](https://www.codeproject.com/Articles/5296158/World-of-Tanks-Blitz-Automated-Performance-Testing);
  Call of Duty runs perf in CI too ([GDC Vault](https://gdcvault.com/play/1025324/contactUs)).

### 1.2 Automated techniques
- **Determinism + recorded inputs = repeatable tests.** Riot made the LoL server deterministic "to create fast,
  repeatable tests driven from a set of recordable inputs"; they had to unify 8 clocks; and **only the first
  divergence matters** (after it everything diverges), so their tooling finds the first frame where two runs differ.
  [Riot: Introduction](https://technology.riotgames.com/node/67),
  [Implementation](https://technology.riotgames.com/node/68),
  [Fixing divergences](https://technology.riotgames.com/node/84)
- **Screenshot comparison with tolerances.** Unreal's tool: a per-channel colour tolerance (presets; "Low" by default
  because anti-aliasing adds noise), then a Maximum Global Error and a Maximum Local Error (a few % of edge pixels can
  fall outside); a "ground truth" image a human approves; and **"Add as alternative"** when two images are both right.
  [Unreal Screenshot Comparison](https://dev.epicgames.com/documentation/en-us/unreal-engine/screenshot-comparison-tool-in-unreal-engine)
- **Masks:** exclude regions that change on purpose (HUD clock, particles). Presets like tolerance 5 / 0.5 % pixels
  for anti-aliasing noise. [victauri-test visual](https://docs.rs/victauri-test/0.2.1/victauri_test/visual/)
- **Generated oracles instead of hand-picked baselines:** compare drawn objects against the game's own assets
  (overlap, MSE, SSIM). [arXiv 2208.02335](https://arxiv.org/pdf/2208.02335v1). For us: a rendered pose from the
  Contracts clip is an oracle for the mod's pose.
- **Flaky tests are normal and must be measured.** Google: ~1.5 % of test runs flaky; large (end-to-end) tests far
  flakier than small ones (reported 14 % of large tests flaky in a week); new flakes appear about as fast as they are
  fixed. [Google Testing Blog 2016](https://testing.googleblog.com/2016/05/),
  [Where do our flaky tests come from](https://testing.googleblog.com/2017/04/where-do-our-flaky-tests-come-from.html)
- **Retry + quarantine + budget.** Gradle: auto-retry; a test that keeps failing after reruns is marked flaky and
  taken out of the blocking run into a nightly quarantine job (coverage kept); weekly review of all flaky tests, ranked
  by failure frequency; when flaky tests pass **1 % of the suite** they hold a fix-it day.
  [Gradle](https://blog.gradle.org/how-we-handle-flaky-tests-in-gradle). Microsoft still runs quarantined tests and
  only hides their result. [Microsoft flaky tests](https://devblogs.microsoft.com/engineering-at-microsoft/wp-json/wp/v2/posts/295).
  GitLab has a written quarantine process with types and exit rules.
  [GitLab quarantine](https://handbook.gitlab.com/handbook/engineering/testing/quarantine-process/)
- **Run only what a change can break.** Facebook's predictive test selection halves test cost while still reporting
  >99.9 % of faulty changes (learned from history; failures retried to remove flakiness from training data).
  [Meta engineering](https://engineering.fb.com/2018/11/21/developer-tools/predictive-test-selection/),
  [paper](https://arxiv.org/pdf/1810.05286.pdf). Our testdeps.py is the safer, dependency-hash kind of the same idea.
- **Bots that explore.** EA SEED uses RL agents (curiosity reward) to raise coverage and find exploits / stuck spots;
  their own caveat: needs ML expertise and days of training.
  [EA SEED RL testing](https://www.ea.com/seed/news/automated-game-testing-deep-reinforcement-learning),
  [curiosity agents](https://arxiv.org/pdf/2103.13798.pdf),
  [deploying in AAA (CoG 2023)](https://ea.com/seed/news/cog23-challenges-deploying-rl-agents-game-testing).
  Ubisoft's Division used scripted client bots to play missions and reproduce bugs.
  [Game Developer, The Division](https://www.gamedeveloper.com/design/the-secret-ai-testers-inside-tom-clancy-s-the-division)
- **Mutation testing = prove the tests can fail.** Google surfaces a few mutants per code review on the changed lines
  only; the aim is "make the suite better", not full mutation adequacy; trivial mutants are not shown.
  [State of Mutation Testing at Google](https://research.google/pubs/pub46584/),
  [Practical Mutation Testing at Scale](https://arxiv.org/pdf/2102.11378v1)

### 1.3 AI agents doing QA
- **VLMs are decent at "is something wrong in this picture", bad at "what changed" and "when".** VideoGameQA-Bench
  (NeurIPS 2025): image glitch detection best 82.8 %, video 78 %, but **visual regression 45 %**, finding the glitch
  frame in a video 36 %, UI / fine-detail checks 40-53 %. Typical false positive: invented clipping. Some models call
  everything a glitch, others nothing. Authors: use as an assistant with human review; measure false-positive /
  false-negative rates on your own content first. [arXiv 2505.15952](https://arxiv.org/html/2505.15952v2)
- Earlier image benchmark: [GlitchBench](https://arxiv.org/pdf/2312.05291); open-ended video glitch detection is still
  very hard for current models: [VideoGlitchBench / GliDe 2026](https://arxiv.org/pdf/2604.07818)
- **Judges are biased toward their own output and toward the hypothesis they were handed.** Self-preference bias
  (lower perplexity = "familiar" = rated higher): [arXiv 2410.21819](https://arxiv.org/pdf/2410.21819v2.pdf);
  confirmation bias persists even when an agent-judge gathers its own evidence:
  [Grounded but Not Immune](https://arxiv.org/pdf/2611.05662). Reasoning before the verdict reduces harmful
  self-preference: [arXiv 2506.02592](https://arxiv.org/pdf/2506.02592)
- **LLM agents can play and test games when given structured state.** TITAN (MMORPG QA, deployed in 8 pipelines)
  reads game state, plans, and writes reports: [arXiv 2509.22170](https://arxiv.org/html/2509.22170v1). A QA-agent +
  separate **critic agent** that checks bug reports against ground truth: [arXiv 2604.02648](https://arxiv.org/html/2604.02648)

Take-away for us: **numbers from game memory decide; pictures are for humans and for a VLM to *flag*, never to pass;
any AI verdict needs a check that does not share the author's context or hypothesis.** This matches policy 3.

---------------------------------------------------------------------------------------------------------------------

## 2. Gap table

| # | practice | what we do now | gap | concrete change for OUR setup | effort | value |
|---|---|---|---|---|---|---|
| 1 | Prove a test can fail (mutation) | nothing systematic; known cases of tests with no real assert | a test can PASS forever while checking nothing | `tests/mutate.py`: per test, run it once against a sabotaged input (feature switched off in features.ini, plugin not loaded, or expected value nudged) and require FAIL; record "last proven red" date per test | M | H |
| 2 | Static test lint | lint_plugins.py exists for plugins, not for tests | unconditional `sys.exit(0)` (16 files), docstring tolerances not in code | `tests/lint_tests.py`: every test must reach `sys.exit(nonzero)` on some path; every number in the docstring like "within 16 cm" must appear as a constant used in a `check`; run in run_all before games start | S | H |
| 3 | Log agrees with verdict (policy 4) | by review | a PASS can contain "not up after 90 s" | run_all scans each test's output for a deny-list ("not up after", "timeout", "Traceback", "blank shot", "crash") and turns PASS into FAIL(log) | S | H |
| 4 | Flake rate tracking + quarantine | FLAKY counted per run, then forgotten | no history, no flake rate, no budget, flakes re-run alone silently | append every result to `test-results/history.jsonl` (test, result, machine, load, duration, build hash); `flakes.py` prints flake rate per test over last 20 runs; quarantine list (file) of tests > 10 % flaky: still run, result shown, not blocking; budget: quarantine <= 1 % of suite (4 tests), else fix-day | M | H |
| 5 | Known-fail list only shrinks (policy 5) | env lists per playtest | no single file, no owner/plan/date per entry | one `tests/KNOWN_FAIL.md` table: test, since, severity, plan / owner decision, last result; run_all reads it; a CI check refuses an added row without a plan; count printed every run (must not go up) | S | M |
| 6 | Isolation / no shared state | private level copies, own_profile for menu tests; Hitman.cfg leak found | shared files can still leak between tests | every Game() gets a private cfg like own_profile does for the .sav; run_all hashes shared files (Hitman.cfg, Hitman.sav, features.ini) before and after the run and fails the run if any changed; occasionally shuffle test order | M | H |
| 7 | Capture sanity | shots can come out blank silently | a blank picture passes and fools the reviewer | `shot()` checks the image: not all one colour (std dev / unique colours over a threshold), not identical to the previous shot when the scene should move, correct size; raise on failure | S | H |
| 8 | Noise-calibrated limits | limits set by hand; strafe 16 cm limit vs 19.7 cm noise | pass limit inside run-to-run noise = flaky by design | `tests/noise.py NAME -n 5`: runs a numeric test 5x, prints mean / spread of each measured number; rule: limit must be >= measured value + 3x spread, and the gap from limit to the known-bad value must be larger than the spread; write the noise numbers into the test's header | M | H |
| 9 | Determinism check (first divergence) | test_lockstep compares end position | non-lockstep tests and new plugins can break determinism unnoticed | lockstep "twin run": same inputs twice, hash 47's pos / anim / AI state every N frames, report the first differing frame (Riot). Run nightly on a handful of levels | M | M |
| 10 | Golden screenshots with masks + tolerance | full-size "look here" pictures judged by eye | no automatic "did the picture change", no approved baseline | store owner-approved goldens per test (`tests/golden/NAME.png` + `NAME.mask.png`); compare with SSIM + per-pixel tolerance + max global / local error like Unreal; "add alternative"; on change, produce a side-by-side + diff page for review, never auto-accept | M | M |
| 11 | Same time base for comparisons | Contracts at 30 fps cap, mod at other rates; Contracts plays some clips at 25 fps | comparisons mix frame rates | every capture writes a sidecar (game time per frame, fps, resolution, build); comparison tools resample both by game time and refuse pairs whose time bases are not normalised | S | M |
| 12 | Performance budgets | fps rules for old games; no per-build perf record | regressions in frame time / hitches not caught | `perf_run.py` (non-lockstep, real time, fixed scripted route per level, nothing else running): frame times -> p50 / p99 / max, hitches (> 2x median) count; stored per build; fail if p99 or hitch count worse than last accepted by > 10 %; lockstep runs are unusable for this | M | M |
| 13 | Soak / crash farm | smoke.py 13 levels x 30 s | short; no random input; crashes not grouped | nightly lockstep "monkey" soak: random inputs (seeded, so replayable) for 10 min game time per level at ~20x; record seed + inputs; on crash keep minidump + input log, group by top stack frame | M | M |
| 14 | Severity / priority on bugs and feedback | playtest feedback lists, board cards | no severity field, so triage is ad hoc | tag each finding: S1 crash / progression stop / save loss, S2 broken feature, S3 looks wrong vs original, S4 polish; owner sets priority on the board | S | M |
| 15 | Run only what changed | testdeps.py skip-unchanged | good already; no data on how often skipped tests would have failed | keep; once history.jsonl exists, check monthly that full-suite runs never found a failure in a test that skip-unchanged would have skipped (miss rate) | S | L |
| 16 | AI judging pictures | Claude judges pictures it planned | confirmation bias, VLM weak at "what changed" | blind second look: fresh agent with no hypothesis gets the picture(s) + caption of *where* to look, answers a fixed question; for A / B comparisons, random order and unlabeled; only numbers pass a test | S | H |
| 17 | Human-in-the-loop | owner playtests, F12 snapshots | owner time spent on regressions | each build: owner gets only the review page of things machines can't judge (feel, look vs original) plus a short list of risky changes; everything else must be green first | S | M |
| 18 | Exploration bots | scripted tests only | nobody walks the levels looking for stuck spots / fall-through | later: a cheap coverage bot in lockstep (walk to random navmesh points, log stuck > 3 s, z drop, out-of-bounds) - no RL needed | L | M |

---------------------------------------------------------------------------------------------------------------------

## 3. Top 10 changes, in order

Each says what to build and how an AI agent runs it here. All of them fit the existing runner; none needs the owner's
mouse or a visible window (hidden desktop, C47_LOW_PRIO=1).

### 1. "Every test has been red at least once" (lint + mutation check)
- **Lint (S):** `tools/tests/lint_tests.py` (no game): fail a test file that has no non-zero exit path, has a bare
  `sys.exit(0)` at the end, or whose docstring promises a number ("within 16 cm", "< 5 deg") that does not appear in
  its code. run_all runs it first, like lint_plugins.py for plugins.
- **Mutation (M):** each test declares a sabotage in a line like `MUTANT = {"ini": {"strafe_fix": "no"}}` or
  `MUTANT = {"no_plugin": "c47anim"}` or `MUTANT = {"scale_limit": 0.5}`. `tests/mutate.py NAME` runs the test with
  the sabotage and must see FAIL; it stores `last_red` in test-results/mutation.json.
- **Agent:** when it writes or edits a test, it runs `mutate.py NAME` once and quotes "red under mutant, green
  without" in the handoff. A weekly job reports tests with no MUTANT line or a mutant that still passes (= the test
  checks nothing) - those go to the review list. Google's lesson: do it on changed tests only, not all 390 at once.

### 2. Log-agreement and blank-capture guards (policy 4, built in)
- run_all scans the captured output of each PASS for a deny-list (`not up after`, `timed out`, `Traceback`,
  `BLANK`, `crash`, `access violation`) and turns it into `FAIL(log)`; a test may allow a phrase explicitly with
  `LOG_OK = ["..."]`.
- `Game.shot()` validates every image (size, not one flat colour, not a copy of the previous frame when frames
  advanced) and writes `BLANK` to the log + raises.
- **Agent:** nothing to remember: the runner enforces it. When a FAIL(log) appears, the agent fixes the test or the
  harness, never adds to LOG_OK without saying why in the test.

### 3. Flake ledger, quarantine and a 1 % flake budget
- run_all appends one JSON line per test per run to `test-results/history.jsonl` (test, result incl. FLAKY,
  machine, parallel slots in use, CPU load, seconds, build fingerprint from testdeps).
- `tests/flakes.py` prints flake rate per test over its last 20 runs, and which machine / load the flakes came from.
- Quarantine file `tests/QUARANTINE.txt` (test, date, reason, owner of the fix): quarantined tests still run and are
  shown, but do not block ship. Exit rule: 20 clean runs in a row. Budget: at most 4 tests (1 %) quarantined; above
  that the next session is a flake-fix session before new work (fits "finish before starting").
- **Agent:** reads `flakes.py` at session start next to the board; a test that went FLAKY twice in a week gets a
  card. Retry policy stays "re-run alone once"; a test that only passes alone is recorded as FLAKY, never PASS.

### 4. Noise-calibrated pass limits
- `tests/noise.py NAME -n 5` runs a numeric test 5 times (lockstep runs should give spread 0 - any spread there is a
  determinism bug, see change 9) and prints each measured number's mean and spread; under load add `--load` to run it
  with 4 other games going.
- Rule written into each numeric test header: `# noise: 3.0 cm spread (2026-12-21, 5 runs); limit 16; known-bad 26.5`.
  Limit >= good value + 3x spread, and known-bad - limit > 3x spread; otherwise the test cannot tell good from bad and
  must measure something steadier (e.g. max over a full cycle instead of one frame).
- **Agent:** required before a numeric test goes into a test card; the strafe pose test is the first one to fix.

### 5. No shared state between tests
- Give every Game() a private Hitman.cfg (same trick as own_profile for the .sav) and the same for any other file the
  game writes. run_all hashes the shared files (Hitman.cfg, Hitman.sav, mod/features.ini, build/release) before and
  after; a change fails the run and names the tests that ran.
- Once a week run the suite in a shuffled order (`--shuffle SEED`) and compare with history: a test that fails only
  in some orders leaks state.
- **Agent:** the shuffle is a scheduled night job; the hash check is always on.

### 6. Blind second opinion for anything judged by eye
- After the author agent makes a "look here" picture, a fresh helper agent (no conversation, no hypothesis) gets only
  the picture(s), the caption of where to look, and one fixed question ("Is the right foot on the ground in both
  frames? yes / no / can't tell, then why"). For mod vs Contracts it gets the two images unlabeled in random order and
  is asked which is smoother / which leg pops.
- If author and blind reviewer disagree, the item goes to the owner; agreement does not make a PASS - numbers do.
- Measure the reviewer once: give it 20 known-good / known-bad pairs from past playtests to learn its false-positive
  rate (VideoGameQA-Bench says models invent clipping and are weak at "what changed").
- **Agent:** a 1-call step at the end of a test card; cheap model is fine for the question, the pictures are small
  crops plus the full frame.

### 7. One time base for every comparison
- Every capture (GIF, still, numbers) writes a sidecar JSON: game time per frame, clip playback rate, fps cap,
  resolution, build fingerprint, camera.
- Comparison tools (movement_card.py etc.) resample both sides by game time (or by cycle phase 0..1 for gait) and
  refuse to compare if a sidecar is missing or the rates differ without resampling. The card shows the rate next to
  each column (Contracts 25 vs 31 fps clip playback was found by accident; this makes it visible every time).
- **Agent:** automatic in the tools; the test card template gets a "time base" line.

### 8. Golden pictures with masks and tolerances (for the approved "look here" shots)
- When the owner approves a test card picture, save it as `tests/golden/NAME.png` with an optional mask (HUD,
  particles, anything animated). Later runs compare with SSIM + per-channel tolerance + max global error + max local
  error (Unreal's model); "add alternative" allowed for two right answers.
- On a difference: no auto-accept; a review page shows golden | new | diff heat map, and the owner or agent approves.
- Only for player-visible features with an approved card (policy 3); plumbing tests stay numbers-only.
- **Agent:** runs it as part of the test; on a diff it attaches the review page to the board card instead of
  re-judging by itself.

### 9. Determinism twin run (first divergence)
- `tests/twin.py LEVEL --frames 3000`: run the same seeded input script twice in lockstep; every 10 frames hash 47's
  position / facing / animation id+frame / AI states; report the first frame and field that differ (Riot: only the
  first divergence matters). Nightly on 3 levels; also after any plugin change touching time, input or animation.
- The same seeded script, randomised, is the soak test (change 10) - one tool, two uses.
- **Agent:** when a lockstep test turns flaky, run twin.py on its level first: a divergence means a harness / plugin
  bug, not a test bug.

### 10. Performance budget per build + nightly soak
- `perf_run.py`: real time (NOT lockstep: lockstep and screenshots distort frame timing), nothing else running,
  owner not playing, a fixed scripted route per level; records frame times and presents; reports p50 / p99 / 0.1 % low /
  max and hitch count (frame > 2x median). Stored per build in history; fails when p99 or hitches get > 10 % worse than
  the last accepted build. Animation smoothness: compare 47's animation time vs game time per frame (the "animation
  error" idea) - pops in strafes are exactly that.
- Nightly lockstep monkey soak (seeded random input, 10 min game time per level, ~20x speed): crash -> keep dump +
  seed + input log, group by top stack frame, file one card per group with severity S1.
- **Agent:** both are night jobs on whichever machine is free; the morning summary lists new crash groups and any perf
  regression; perf is never run while the owner plays.

---------------------------------------------------------------------------------------------------------------------

## 4. Smaller rules worth adopting now (no tool needed)
- A bug / finding has a severity (S1 crash, progression stop, save loss; S2 broken feature; S3 differs from the
  originals; S4 polish). Priority is the owner's call on the board. (Packt / Bugnet sources above)
- A test card row is "done" only when: numbers pass with noise-checked limits, the test was shown red once, a blind
  second look agrees (or the owner decided), and the log is clean. That is our definition of done for policy 1.
- The owner's playtest is for feel and look; anything a test could have caught is a test gap to file, not just a bug.
- Never let an AI verdict be the only evidence for a PASS; a picture can only flag.
