# Cut content: what needs the owner (listening) or the game (a test slot)

Everything below is on branch `re-cutcontent`; details in tasks/notes/re-cutcontent.md, tips in training-tips.md.
Nothing of it has run in the game yet.

## 1. Run in game first (tests are written, queued in re-cutcontent.md "Tests to run")
- [ ] All new scripts compile: any level whose characters stop moving = a compile error (script log says which).
  Most likely spots: the new functions in Guard.sdl (hitman_oneliners, guard_curses, guard_chat), Tzun's poison
  cut sequence state, Ivan, the trainer's MissionControl (training_tips).
- [ ] `test_poison_cut.py`: measure the poison cut sequence's length, then tune `rr_poison_cut.DELAY1` / `GAP`.
- [ ] First: `tools/re/compile_check.py <level> --errors` (A2's first run: every Guard-derived NPC in C1_4 / C2_1 /
  C4_1 had no AI; `hitman_oneliners` is off until this shows Guard.sdl compiling with it - re-cutcontent.md "First run").
- [ ] `test_training_tips.py`: the tips now go to the HUD info box through a training dummy (the subtitle line stayed
  empty). Are they readable there, not cut? Then with c47menu: `[TrainingTips] Seen=` fills in; a second visit shows none.
- [ ] `test_hitman_oneliners.py` + one fight by hand: is `RRQUIPKILL <owner> <hitman>` the same two numbers (= the
  after-kill quip can work)?
- [ ] `test_ivan.py`, `test_waiter_chat.py`, `test_guard_chat.py`, `test_intro_lines.py`, `test_small_lines.py`,
  `test_dialog_variants.py`, `test_guard_curses.py`, `test_dog_lines.py`, plus the regressions (`test_dinner.py`,
  `test_leehong_voice.py`, `test_free_speech.py`, `test_escort.py`).
- [ ] Lean double tap: the timing window (re-weapons' test_lean.py) - the Lean tip says "tap, then press again and hold".
- [ ] Attract demos: record them (see below), then leave the main menu idle and check a demo plays.

## 2. Owner decisions / listening (no code can settle these)
- [ ] **Listen**: C4_2 `Jaguar/1` (4 lines), C1_4 `Lei/KilledMadame` (3), C1_4 `BasementGuard/Password` +
  `NoPassword` (5), C3_1 `Dentist/4` + `/8`, C5_2 `Clone/1-3`, C5_1 `Doctor/1-2` openers: their subtitles say
  "RESOURCE DEPRECATED!". Worth keeping? If yes, give the text and they can be wired like the others.
- [ ] **Listen**: C5_1 SWAT speech (`SwatOfficer/ShowID`, `Walkie`, `Yell`) vs the SWAT's own barks (SwatContact,
  SwatNeutralized, ...) - the same recordings? If not, they can be added.
- [ ] **Decide**: where 47's 30 s `IntroSpeak` monologue plays (new game, before C0_1 or C1_1? the main menu?).
- [ ] **Decide**: the C1_4 basement password scene (plan P4 in re-cutcontent.md) - worth 2 sessions after listening?
- [ ] **Listen + tune**: 47's combat one-liners (`hitman_oneliners`, off for now - see above): too often / too cheesy? (`hitman_pain_voice` is
  off until you check whether 47 already grunts when hit.)
- [ ] **Review**: training tip texts in tasks/notes/training-tips.md (the (?) lines: pad hold-A context menu, the
  laptop's I key, the saves wording).
- [ ] **Mellow Fighting** as death music: render `Music/Romania/Mellow Fighting.sgt` to a WAV with any DirectMusic
  player and drop it in as the death jingle, or keep the current jingle.

## 3. Needs a game slot to make (data, not code)
- [ ] Attract-mode demos: in each playlist level press Shift+<n> to record Demo<n> (C0_1 1, C1_1 1, C1_4 4, C2_1 1,
  C2_2 2, C3_1 1, C3_1 laptop 2, C4_1 1, C5_1 1; tools/rr_demos.py PAIRS), copy the `<level dir>\DemoN.rec` files
  to `mod/assets/demos/<level dir>/`; the build ships them (feature `attract_demos`).
- [ ] Training tips with the controller: needs the controller branch merged (`training_tips.rs` tt_input_pad = LAST_PAD).
