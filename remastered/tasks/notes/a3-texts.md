# a3-texts - switch help texts that said something the build does not do (account 3, 2026-12-24)

Branch a3-texts from swarm-next 3692ee2b. Found by the a3-levels / a3-levels2 readings; each fact checked in
tools/build_mod.py and the rr_*.py patcher before the text changed. Texts only, no behaviour change.
test_features_help PASS (167 switches), test_installer_window PASS (labels fit).

| Switch | Was | Now (features.ini, installer label, build_mod comment) |
|---|---|---|
| cut_chats | "C3_1 / C5_1 ... and the SWAT dispatcher's radio lines" | C3_1 barman only; rr_cut_chats.TARGETS has C3_1 alone, the C5_1 radio is swat_walkie (build_mod.py:545) |
| intro_lines | "C1_1 / C4_1" | C1_1 only; rr_intro_lines.py:15: C4_1 is not a target (its stock intro already plays the line) |
| jungle_radio | "C4_1" | C4_1 / C4_2 / C4_3 (rr_jungle_radio.LEVELS) |
| pair_death | soldiers only | the U'wa pairs are patched too (rr_pair_death.py:15-17), and it needs script_size_limit (build_mod.py:634 BIG_SCRIPTS) |
| dodge_cooldown | - | needs script_size_limit (build_mod.py:638) |
| swat_yell | - | needs swat_id_checks, which needs swat_fair_search (build_mod.py:539-544: the yell is an argument of the ID-check patch) |

Not changed (owned elsewhere today): tasks/FIXES.md:3201 calls the cut-off line "47's last line" (it is the
orderly's); the PLAYTEST NEXT list (#233) still says the SWAT search is off (features.ini has it on since 83542c55).
