# Scripted moments a save / load must keep (owner 2026-12-15)

Owner: "at the bare minimum key characters are not frozen or altered after a load" - e.g. C4_1 (Find the U'wa Tribe):
the captive on the bridge, once freed, runs back to the village to meet the chief.
Compiled from tasks/notes/walkthrough-c*.md (2026-12-15). Plan: one test per mission, `tools/tests/test_saves_moments.py <level>`:
trigger the moment, F5, F9, check the character's state / spot / that he keeps moving to the right place.

Already covered: C1_4 (test_saves_c1_4*, poison_dinner, staff), C1_2 generic (members, alert, doors, items, scene).
No dedicated test yet: C1_1, C1_3, C2_1, C2_2, C3_1, C4_1..C4_3, C5_1, C5_2. C5_1 is greyed out in the test profile.

| Level | Key moment | Names / states | Correct after a load |
|---|---|---|---|
| C1_1 | Red negotiator talk clock | RedDragon_ChiefNegotiator: Talking/Listening, fTalkStartTime 120 s -> Leave + fail | clock neither restarts nor skips |
| C1_1 | Helicopter | BlueLotusMember14_Heli WaitForAlarm (hidden), scene HelicopterController | hidden until Alarm; hunting keeps hunting |
| C1_2 | Car bomb | BombCar planted, BombCarIgnition remote held, bPlaceBomb 20 s | remote held; car still bombed; blows when the negotiator drives |
| C1_2 | Walk to the car | BlueLotusNegotiator, #bg0/#bg1, CarGuard: Msg_WalkToCar -> BackInCar (hidden) | seated + hidden, timers resume |
| C1_2 | Limo driver | LimoDriver patrol/Pissing loop x10 | loop resumes |
| C1_3 | Police chief | PoliceChief SitAndWaitForNegotiators (280 s) -> meeting 180 s -> GoToExit | seated, clock resumes |
| C1_3 | Red negotiator | RedDragonMember WaitForSignal -> P02 -> P04; frisked | same spot / stage |
| C4_1 | Captive on the bridge | IndianBrother: Captured -> (shot heard) cower 5 s, LookAround, Running to ChiefMeetPoint, scene Escaped=1; Tribe_Chief isBrotherFree | freed: at / running to ChiefMeetPoint; not freed: still Captured |
| C4_1 | Village idol cut sequence | ShowCutSequence, CutSequenceHasPlayed=1; Tribe_Chief WatchHitman | no replay; idol with the bodyguard |
| C4_1 | Delegation | Delegation_Officer, Delegation_Soldier_01..05 at guard points | at their points |
| C4_2 | Jaguar | Jaguar God: SneakToFood/Eating, bFoodSacrificed | same state |
| C4_3 | Ochoa + bomb | Drug_Lord hit counter; Bomb at BombPos -> BombRemote, plane shown | counter, remote, plane kept |
| C3_1 | Dentist route | Dentist (FritzFuchs) sauna/pool/booth/restaurant/casino, FritzFuchsPosition | same leg |
| C2_1 | Dancer / gang car / Ivan | Stripper, DutchGangmember01/02 (DriveToWarehouse), Ivan WaitForWarehouse 160 s | same stage, countdown resumes |
| C2_2 | Boris / nuke | Boris bNukeArmed, C2_2_Boris_Exit; nuke 240 s | route + countdown kept |
| C5_1 | Orderly doors | SP_Portier GotoSteelDoor / GotoLobby / WantToCloseInnerDoor | doors as saved |
| C5_1 | Kovacs + SWAT | Scientist_Assistant RunCutSequence -> ActivateSwats; Police SWAT Team #0..#11 | no replay of either cut sequence |
| C5_1 | Agent Smith | CIA_Agent_Madman: SitStonedOnChair -> RequestAntidote -> ShowWayToElevator -> ShowEntrance -> WaitForever | same stage; elevator up if he rode it |
| C5_2 | Clone release | Scientist iCurClone / iCloneWait / scan doors; Clone#0..#9 one per 50 s | cycle resumes, same counters |

## C5_1 elevator exploit (owner 2026-12-15)
47 can call the main elevator up himself and step out before the doors close: the car goes up without Agent Smith and
the hidden stairway under it opens (skips the agent). Owner: close the doors a little faster so he can't run out.
Pointers: walkthrough-c5_1.md:44-51,70-80 (ElevatorDoorPanel01, TriggerNextLevel in C5-2_SecretStairway),
re-elevator.md:15-24 (ZGEOM_ElevatorHouse +0x4c state 0 idle / 2 waiting for doors / 1 moving), plugins/c47menu/src/elevator.rs.
Door timing is not in the notes: read the C5_1 elevator / door script (tools/re/headless_runs/scripts/C5_1/).
