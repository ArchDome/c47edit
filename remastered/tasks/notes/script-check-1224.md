# Script check, 2026-12-24 (branch script-check-1224)

Every built level script (.sdl, 13 levels) compared with its clean original and read; no game run. What a machine can check is
in `tools/tests/test_script_refs.py` (checker `tools/gsc_check.py`, parser `tools/gsc_parse.py`).

## Fixed (red without, green with, in test_script_refs.py and in the game: see "Second round")

| Fault | How to meet it | Game test that would show it |
|---|---|---|
| `rr_hunt_ai.py`: the straight run turns the pathfinder off; a shot, running feet, a hit, a body or a call for help ended the run half way and the next state walked "...Wait" with it still off - straight into a wall or tree, and the wait may never end. Six Alert states and the disarmed man's run for his gun (`rr_disarm.py`) now turn it on first. | C4_1: lose a guard off the trail, then shoot or run near him while he runs straight at the last known spot | test_hunt_walls / test_jungle_chase with a shot during a "direct" leg |
| `rr_trespass.py` (C1_4): an escort cut short (shot, body, call for help, fight, drugged, strangled) left scene int RR_Escorter set. From then on no guard warned a trespasser, and small talk and the restaurant guards' warnings were off, for the rest of the level. Now let go in the hooks, and `RREscortStale` clears one that is past its time (RR_EscortUntil, 90 s). | C1_4 VIP corridor: get escorted, fire a shot, hide until calm, walk in again in the suit | test_escort: a gunshot during the escort, then a second visit must bring a new escort |
| `rr_trespass.py` RRShootSmith: the man went back to Guard with status 2 and the gun drawn; patrol, body and safe guards have their own Guard state that resets neither (deaf to steps and calls for help). | C1_4: let Smith run past a patrolling guard | test_smith_escape: status and weapon of the shooters 10 s after Smith is gone |
| `rr_ivan.py`: bRRAtDeal stayed true after he left, so a body reported to him on the way to the car or in it could restart SawDeadGangMember / LeaveDeal. | C2_1: Ivan leaves past a dead gang member | test_ivan: his state after LeaveDeal with a body reported to him (must stay LeaveDeal) |

## Not fixed: files of others

- `rr_patdown.py` (C1_4 pimp): `GeomObj.GetDistanceToObject(iRefHitman)` is compared with 350.0 and 150.0. The call answers in
  metres (all stock comparisons are 0.1 to 40), so walking 3.5 m off never counts as a no (leaving his box still does), and he
  does not step up to 47 before the search. Should be 3.5 / 1.5. Listed as OPEN in the test (printed, does not fail). Shown by: test_patdown, 47 stepping
  4 m back inside the box within 3 s.
- `rr_swat_ids.py` (C5_1): `bRRIdBusy` in TeamCtrl is cleared by RRIdDone only. If the checking man is killed, or leaves RRIdCheck for cover or an
  attack, RRIdDone never comes and that squad asks for no ID again. Clear it where TeamCtrl handles a member's death and in his
  TakeCover handler (send RRIdDone 4). Shown by: kill the man while he asks, leave, come back in the same disguise.

## Read only, not certain

- C4_3 DrugLord: RRSpeech in place of DialogRun keeps bDialogMode true for the whole line and swallows hits; in stock a hit ended the talk.
  47 shooting him in mid-sentence may do nothing. Shown by: shoot him 2 s into the talk, look at his hit points.
- C1_4 waiter chat / C4_1 RRChat cut short: no RR_SubOwner is set, so only the subtitle plugin takes the text off; RR_WaiterChat stays 1
  (the listener gives up after 12 s).
- RRSpeech, default branch of Msg_Sound: Dialog.RemoveText for every R&R sound type, may take off somebody else's line.
- Barks (RRQuip and the like) look at RR_SpeechUntil, not at a running dialog. An overlap needs a guard's bark during a cut-in talk.
- `rr_hunt_ai.py`: a comment says "at most 5" side points, the code allows 8.

## Nested native calls (Q62)

One rule fits every case seen, working and failing: the compiler has one signature under construction; an inner native call starts it
afresh, its own argument types stay, then its result is added. `Item.SetOwner(TrackLinkObj.Ref(), x)` and
`Com.SetSceneInt(s, Com.GetSceneInt(s) + 1)` come out right by luck; `Com.SetSceneFloat("x", System.GetTime() + f)` does not.
This is a model from the cases, not read from gsc.dll. Putting the inner result in a variable first is always safe.

## Second round, 12-24 (finished in the evening)

Every fix has a game test that fails without it (`--unfix`, `--stock` for the subtitles) on its own check line and passes with it.
Runs: Linux lane 1 (the game's own compiler and engine under Wine), full rebuild after merging swarm-next.

| Fix | Test | with the fix | without |
|---|---|---|---|
| straight run cut short: Alert.Attacked by a real hit, the other five states and RRFetchGun entered with the pathfinder off | test_jungle_chase --cut / --ways | PASS | FAIL, all seven stay off |
| escort cut short (C1_4) | test_escort | PASS | FAIL, no guard warns again |
| the men who shot at Smith | test_smith_escape | PASS | FAIL, 15 of 15 status 2, one gun left out |
| Ivan leaves past a body (C2_1) | test_ivan | PASS | FAIL, he turns back and says line 4 |
| a hit takes off only his own subtitle; the drug lord's stays while he talks on | test_taunt_subtitles | PASS | FAIL on both |

Also PASS: test_jungle_chase whole (8 of 8 directions), test_hunt_walls, test_script_refs, compile_check of all 13 levels.
After the second merge of swarm-next (aae89687) and a full rebuild, the runs with the fixes all PASS again (and the subtitle test's --stock FAILs again).
All in the lane, none repeated on Windows (its game slots were taken); a lane's PASS counts, the FAILs are each on the check named here.

What the tests had got wrong, so nobody trips over it again:

- Smith: "two men armed afterwards, with or without the fix". They are that way in the original: 14 of the 15 patrolling body guards
  have MayHolsterWeapon 0 in the level, their gun is drawn in the constructor and HolsterWeapon() does nothing for them. IsObjectArmed is
  no measure of it (3 for two of them, 0 for the other twelve with the gun drawn just the same). The test now judges what the fix claims:
  status 0 again for all 15, and the gun as it was before (the one man who may holster has it away again).
- Ivan: "read failed at 3510d0" was no crash. His LeaveDeal sends MSG_TerminateLevel, and a game started straight into a level quits
  when it is over; the test read its memory after that. (Exit code 0x80000003 = a breakpoint in the engine's own leak report on the way
  out, "At Exit ... bytes was not freed"; seen under Wine.) And `invisible 1` switches off everybody's sight, bodies included, so the
  test could not go red; it runs with god 1 only now.
- Straight run: a hit in AttackTargetNoPath does not end the run; only HuntTarget's straight runs end in Alert.Attacked.
  The other states the line was put into are entered through the script VM with the pathfinder off (ways_out).
- Subtitles: "drug" also matched ColumbianSoldier_02#druglordoffice; the hits went to him.
- test_hunt_walls cannot show fix 1 (C1_4 has ChaseDirect=1, no straight runs there): a regression run only.
- Drug lord ignoring hits while he talks: the original's own rule (bDialogMode, and his LeaveDialog is empty), not ours. New is only that 47
  can shoot meanwhile. Left alone; a decision for the owner.
