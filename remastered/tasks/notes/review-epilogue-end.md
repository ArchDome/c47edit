# Review of the standard ending (a2-epilogue-end 69ce3488), 2026-12-28, by reading only

Safe to merge with the switch off. Not to be switched on before 1-7 are cured. Paths: plugins/c47menu/src.

1. BLOCKS. A quit can't be resumed: winning C5_2 sets CampNext = 12 (mode_pure.rs:120), CAMPAIGN then only offers "Start again?" (:186); the restart code (mode_page.rs:607) is never reached, nor can the page show "Walked into the sun".
2. "Start again" (CampaignAgain) keeps the old [Epilogue] State: a new run jumps into the epilogue after C1_1, or shows the old ending and never writes its own.
3. F9 and the F6 list are not blocked in the one-life night hideout (saves.rs quick_key): a normal hideout save loads in place and ck_items takes the case away.
4. E / pad A at the case are swallowed when 47 faces north (desk, laptop, wall prompt: hideout_flow.rs hf_msg, hideout_trip_pure.rs pick; SPOT -1885, 905). The game test's check 4 faces north.
5. A Free Play save from the night hideout loads the plain training from the main menu (hf_save_code returns 0 for this phase).
6. One Life counts as the campaign (epilogue_end.rs campaign()): writes into the campaign in use.
7. A bankrupt C5_2 can still get the ending (hf_end, death.rs:234, before the economy decides).
8. Inventory unreadable at the second press = "Left with nothing" for good (unwrap_or(false)): refuse the press instead.
9. Menu route backs out after hf_epi_resume: the phase stays EndIn, the next training loads the night hideout.
10. Mod saves off: the old checkpoint key (window.rs:257) skips the one-life check.
Tests: static check 5 passes although 1 makes its code unreachable; nothing tests C5_2 -> night hideout, a real quit, the campaign page, F9, a Free Play save.
Clean: switch off changes nothing; the line's profiles / campaigns / crash; missing parts lead to the stock end; no money booked twice; nothing of the game's in git.
