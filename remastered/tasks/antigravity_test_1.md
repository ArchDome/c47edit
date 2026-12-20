# Antigravity test 1: switched-off features, 15 rows (2026-12-20)

This replaces your standing brief (tasks/ANTIGRAVITY.md) for this sitting. One job, then stop. Tokens are the limit:
the point of this test is to see how much useful work fits in a small budget.

## Rules for tokens
- Use the cheapest / fastest model Antigravity offers for this (it is search-and-summarise work).
- Do NOT read AGENTS.md, ROADMAP, FIXES, BOARD, notes or any doc not named below. Do NOT explore the repo.
- Never open a whole file over 200 lines. Use the exact commands below; they return a few lines each.
- Do not run the game, builds or tests. Do not edit any file except the one output file. Do not commit.
- When the 15 rows are done, stop. Don't start anything else.

## The job
The mod has 47 features switched off in `mod/features.ini` (lines `name = no`). The owner wants to decide, for each,
whether it stays as a player option, gets finished, or is removed (policy: "lean"; "off for now, maybe later" is not a
state). Do these 15 only:

silverballer, bake_pistol_slides, derringer_python_shot, sleep_sounds, new_silverballers, dual_pistols, armory,
street_civilians, enforcers_all, syringe, second_wind, midair_trophy, cheats, banana_cheat, recoil

For each NAME, run only:
1. `grep -n -B4 "^NAME = " mod/features.ini`  (the comment above the switch says what it is)
2. `grep -rln "NAME" tools plugins --include=*.py --include=*.rs | grep -v test-results | head -8`  (code that uses it)
3. `ls tools/tests | grep -i "PART"` where PART is a distinctive word of the name (tests that cover it)
4. `git log -1 --format="%cd %s" --date=short -S"NAME" -- mod/features.ini tools plugins | cat`  (last real change)
5. `grep -n "NAME" tools/presets/playtest/playtest023.ini`  (is it ON in the owner's playtest preset?)

## Output
Write `tasks/notes/offswitch-audit.md`: one Markdown table, one row per feature, columns:
| feature | what it is (one line, plain words) | ON in playtest preset? | code files (count) | tests | last change | recommendation | why (one line) |
Recommendation is one of: **option** (players should choose), **default on** (finished, the owner already plays with it),
**finish** (half-done, worth it), **remove** (unused, superseded or unwanted), **ask** (you can't tell). Say "ask" rather
than guess.

At the end of the file, two lines: how many tool calls you made, and the quota you had before and after (from
Antigravity's usage view; the owner can tell you).
