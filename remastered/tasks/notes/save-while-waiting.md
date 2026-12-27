# save-while-waiting (12-25): a character waiting for a scene no longer keeps saves off

## The fault
C4_3 could not be saved at all (F5, the F6 screen, autosave) until 47 went inside the mansion. saves.rs `scene_busy`
(owner decision 12-03, saves-design-v2.md section 6: "no saving during a dialog or a cut sequence") refused every save:
the drug lord's START state is `DrugLord.WaitForCutSeq` (DrugLord.sdl: SetStartState(WaitForCutSeq); he sits in his chair,
PlayAnimWait Sit_on_chair_01, and only on CheckInsideEnter - 47 inside the mansion - switches to InCutSeq (5 s sniffing)
and SniffCoke). The name contains "CutSeq", so the guard counted it as a scene going on. The player saw "Cannot save now".
saves-handoff.md had noted "C4_3 refused 60+ s" on 12-04 without the cause.

Measured (c47menu_sv_busy_who, a3-save-state probe): C4_3 blocked by Drug_Lord DrugLord.WaitForCutSeq at 2, 22, 43, 63 s;
C5_1 and C1_4: nobody blocks in the first 40 s.

## History of the guard (do not undo)
- ee03b21a (12-03): no save while any living character's state names Dialog / CutSeq / Cutscene / CutScene (owner).
- 9b041ef5 (12-04): + sLeaveCar (C1_2 passengers: a load there never ended the wait).
- cc011361 (12-05): passive .WaitOnDialog / .WaitForDialog exempted (C5_1 patients idle there all mission).

## The change (one rule, sv_pure.rs busy_state)
A state whose own name (after the last '.') starts with "Wait" is a passive wait and never keeps saves off; everything
else as before. Every such state on the 13 levels that matches one of the words (stock scripts, FRESH install):
| level | state | what it does | talk / scene in it? |
|---|---|---|---|
| C4_3 | DrugLord.WaitForCutSeq (start state) | sits in his chair; handlers only; CheckInsideEnter -> InCutSeq | no |
| C5_1 | Madman.WaitOnInitDialog | FreakOut loop, sleeps 6-10 s while 47 within 6 m (Greeting / RequestTalking commented out), Resume | no |
| C5_1 | Madman.WaitOnDialog (already exempt) | FreakOut loop + sleep while 47 close (RequestTalking commented out) | no |
None stays refused. InCutSeq (the sequence playing) still refuses. Not changed: Dialog / CutSeq / ... states, sLeaveCar.

## Tests
- sv_pure unit tests (test_plugin_units.py): the three waits free; Madame.Dialog, InCutSeq, DialogRun, PlayCutSeq_*,
  sLeaveCar, RunCutSequence, Waiter.Dialog (a SCRIPT named Wait*) still busy.
- test_saves_while_waiting.py (C4_3): F5 at ~20 s saves, the F6 screen saves, the autosave saves; F9: the drug lord
  still in WaitForCutSeq in his chair; 47 inside the mansion: InCutSeq / SniffCoke as without a load.
- test_saves_no_dialog_save.py: the Madam's Dialog and Lei's ladder cut sequence still refused.
- New test exports: c47menu_sv_busy_who (who keeps saves off), c47menu_sv_autosave_now (autosave due now).

## Results (12-25, this branch's plugin on a3-save-state's TEST install: build_mod was frozen)
- test_saves_while_waiting: PASS 9/9. ~20 s in: drug lord in WaitForCutSeq, nobody blocks; F5 saves (Quicksaved), the
  F6 screen saves, the autosave saves (Autosaved). F9 (load 7.7 s): still WaitForCutSeq, 0 cm from his seat. 47 into the
  mansion's CheckInside box (Characters/OutsideDrugLordOffice, from 5 m outside it): InCutSeq then SniffCoke, as without
  a load. (Teleporting 47 next to him never fires the box: it needs an entry from outside.)
- test_saves_no_dialog_save: PASS 6/6 (the Madam's DialogRun and Lei's CutSeq_Ladder still "Cannot save now").
- sv_pure units PASS, lint_tests 0 unexplained, test_lint_plugins PASS.
- Not run: the C5_1 Madman in WaitOnInitDialog (needs 47 within 6 m of him; the rule and the reading cover it).
