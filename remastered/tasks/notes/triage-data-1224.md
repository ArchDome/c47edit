# Triage 12-24: laptop previews, brothel patdown, C5_1 SWAT script errors (branch triage-data-1224)

## 1. Syringe (i) preview empty on every laptop but C5_1
- Cause: `PoisonInjection_Hires` exists in the stock C5_1 laptop only. `rr_laptop_hires.add_hires` runs before the syringe's
  item group is imported and copies models only for the weapons the stock laptop lists, so it never saw the syringe.
- Fix: `add_hires(..., extra=("PoisonInjection",))` from build_mod when `syringe` is on. The donor order for the stock weapons
  is unchanged (extras do not count in it: playtest 003's grip texture depended on the donor).
- The Minigun on C2_2 / C4_3 stays empty: no stock laptop has `Minigun_Hires` (the test allows it).

## 2. Brothel doorman
- `rr_patdown.CONFISCATE` + PoisonInjection. test_patdown now gives 47 a syringe and checks it is taken (accept) / kept (walk away).
- Distances: `GetDistanceToObject` answers in metres. 350.0 / 150.0 are now 3.5 / 1.5; the pimp steps up before the search.

## 3. C5_1 "Irregular runtime error" x3
- Not the SWAT's own line: Dr. Kovacs's `Dialog.Leave()` (Std/being.sdl DialogRun). tools/scratch/triage_swat.py puts a print
  before and after every Dialog call: the three errors come between "> Dialog.Leave" and "< Dialog.Leave" of his script.
- The contact in the test is in Kovacs's office, so his talk with 47 starts at the same moment. The squad then searches the
  spot and calls "Give yourself up!" (swat_yell) twice while the talk runs.
- `V=noyell` (the yell commented out, all else the same, same times): no error. With the yell: 3 errors, 3 runs of 3.
- Why (read in gsc.dll, not traced live): RRSay called Dialog.SetActorA(me) / SetActorB(0). The runs fit one set of actors shared
  by all scripts; Leave (0fbf2adb) reads actor B (+0x81) without a check. ShowText (0fbf2f89) plays voice + subtitle
  with fewer than two actors.
- "DialogScript.cpp:460 Not in dialog mode" is stock: DialogRun leaves, then ProfAss's DialogEnd leaves again. It is there
  without the yell too, and the test does not judge it.
- Fix: RRSay says nothing while 47 is in a dialog (scene int HitmanDisabled), never clears actor B, and does not remove a
  dialog's text.
- **Same pattern elsewhere, not touched:** rr_patdown, rr_trespass, rr_free_speech, rr_small_talk, rr_guard_chat, rr_ivan, rr_voice,
  rr_door_guard, rr_clone_orders, rr_cut_chats all call SetActorA / SetActorB(0). Any of them speaking during another
  character's dialog can break it the same way.

## 4. A cut-short ID check blocked the squad for good
- TeamCtrl's bRRIdBusy was cleared by RRIdDone only. RRIdStop (SwatBase) now sends RRIdDone 4 when the checking man dies, takes
  cover or attacks. Test: test_c5_swat_ids `killed` (death only; cover and attack are not tested).
  The case first killed the man from outside (`kill`): his script ran on and nothing was proven. Now he gets the engine's own
  Msg_InstantDeath. Red (`--nostop`, 16:06): no RRIdDone, bRRIdBusy still 1 at his death. Green (16:02): RRIdDone 4, bRRIdBusy 0.

## 5. Other in-world lines that clear the dialog actors
Source: tools/scratch/tr_actors.py over all 12 built levels (C0_1 has none) against the clean install. The shipped scripts never call SetActorB(0):
every line below is ours. "Camera dialog" = a script in that level still opens a real dialog, so the two can overlap.

| File, function | Levels | Camera dialogs there | What it does during another man's dialog |
|---|---|---|---|
| rr_small_talk RRBark (Guard.sdl) | all with Guard.sdl | C1_3 C1_4 C2_1 C3_1 C4_1 C4_3 C5_1 | actor B emptied, line over the dialog, RemoveText. Needs 47 within 2.5 m of that guard |
| rr_guard_chat RRChat | C4_1 | Indian chief | actor A or B emptied, RemoveText always. Leaves the second guard as actor B |
| rr_free_speech RRSpeech | C1_1 C1_2 C1_4 C2_1 C2_2 C3_1 C4_1 C4_3 | C1_4 C2_1 C3_1 C4_1 C4_3 | actor B emptied; a second RemoveText in the short version |
| rr_trespass RREscortApproach, RRShootSmith | C1_4 | bartender, chef, madame, others | sets the actors, then waits for its turn: the actors are changed long before the line |
| rr_door_guard RRDoorSay, rr_patdown RRPatSay | C1_4 | same | same order as rr_trespass. RRPatSay must talk with 47's controls off (the search): a HitmanDisabled check there would mute it |
| rr_voice RRTaunt, RREscape | C1_4 | same | actor B emptied; in a fight or after the poisoning |
| rr_waiter_chat, rr_poison_cut | C1_4 | same | actor A or B emptied; poison_cut runs in a cut sequence with the controls off |
| rr_ivan RRIvanSay | C2_1 | bartender, stripper, Ivan | actor B emptied |
| rr_cut_chats RRBarPoll | C3_1 | hotel staff | actor B emptied; 47 within 3.5 m of the barman |
| rr_clone_orders RRCloneSay | C5_2 | none | actor B emptied, RemoveText always |

Proven harmful: only the SWAT line (section 3, fixed). None of the lines above has been seen to break a dialog, so none is changed.
RRBark is the likeliest (seven levels). Draft, NOT in the build: tools/scratch/bark_in_dialog.patch (RRBark checks HitmanDisabled)
and tools/scratch/bark_in_dialog.py (C1_3 bartender's dialog + a guard's remark; `--old` = expected FAIL). Its first `--old` run
(16:12) proved nothing: the dialog ended after 1 s, probably the test's own Esc, and no remark fell inside it. The Esc now comes
before the dialog. Next: `--old` must show the runtime errors; only then apply the patch, build, and run it without `--old`.

## Test results
After merging swarm-next and a full build (15:54):
- test_script_refs PASS, 0 open (rr_patdown's entry removed).
- test_laptop_previews PASS, all six pages; the syringe pictures of C2_1, C5_1 and C4_3 were looked at. The syringe's page has no
  description text beside the model (other items have one).
- test_c5_swat_search PASS (16:15), with "say skipped, 47 is in a dialog". Two of the wanted three runs in all.
- test_c5_swat_ids `killed`: red and green, section 4.
- test_c5_swat_lockup --heard PASS (16:55), --contact PASS (17:05). In both the point man says Yell/3S twice outside a dialog. With the
  yell forced (17:07, --heard, PASS): three yells, ShowText answers 3.00 s, HitmanDisabled 0. The tests are muted and showed no
  subtitle lookup for it, so the sound itself was not heard.
Before the merge: test_patdown PASS (12:51; red before: static check), test_c5_swat_search PASS (12:59; red before: 3 runs of 3).

## Open
Still to run after the merge, in this order (lines ready in tools/scratch/triage_open.txt):
1. test_c5_swat_lockup --stale, --spotted.
2. test_c5_swat_ids gun, orderly, walk, kovacs_found, patient, kovacs. `gun` must print RRSAY .../Yell/1S.
3. test_patdown on the merged build; test_c5_swat_search once more.
4. The RRBark draft (section 5).
Every game waited 4-9 minutes for a slot this afternoon, so these did not run. tools/scratch/triage_queue.sh runs lines
from tools/test-results/triage_queue.txt one at a time; tools/scratch/tr_tee.py keeps the full log of a run.
`tr_tee.py yell test_c5_swat_lockup.py --heard` with V=yell prints the yell's length from ShowText.
