# a3-gaps2 (account 3 helper, 2026-12-24): tests for the switches a3-gaps left without one

Newest first. Branch a3-gaps2 from swarm-next 3692ee2b. Follows tasks/notes/a3-gaps.md (its coverage table).

## Which switches still had no test
Checked against a3-gaps' table and the current mod/features.ini (167 switches): silenced_stats, derringer_python_shot,
detection_tuning, jungle_suit_range, squid_head, fine_dirt, smooth_signs, sharp_theatre_walls. The two switches added
since a3-gaps' table (gate_lines, no_swat_radio) already have tests (test_gate_lines, test_no_swat_c1_2).

## Tests written (one commit each)
| test | switch(es) | what it checks | game? | commit |
|---|---|---|---|---|
| test_silenced_stats | silenced_stats | build_mod split_base + patch_level on the 7 clean levels with a Beretta 92SD, only the needed switches on: silverballer + silenced_stats = SD 7 rounds / x1.5 / 0.6 deg / 10 m, the same as the level's Hardballer; silenced_stats off, or silverballer off = clean numbers; the release as its features.ini says | no, ~1 min | d5fc6821 |
| test_derringer_shot | derringer_python_shot | patch_level on C1_4 / C3_1 with only derringer_sounds on, the switch yes / no: RR_DR_Shot's wave is the Colt Python export / the pitched Beretta shot; the Beretta one resampled back correlates 1.0 at exactly 3 semitones (<= 0.32 elsewhere), peak x0.71; the release matches | no, ~10 s | c49ebf74 |
| test_detection_tuning | detection_tuning | static: the built c47menu.ini [Detection] (Enabled = switch, 31 keys at stock), detection.rs reads every key with the same defaults, the built asi has the strings. Live: private plugin, Enabled=1 + test numbers: c47menu_detect reports them, all 7 HitmanDlc sites read the plugin's values, the shared constants unchanged | live part: C1_1, ~1 min | a260b118 |
| test_jungle_suit_range | jungle_suit_range | static: patch_level on the clean C4_1 with "25" / "0" / "far": `< 25.0` gate only for 25; the release matches and keeps no precompiled soldier class that includes ColumbianGuard. Live: 5 m gate in a private C4_1 copy, 47 in the jungle suit at 9 m: no attack, at 3 m: attack | live part: C4_1, 1-2 min | 6591eff0 |
| test_squid_head | squid_head | static: c47_squid_head.write() vs the clean Hitman_Head_01 (4x, 99.6 % of the skin blue, shading corr 0.996, rest unchanged); the release (off: no blue head, TextureReplace = hd_textures). Live: C47GFX_TEXREP with only that picture, the log must show Hitman_Head_01 replaced | live part: C1_1, 1-2 min | 7b7105ef |
| test_tex_options | fine_dirt, smooth_signs, sharp_theatre_walls | each option applied alone to a private copy of its pack files: Soil_01 1024 px, x16 the detail, colour kept; 63 of 64 signs from square pixels (one-colour blocks 1.0 -> 0.064 on average) to smooth, still the original scaled back; the 4 theatre textures wider, sharper, colour kept. The release: off = the pack's files (main's build has no pack: hd_textures off) | no, ~30 s (+ Real-ESRGAN) | 229de3aa |

Every test declares `MUTATE = [("const", "STOCK", True)]` (detection_tuning also `("ini", "c47menu", "Detection",
"Enabled", "0")`); none is RUN_ALONE. Each reads FRESH / build/release / mod/handmade / mod/assets/textures of its own
checkout, or of the checkout named by env `C47_DATA_ROOT` (read only; how they were run from this worktree, which has
no build). `--release DIR` as in a3-gaps' tests.

## What was run (no game anywhere)
From this worktree with `C47_DATA_ROOT=J:/GameDev/C47` (main's 12-23 build, FRESH, handmade, texture pack; read only):
- silenced_stats, derringer_shot: PASS; `--stock` FAIL (exit 1).
- detection_tuning, jungle_suit_range, squid_head with `--static`: PASS; `--static --stock` FAIL.
- tex_options `--options fine_dirt,smooth_signs`: PASS; `--stock` (all three) FAIL.
- lint_tests.py on the six: no findings; py_compile; mutate.declared / plan parse every MUTATE.
Nothing went through run_all.py or mutate.py.

## Needs a game run later (NOT RUN YET in the docstrings)
`python tools/tests/run_all.py detection_tuning jungle_suit_range squid_head` (one slot each, not alone), then
`python tools/tests/mutate.py <name>` for all six (the static ones are instant).
- detection_tuning: if a site bit is missing in c47menu_detect, another module may already patch that instruction.
- jungle_suit_range: if the 3 m ring never attacks while the static part passes, GetDistanceToObject may not return
  metres (rr_jungle_hostile compares it with metres) - that would be a real bug in the switch, not in the test.
- squid_head: if no Hitman_Head_01 line shows up, the head may not go through texrep's upload hooks at all (nobody
  has seen squid_head in a game; the log of the 12-23 test install has no Hitman_Head_01 line, but that run may
  never have loaded a level).

## Unproven / not covered
- sharp_theatre_walls was never applied here: c47_tex_lowres_boost runs Real-ESRGAN and writes its temp files in the
  MAIN checkout's source-art/textures/v2_work/tmp, which the helper rules forbid from a worktree. Its thresholds
  (>= 512 px, >= x1.5 the detail of the pack's file scaled up) are guesses until it runs in the main checkout.
- squid_head = yes and the texture options = yes in build_mod itself (inline in build_mod.main, not callable alone):
  only checked when a release is built with them on; today's checks there are the "off" ones.
- silenced_stats / derringer_python_shot: what the numbers / sound do in play (the engine reads them like every gun's;
  a headless game is silent).
- tools/c47_tex_*.py belong to other helpers today: test_tex_options only imports them; if they change, its numbers
  may need a look.

## Found on the way
- test_gun_choice's docstring claims it checks "no ... SD stats" for the original choice; its code never reads them
  (left as is: not my file to edit today). test_silenced_stats now covers both choices.
- build_mod.patch_level leaves c47_build_<tag>.zip in build/tmp after each Silverballer transplant (also in a normal
  build); test_silenced_stats leaves 7 of them (about 65 MB, overwritten each run).
