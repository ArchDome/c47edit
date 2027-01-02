# Mission clocks of the stock level scripts

What the clean level scripts time by themselves: who leaves when, what fails the mission without 47 doing anything,
and what an alarm changes. Read from the clean install's level scripts and the level's own script values (EnterDelay,
Delay ...), READ only. Described in our own words; only state, object and value names are kept for checking.
No game was run. Method and limits: NOTE.md next to this file.

How to read the tables
- "sure" = read straight from a script line or a level value. "guess" = the script does not give the number (a walk, an
  animation, a car's track length); the reason is in the row.
- Seconds are game time (the scripts' Sleep / WaitForEvent timeouts / System.GetTime). Slow motion stretches them.
- A state whose body reaches its end is run again from its top (the engine's loop; tasks/notes/basement-shift.md saw it).
- No level script reads the difficulty. Where the difficulty matters, it is in the engine, not in these clocks (our own
  switches, e.g. limo_wait, are not stock and not in these tables).
- "Alarm" below = what the script reacts to: a shot heard (sound type 1; a silenced shot is another type), being hit,
  a guard reporting 47 as a target (ReportNewTarget), or a level-specific alarm message.

## C1_2 (the limousine; the Blue Lotus negotiator)

People: `BlueLotusNegotiator` (the target), `LimoDriver`, `BlueLotusMemberCarGuard` (the car guard), two bodyguards
`BlueLotusMember#bg0` / `#bg1`, the Red Dragon door guards `RedDragonMember#door0` / `#door1`, the car `Car_05_Limo`,
the bomb's door `CarDoor`, the level control on the hero (`C1_2_MissionControl`).

| when | who / what | what happens | what it means for the player | alarm change | script / state | sure? |
|---|---|---|---|---|---|---|
| level start | limo | drives in along Track1 with the negotiator, driver, car guard and both bodyguards hidden inside | they are not in the street yet | a Red door guard killed or attacking 47 before the limo arrives sends Vehicle_DontStop: the limo will not stop | C1_2_Limo.sdl Drive1; C1_2_RedDragonMember.sdl OnDead / OnAttackTarget | sure (track time: guess, not in the script) |
| limo arrives + 1.5 s | limo | stops and starts its arrival film (CutSequence); goes to Parked. With Vehicle_DontStop it drives on along Track2 instead | DontStop: nobody gets out and the limo drives off; at Track2's end: mission failed | see above | C1_2_Limo.sdl Drive1 -> Parked / Drive2 | sure |
| film ends (CutSequence_End) | all five Blue Lotus men | shown, step out; the driver unlocks the car door for the bomb (MSG_ENABLEPLACEITEM) | the bomb can be placed from now on | - | C1_2_BlueBase.sdl sLeaveCar; C1_2_LimoDriver.sdl LeftCar | sure |
| film end, then his walk | negotiator | walks to TalkPosition, then the "target arrived" message | the meeting clock starts when the message shows | a shot heard, a hit or a guard's target report: he runs to the car at once (EscapeInCar, below) | C1_2_BlueLotusNegotiator.sdl Begin | sure (walk time: guess, path length) |
| film end + 15 s | driver | first pee: greets, walks to the spot `arrow1`, pees (3 pee animations, then 5 s), stops, walks back to his post | the chance to take his suit alone | attacked: the pee sound stops, normal guard reaction | C1_2_LimoDriver.sdl Begin -> Guard -> GoForAPiss -> Pissing -> StopPissing | sure for 15 s and 5 s; animation and walk times: guess |
| after each pee | driver | goes again after N rounds between Corner2 and Corner3 (1 s stop at each) before pee N+1; 10 pees at most, then he only walks his rounds | a growing gap between pees (1, 2, ... 9 rounds) | - | C1_2_LimoDriver.sdl Guard (numberofpisses < 10) | sure (round length: guess) |
| all the time | car guard | walks round the car: Corner0, 1, 2, 1, 0, 3, again and again | his round decides when the car door is free | 47 stepping into his box: he walks up and warns; the 4th warning (scene int Hitman_Warnings_Blue > 3) = attack | C1_2_BlueLotusMember.sdl Guard / WarnHitman | sure |
| arrival message + 600 s | negotiator | the meeting ends by itself (he waits up to 600 s for a bomb) | about 10 min at the talk spot | - | C1_2_BlueLotusNegotiator.sdl Guard: WaitForEvent(PlaceBomb, 600) | sure |
| then + 20 s | negotiator | walks to the car: tells bg0 / bg1 to get in, locks the bomb door, shows "target left", gets in (seat 4); then tells the driver and the car guard to get in | the bomb can no longer be placed; a 2-3 s shot window on his way to the door | - | C1_2_BlueLotusNegotiator.sdl Guard -> WalkToCar | sure |
| bomb placed | level control | 47 gets the remote, a short film plays; the driver (if 47 is within 8 m) and the car guard (if 47 is not in the driver's suit) attack after 9 s; the negotiator cuts the meeting short | the negotiator leaves 20 s after the bomb (or 20 s after he reaches the talk spot, if the bomb was already there) | the 9 s attack is the script's own alarm | C1_2_MissionControl.sdl MSG_PLACEITEM; C1_2_BlueBase.sdl WaitThenAttack; negotiator Guard | sure |
| bodyguard told to get in | bg0 / bg1 | wait EnterDelay (bg0 4 s, bg1 8 s), get in, hidden; after 100 s in the car each one tells the car to go | a slow back-up: the car goes even if the driver and car guard are dead | hearing the explosion: they stop and attack 47 if they see him | C1_2_BlueBase.sdl WalkToCar / BackInCar / OnBackInCar; level values EnterDelay | sure |
| driver told to get in | driver | gets in (seat 1); 8 s after he sits the car goes | - | - | C1_2_LimoDriver.sdl OnBackInCar (Sleep 8) | sure |
| car guard told to get in | car guard | gets in (seat 8); 4 s after he sits the car goes. If the driver is dead: looks round, and if 47 in the driver's suit is within 30 m he walks to him for up to 20 s; within 4 m he sees it is not the driver and attacks; else he gets in the driver's seat and goes 4 s later | usually the car guard starts the car; the driver's suit near the car is a trap once the driver is dead | - | C1_2_BlueLotusMember.sdl WalkToCar / OnBackInCar (Sleep 4) | sure |
| car told to go (Vehicle_Continue) | limo | drives Track2 | - | - | C1_2_Limo.sdl Parked -> Drive2 | sure |
| limo reaches the end of Track2 | limo | "target left the area" message, then mission failed (SetMissionStatus 0); the level control no longer lets the bomb go off | **mission failed** if the negotiator was inside and the car not blown up | - | C1_2_Limo.sdl Drive2 | sure (drive time: guess) |
| ALARM: shot heard, hit, or a target report, any time after the film | negotiator | EscapeInCar: locks the bomb door, "target left", gets in (seat 1) and tells the car to go at once | the limo leaves and the mission fails at Track2's end unless 47 stops it (bomb, or kills him on his run) | this is the alarm change: no 600 s wait | C1_2_BlueLotusNegotiator.sdl OnAttacked / ReportNewTarget / MSG_Sound -> EscapeInCar | sure |
| bomb goes off | limo | the car's explosion film; the men inside die; the limo marks itself blown up and will not fail the mission on Drive2 | the intended win | the others hear the explosion (attack if they see 47) | C1_2_MissionControl.sdl ItemActivateConfirmed; C1_2_Limo.sdl Parked (CutSequence_Start) | sure |
| 47 into the restaurant | Red door guards | attack at once (box InsideRestaurantBox); elsewhere they warn twice, the 3rd time attack (scene int Hitman_Warnings_Red > 2); in the Red Dragon suit: attack | - | attacking 47 before the limo arrives also stops the limo from parking (row 1) | C1_2_RedDragonMember.sdl WarnHitman / CheckInsideEnter | sure |

## C1_1 (the two negotiators in the temple park)

People: `RedDragon_ChiefNegotiator` (the target), `BlueLotusNegotiator`, the Blue Lotus guards (`BlueLotusMember*`: gate,
park, stairs, patrol, the men in the cars), the gunner `BlueLotusMember14_Heli` in `Helicopter_01`, the cars
`Limo01/Car_05_Limo1` (Blue's) and `Limo02/Car_05_Limo2` (Red's).

Check against the known: it holds, with two details. (1) The 120 s are measured from just after the bows at the talk spot
(not from the level start), and he only looks at the clock at the end of one of his own talking gestures; while he listens he
waits for Blue's turn to end. So he leaves at 120 s plus up to one talk / listen turn (a few seconds; animation lengths:
guess). (2) The mission fails when he is seated in Limo02 (right after EnterCar returns), not when the car drives; the car
does not drive away in the script at all.

| when | who / what | what happens | what it means for the player | alarm change | script / state | sure? |
|---|---|---|---|---|---|---|
| level start | both cars | wait Delay, then ExtraDelay, then drive in: Car_05_Limo1 Delay 60 + ExtraDelay 0 = 60 s; Car_05_Limo2 Delay 60 + ExtraDelay 30 = 90 s | Blue arrives at about 60 s, Red (the target) at about 90 s plus the drive | a car whose check box sees 47 (CheckInsideEnter) skips the Delay and drives after its ExtraDelay only (car 1 at once, car 2 after 30 s) | C1_1_Limo.sdl Wait -> Drive; level values Delay / ExtraDelay | sure (drive time and which box: guess, level data / track length) |
| level start | helicopter gunner | hides the helicopter and sits, waiting for an alarm | no helicopter unless there is an alarm | see the alarm rows | C1_1_BlueLotusInHeli.sdl WaitForAlarm | sure |
| car arrives, its film ends | guards in the car | appear and go to their posts | more guards in the park after each car | - | C1_1_BlueLotusMember.sdl InCar | sure |
| car 1's film ends | Blue negotiator | walks to his talk spot, tells Red he is there, then waits for Red | - | - | C1_1_BlueLotusNegotiator.sdl Begin | sure (walk time: guess) |
| car 2's film ends | Red negotiator | sets the shared value RedHasArrived = 1, walks to PosNegotiatorRed, calls Blue over, waits for Blue if Blue is not there yet | from now on the park guards attack 47 inside the park on sight instead of warning | RedHasArrived is what makes the gate and park guards shoot first | C1_1_RedDragonNegotiator.sdl Begin | sure (walk time: guess) |
| both at the spot | both negotiators | bow (Red 0.4 s after, then 1 s pause), then the talk clock starts | the shot window opens | - | C1_1_RedDragonNegotiator.sdl Begin (fTalkStartTime) | sure |
| talk start + 120 s (+ up to one turn) | Red negotiator | ends the talk, tells Blue, bows, 2 s, goes to Leave | about 2 min for the shot | - | C1_1_RedDragonNegotiator.sdl Talking | sure (the turn length: guess) |
| then | Red negotiator | walks to Limo02 and gets in (seat 8), hides, sends mission failed (SetMissionStatus 0) | **mission failed** the moment he sits | - | C1_1_RedDragonNegotiator.sdl Leave | sure (walk time: guess) |
| talk ends | Blue negotiator | 1.5 s, bows, walks to Limo01 and gets in, hides | no effect on the mission | - | C1_1_BlueLotusNegotiator.sdl ConversationDone / ReturnToCar | sure |
| ALARM: Red attacked, a body found by him, a HelpMe from any Blue Lotus guard, or Blue dead / fleeing | Red negotiator | calls for help, tells Blue to flee, runs to Limo02, gets in (seat 8), hides, sends mission failed | **mission failed** as soon as he sits, at any time after his film | the alarm replaces the 120 s talk by a run to the car | C1_1_RedDragonNegotiator.sdl OnAttacked / HelpMe / Flee -> Flee | sure |
| Red dies | Blue negotiator | told to flee: alarm (HelpMe, helicopter), runs to Limo01, hides | the helicopter comes | this is an alarm | C1_1_RedDragonNegotiator.sdl OnDead; C1_1_BlueLotusNegotiator.sdl Retreat | sure |
| ALARM: a Blue Lotus guard attacked or attacking 47, or the Blue negotiator attacked | guards | tell the helicopter "Alarm"; at most once in 20 s a guard also calls three helpers to him (HelpMe, shared value HelpNeeded = 3) | HelpMe also reaches Red: it fails the mission if he is still alive | 47 on a roof (height above 3 m): the guards run to the nearest fire stairs and watch them (10-20 s, then move again) | C1_1_BlueLotusMember.sdl Alarm / OnAttackTarget / GuardStairs | sure |
| on the helicopter's Alarm | helicopter | shows, "helicopter coming" message, flies its waypoints; when 47 is seen within 55 m the first time its film plays, then it fires bursts every 2 s while 47 is in its view (within 25 m and 55 degrees); lost him: hovers up for 15 s, then searches again | a hunter that stays for the rest of the level | - | C1_1_BlueLotusInHeli.sdl SearchForHitman / AttackHitman / SearchForHitmanNearby | sure |
| 47 near a gate | gate guards | warn once in 10 s at most (shared LastWarnTime); outside the park 3 warnings, then attack; inside the park 2 "get out" warnings, then attack; stepping into a gate box again after a warning = attack | - | after RedHasArrived, 47 inside the park and warned once = attack on sight | C1_1_BlueLotusMemberGate.sdl WarnHitman / CheckInsideEnter | sure |
| 47 in the park | park guards | before RedHasArrived: 2 warnings (10 s apart at least), then attack; after it: attack at once | the park is open for warnings only until Red arrives | - | C1_1_BlueLotusMemberPark.sdl WarnHitman | sure |
| 47 on the stairs | stairs guard | one warning, the second time attack; if he cannot get within 15 m of 47, he raises the alarm | - | his alarm brings the helicopter | C1_1_BlueLotusMemberStairs.sdl WarnHitman / WalkToHitman | sure |

## C1_3 (the restaurant meeting; the police chief)

People: `PoliceChief` (the target; he, `RedDragonMember` and `BlueLotusMember` each tell the hero at the start that they
have to die), `FrontDoorGuard` / `FrontDoorGuard2`, `BackDoorGuard`, `PatrolGuard1` / `PatrolGuard2` (inside),
`StreetGuard1` / `StreetGuard2` (plain street patrols), `AsianBartender` (the toilet key), `AsianChef`. The level list
`DelayNPCMessages` passes the "meeting cancelled" message on after a delay (the delay is level data: not read here).
Not a clock: the stock scripts of the street people (C1_3_Neutral, C1_3_Pedestrian) have their "cover blown, mission
failed" lines commented out; they do nothing of that kind.

| when | who / what | what happens | what it means for the player | alarm change | script / state | sure? |
|---|---|---|---|---|---|---|
| level start | chief, guards of the meeting, both negotiators | all hidden, waiting | 60 s of a quiet street | - | C1_3_Guard.sdl WaitForStartSignal; C1_3_RedDragonMember.sdl / C1_3_BlueLotusMember.sdl WaitForSignal | sure |
| level start + 60 s | chief and the meeting's guards | appear ("targets have entered the area"); the chief calls both negotiators, walks to PoliceStart2, then into the restaurant (PoliceChef-P03); the guards take their posts; the two inside patrols space themselves about 24 s apart | the meeting begins | - | C1_3_Guard.sdl WaitForStartSignal (sleep 60) -> StartNow; C1_3_PoliceChief.sdl GoToRestaurant; C1_3_PatrolGuard.sdl OnPathRequest / WaitThenPatrol | sure (walk times: guess) |
| chief inside (P03) | chief | if the bartender is a dead body: the meeting is cancelled and he leaves; then he checks the toilet if its door is locked, and throws out a 47 found there | killing the bartender before about 60 s + his walk fails the mission by itself (row "chief leaves") | - | C1_3_PoliceChief.sdl CheckForBartender / CheckToilet | sure |
| negotiators called | Red / Blue | appear, walk to their P02 spot, are strip-searched by the front door guard on the way in (10 s at the search spot), then sit at their P04 chairs and tell the chief | - | seeing 47 armed: that negotiator hurries out (mission 3) | C1_3_RedDragonMember.sdl GoToMeeting / GetStripped / NormalAtRestaurant / SitAtTable; same for Blue | sure (walks: guess) |
| chief sits (P04) | chief | waits for both negotiators, at most 280 s | - | 47 in the restaurant not in a Red / Blue suit: he gets up and throws him out (talk, then a film that puts 47 outside); in such a suit with a weapon: he attacks 47 | C1_3_PoliceChief.sdl SitAndWaitForNegotiators | sure |
| chief sat + 280 s, a negotiator still missing | chief | gives up and leaves (row "chief leaves") | **mission failed** if a negotiator never comes (e.g. killed on the street) | - | C1_3_PoliceChief.sdl SitAndWaitForNegotiators -> GoToExit | sure |
| both at the table | chief | the meeting: 180 s (he checks each second) | about 3 min with all three seated | 47 walking in: as in the row above | C1_3_PoliceChief.sdl AttendMeeting | sure |
| negotiator sat + 300 s | Red / Blue | get up and leave even if the meeting has not ended | a back-up limit | - | SitAtTable (300 s) | sure |
| meeting end (180 s) | chief, then Red / Blue | the chief ends the meeting and leaves; the negotiators get up and leave | - | - | AttendMeeting -> GoToExit; SitAtTable -> GoToExit | sure |
| chief leaves (any reason) | chief | walks to PoliceStart1, hides, "the chief has left" message, tells the hero the mission failed (MSG_C1_3_MissionFailed) | **mission failed** when he gets there alive | - | C1_3_PoliceChief.sdl GoToExit | sure (walk time: guess; what the hero does with the message: engine, guess = fail) |
| Red leaves and is out of the scene | Red Dragon negotiator | walks to RedDragon-P01, hides; once he is out of the scene box while leaving: "Red Dragon has left" and mission failed | **mission failed** if he leaves alive (Blue leaving alive does not fail it in the script) | - | C1_3_RedDragonMember.sdl GoToExit / C1_3_RedOutOfScene / ShowMissionFailed | sure |
| ALARM: a guard gets a target report, or attacks | meeting guards | cancel the meeting flag and tell the hero "meeting cancelled" | - | the chief's own target report does the same | C1_3_Guard.sdl ReportNewTarget / OnAttackTarget | sure (the hero's answer: engine, guess) |
| ALARM: 47 seen climbing (within 3 s of the climb) | inside patrols | send the "cancel mission" message through DelayNPCMessages and attack 47 | after the list's delay the chief leaves: **mission failed** unless he dies first | the back door guard attacks too | C1_3_PatrolGuard.sdl Patrolling; C1_3_BackDoorGuard.sdl sHitmanClimbing | sure (delay: level data, not read) |
| on "cancel mission" | chief, Red, Blue, bartender | the chief leaves at once; Red and Blue leave; the bartender tells the hero "meeting cancelled" | **mission failed** when the chief or Red gets out | - | C1_3_PoliceChief.sdl CancelMeeting; SitAtTable MSG_1_3_CANCELMISSION | sure |
| ALARM: Red / Blue shot at, hit, finding a body, panic, or seeing 47 armed | that negotiator | runs (not walks) to his exit | Red running out = **mission failed** | this is the alarm change for them | C1_3_RedDragonMember.sdl ActionOnShotImpact / ActionOnAttacked / ExamineBody / PanicRunForHelp / ObjectVisible | sure |

## C1_4 (Lee Hong's headquarters; the safe, the jade figure, the CIA agent)

People: `TriadLeader` (Lee Hong, script C1_4_LeeHong), `ZunTheBodyguard` (C1_4_Zun), the CIA agent (C1_4_CIAAgent),
the herb shop owner (C1_4_HerbShopOwner), Lei at the brothel (C1_4_Lei), the chef (C1_4_Chef), the safes (C1_4_Safe),
the jade figure (C1_4_JadeFigure), an unseen guard leader (C1_4_PatrolGuardLeader), the alarm guards (C1_4_AlarmGuard and
the scripts built on it), the restaurant guards (C1_4_RestaurantGuard), the HQ guards (C1_4_TriadLeaderGuard), the
hero's control (C1_4_Hitman).
No clock in this level ends the mission by time alone: nobody leaves the level. The clocks are short reaction timers.

| when | who / what | what happens | what it means for the player | alarm change | script / state | sure? |
|---|---|---|---|---|---|---|
| level start | jade figure | placed at random in one of 4 safes (brothel, VIP, guards' quarters, storage) and hidden | the right safe differs each run; the CIA agent tells which | - | C1_4_JadeFigure.sdl SetLocation (scene int SafePosition) | sure |
| level start | Lee Hong | placed at random on one of his 3 HQ spots, then walks between them for ever; he carries a hidden letter | his HQ round | he attacks 47 on sight while in the HQ, and on a bullet impact near him | C1_4_LeeHong.sdl StartingPoint / Idle | sure |
| level start | Zun | walks a round of 4 HQ spots | - | attacks 47 on sight while in the HQ | C1_4_Zun.sdl Nothing | sure |
| any time | CIA agent dies (also by any hit while still held: he dies at once) | "agent terminated" message, mission failed, and a mission time-out of 120 s is asked for | **mission failed** | - | C1_4_CIAAgent.sdl OnDead / ActOnProjectileHit | sure (what the 120 s does: guess, engine side; likely the time before the failed mission ends) |
| any time | herb shop owner dies | the same: mission failed, 120 s time-out | **mission failed**; he also holds the poison | - | C1_4_HerbShopOwner.sdl OnDead | sure (120 s: as above) |
| jade given to the herb shop owner (talk ends) | herb shop owner | puts the poison on the table, sends Lee and Zun to dinner, sends the chef to the stove | the dinner route starts now, not at a time | - | C1_4_HerbShopOwner.sdl DialogEnd -> PlacePoisonOnTable | sure |
| dinner order | Lee Hong, Zun | jump to a spot outside the restaurant, walk to their chairs and sit for ever | Lee out of his HQ; Zun's HQ sight attack is off | - | C1_4_LeeHong.sdl / C1_4_Zun.sdl WalkToDinner | sure (walk time: guess) |
| dinner order | restaurant guards | walk to their post, wait until 5 s have passed since the order, then guard the doors; 47 seen inside (not in their suit) is warned (at most one warning each 2 s; 3rd = attack, scene int Hitman_Warnings > 2); after a warning, 3 s then they throw him out | 47 must not be in the restaurant in his own clothes after the order | - | C1_4_RestaurantGuard.sdl GoToDinner -> ThrowHitmanOut / WarnHitman / DialogEnd | sure |
| 47 in the kitchen in the wrong clothes | chef | warns; after each warning waits 10 s, and if 47 is still inside warns again; after the 3rd the 4th time sends the level alarm (C1_4_Alarm) | 3 chances of 10 s to leave the kitchen | the chef's helpers (name chef_hlp) run at 47 and attack | C1_4_Chef.sdl DialogEnd / ThrowHitmanOut / ChefAttackHitman; C1_4_AlarmGuard.sdl C1_4_Alarm | sure |
| soup served with poison, Zun at the table | Zun | poison film; Lee is put back in his HQ; Zun is dead; 47 gets Zun's pistol; the level alarm is sent | Lee is home again after this route | restaurant guards: 5 s stand-off, then run to their after-poison spot and patrol | C1_4_Zun.sdl PlayCutSeq_PoisonZun; C1_4_RestaurantGuard.sdl WaitThenAttack | sure |
| wrong safe, or no combination | safe | sends the level alarm | - | the guards of that safe's area (names sf_strg / sf_vip / sf_guard / sf_Brothel) show "safe alarm" and run at 47 | C1_4_Safe.sdl OpenDoorFailed; C1_4_AlarmGuard.sdl | sure |
| a guard finds a body | alarm guard | the first one (shared value RunningToHQ) runs to the HQ and locks its door, "HQ locked" (if Lee lives); all guards turn tense (C1_4StandTense); a guard with no path (roof / brothel / guards' quarters) runs to a balcony and waves, and a relay guard (name stafet) carries it on | one body = the HQ door locked | the HQ guards draw and run their rounds | C1_4_AlarmGuard.sdl OnEndExamineBodyExtra / RunWarnLee / RunGQBalcony | sure (run time: guess) |
| Lee dies + 20 s (checked every 10 s: 20-30 s) | guard leader | locks the HQ door (the "go look for Lee" message has no listener: its handler is commented out) | the way out through the HQ closes 20-30 s after the kill | - | C1_4_PatrolGuardLeader.sdl Idle (fDeltaGoLookForLeeTime 20) | sure |
| Lei leads 47 (room or ladder) and he falls behind | Lei | waits up to 20 s for him within 4 m, else goes back to her spot | 20 s to catch up | panic: she runs to her room or the backyard, then waits for 47 within 3 m in her sight | C1_4_Lei.sdl EscortHitmanToRoomWait / EscortHitmanToLadderWait / PanicRunForHelp / WaitPanic | sure |
| 47 reaches the boat's exit box | hero control | only with all four done (jade, combination, safe location, Lee dead): mission status won and the boat film; otherwise the exit box is passed on without the film | the exit needs all four | - | C1_4_Hitman.sdl PlayCutSeq_Boat | sure |

## C2_1 (the strip joint, the gang car, Ivan at the warehouse)

People: `DutchGangmember01` (the car and strip-joint door guard, the gang leader), `DutchGangmember02` (his mate),
`DutchGangmember03`..`06` (at the warehouse), `Stripper`, `SleazyBartender`, `Ivan` (the Russian buyer), the gang car
`Car_02_DutchGang` (script C2_1_GangCar), Ivan's car (scene ref rCar_05_LimoWhite). Which of the three warehouses is used
is the scene int Warehouse, set outside these scripts (engine / level control).

| when | who / what | what happens | what it means for the player | alarm change | script / state | sure? |
|---|---|---|---|---|---|---|
| level start | gang leader, mate | stand at the strip joint; the leader keeps its door shut to anyone not in a gang suit (warnings, the 4th = attack) | the gang car sits at the strip joint; Ivan and his car are hidden | - | DutchGangMemberGuard01.sdl Guard_StripJoint / NoEntryDialog | sure |
| every 2 s | gang car | checks whether 47 carries the GPS transmitter and offers "attach" (or "take back" once attached) | attaching completes the objective GangCar and plays a short film | attaching or taking it back while the leader sees 47: he reacts (AttachTransmitter) | GangCar.sdl WaitForTransmitter / TransmitterAttached | sure |
| 47 talks to the stripper | stripper | after 47's talk she walks out to the leader and dances for him (the leader leaves the door open and watches) | the gang's departure clock only starts through this talk; nothing in the scripts starts it otherwise | - | Stripper.sdl DialogEnd (1) -> ServiceGangMember | sure |
| her dance ends, or 30 s after he starts watching | gang leader | calls his mate, both get in the gang car and drive to the chosen warehouse, then walk to their posts | the transmitter must be on the car before this | - | DutchGangMemberGuard01.sdl WatchStripper (timeout 30) -> DriveToWarehouse -> ExitCar | sure (drive time: guess) |
| any time the leader or his mate is away from the warehouse | gang leader / mate | killed, hit, or attacking 47 there: the mission is marked failed | kill them only at the warehouse | - | DutchGangMemberGuard.sdl SetStatus (InWarehouse false) | sure |
| stripper killed before her dance is done | stripper | mission marked failed; the level ends 120 s later (MissionTimeout 120) | do not kill her early | - | Stripper.sdl OnDead | sure (what the engine does with the 120: guess, level end) |
| all six DutchGangmember dead | Ivan | 10 s, "Ivan in three minutes"; 10 s, "get the tracking device"; 110 s, "Ivan in one minute"; 30 s; then drives in | **160 s** from the last gang death to his car starting (the messages say 3 min) | - | Ivan.sdl ActorDead count -> WaitForWarehouse | sure (drive time: guess) |
| Ivan at his warehouse spot | Ivan | waits at most **60 s** for 47 to be seen; seen: walks to 47, talks, the money film, takes the suitcase (objective Ivan done) | not seen within 60 s: he leaves with nothing | - | Ivan.sdl CompleteDeal (sleep 60) / CompleteDealWithHitman / DialogEnd | sure |
| Ivan leaves | Ivan | gets in, drives, about 10 s of riding (100 x 0.1 s), then the level ends: won if his suitcase holds the tracking device, else **mission failed** | the device must be in the suitcase he is handed | - | Ivan.sdl LeaveDeal | sure |
| ALARM: Ivan hit, killed, or attacking 47 | Ivan | mission failed, the level ends 10 s later; killed also marks objective Ivan undone | Ivan must never be touched | this is the alarm change for Ivan | Ivan.sdl OnAttacked / OnDead / OnAttackHitman | sure |
| Ivan sees a dead gang member | Ivan | would walk to the body, show a message and leave (fail) | the check asks "already looking" the wrong way round (a double not), so this reaction likely never starts | - | Ivan.sdl ObjectVisible -> SawDeadGangMember | guess (the flag logic reads as never true; only a game shows it) |

## C2_2 (the ship: Boris, Ivan, the bomb)

People: `Boris` (the target), `Ivan`, Boris's two bodyguards (BodyGuard.sdl), the crew (Enemy.sdl, 26), snipers (8), the
engine crew (MachineCrew.sdl, 4), the captain, dogs. The bomb's timer is the level object `TimerBox` (Boris's
CSNukeExplode); Boris's getaway car waits at `Pos_Open_Door`. Crew Delay values are all 0 (no delayed starts).

| when | who / what | what happens | what it means for the player | alarm change | script / state | sure? |
|---|---|---|---|---|---|---|
| level start | Boris | sets the bomb timer box to **240** (SetTimer); stands at BorisPos and does nothing else | there is no leave clock on this level: nobody leaves unless alarmed | - | Boris.sdl constructor / Guard | sure (what the timer box counts: engine, guess: 240 s) |
| ALARM: a crew man attacks 47, finds a body (not a dog's), or 47 enters warning box B | crew man | calls "AlertBoris" to everyone near; if 47 is out of sight he runs to Boris to tell him (warning "a guard runs to alert Boris"), then calls again wider | stop the runner and Boris may never hear it | this is the level's alarm chain | Enemy.sdl OnAttackTarget / OnEndExamineBody / AlertBoris / EnterWarningBoxB | sure (the reach number in the call: guess, a range) |
| Boris alarmed (AlertBoris reaches him, he sees 47, he is attacked or hunts) | Boris | arms the bomb (ArmBomb), waits for NukeArmed, tells Ivan and both bodyguards to leave the ship, runs (via the midpoint away from 47) to his car, shooting at 47 on the way; message "Boris is escaping" | the bomb clock now runs (timer box); Boris heads for his car | the whole change from the quiet level | Boris.sdl sArmNuke -> GoToCar | sure |
| 47 enters the engine room (EnterEngineRoom) | Boris; Ivan; engine crew | Boris waits **8 s**, then arms the bomb and runs as above; Ivan is upset and runs to his escape spot; the engine crew attack after 1 s if they see 47 | the engine room is an alarm by itself | - | Boris.sdl sWaitArmNuke; Ivan.sdl EnterEngineRoom; MachineCrew.sdl WaitAttack | sure |
| Boris reaches his car | Boris | asks the level to set off the car bomb: if the car bomb is armed (scene int CarBombArmed) he dies there; if not, "Boris has escaped" (BorisEscaped sent to 47's level control) | without the car bomb, his reaching the car = escaped (the level control decides the result) | - | Boris.sdl WaitInCar | sure (the result of BorisEscaped: engine, guess: mission failed) |
| Boris dies anywhere | Boris | tells everyone "BorisAlerted"; arms the bomb if it was not armed yet (ArmBomb2); tells 47's level control BorisKilled | killing Boris starts the bomb clock too | - | Boris.sdl OnDead | sure |
| crew told to leave (LeaveShip) | crew, bodyguards, snipers | run to their escape spot (snipers jump there) and stand; the captain and the engine crew stay | the ship empties once the bomb is armed | - | Enemy.sdl / BodyGuard.sdl / sniper.sdl sLeaveShip; Captain.sdl, MachineCrew.sdl LeaveShip ignored | sure |

## C3_1 (the hotel: the dentist Fritz Fuchs, the terrorist in the shower)

People: `Dentist` (FritzFuchs.sdl, the target), `DentistReceptionist`, the police guards (HotelGuard / HotelGuardExtra /
HotelGuardPatrol), the terrorist (Terrorist.sdl) and his door guards `Terrorist_Guard_01` / `_02`, the chef, the bellboys,
19 hotel guests. No script on this level fails the mission by itself; the target never leaves the hotel.

| when | who / what | what happens | what it means for the player | alarm change | script / state | sure? |
|---|---|---|---|---|---|---|
| level start | dentist | walks to the men's dressing booth, changes into a towel, **10 s**, walks to the sauna and sits; the sauna's turn handle is usable while he sits | the sauna window opens a little after the start | hit, fleeing or seeing a body: the handle is switched off | FritzFuchs.sdl GotoSauna / ValidateState | sure (walk times: guess) |
| in the sauna | dentist | 10 rounds of sauna animations, then gets up and goes to the pool | the sauna window lasts 10 animation rounds; talking to him starts the 10 rounds again | - | FritzFuchs.sdl InSauna | sure for the count; the length: guess (animation times) |
| in the pool | dentist | floats for **180 s** | strangled while floating: a drowning film, a quiet kill | - | FritzFuchs.sdl GotoPool (sleep 180) / OnStrangulate | sure |
| after the pool | dentist | back to the booth, into his coat, **10 s**, then the restaurant table: 10 eating animations, the restaurant toilet, then the casino: 10 rounds, the casino toilet, then the sauna again | a fixed round that repeats for the whole level | - | FritzFuchs.sdl GotoDressingRoom / InRestaurant / GotoCasino / InCasino | sure for the order and 10 s; the times: guess |
| 47 talks to the receptionist | dentist | StayPut: his current 10-round count starts again; in the pool he leaves it and goes back to the sauna | talking to her keeps him where he is longer | - | DentistReceptionist.sdl DialogEnd -> FritzFuchs.sdl StayPut | sure |
| dentist dies, not quietly | receptionist | calls four police men (PoliceExtra01..03, PoliceExtraChief), who jump to their backup spots | a loud kill fills the place with police; a quiet one in the sauna / pool (DentistQuietDead) does not | this is the level's alarm | DentistReceptionist.sdl ActorDead -> SummonGuards; HotelGuardExtra.sdl RequestBackup | sure |
| the terrorist sees 47 | terrorist | his two guards hunt 47; he begs | the terrorist never leaves his shower; no clock | a shot is not heard by him (deaf) | Terrorist.sdl Guard -> BegStart | sure |
| 47 as a bellboy passes the door guard | terrorist guards | guard 01 lets him in (steps aside, 1 s); guard 02 watches him for **20 s**, then throws him out (a film); stepping into the side or back part of the room throws him out at once | a 20 s window inside the room | - | TerroristGuard01.sdl DialogEnd / WaitForCleanerLeaves; TerroristGuard02.sdl WatchCleaner -> ThrowOutHitman | sure |
| 47 lingers in the kitchen | chef | walks up and warns; **10 s** later, if 47 is still there, runs for help (asks along the way), then stands tense **20 s** | 10 s to leave the kitchen after the chef's words | the chef's help call is the alarm | Chef.sdl WarnHitman / WatchHitman / RunForHelp | sure |
| level start | hotel guests | each waits a random 0-120 s before starting its own round | the guests' rounds differ run to run | - | HotelGuest.sdl StartPause | sure |

## C4_1 (the jungle village; the chief, his captured brother, the river helicopter)

People: `Tribe_Chief` (C4_1_IndianChief), `IndianBrother` (the prisoner), `TribeMember1`..`4` (the chief's bodyguards,
C4_1_IndianBodyguard), the paired village guards (C4_1_IndianPairedGuard), the Colombian patrols (officer + follower),
the soldier in `Helicopter_02` (C4_1_SoldierInRiverHeli). No script here sends the player a mission-fail on a clock.

| when | who / what | what happens | what it means for the player | alarm change | script / state | sure? |
|---|---|---|---|---|---|---|
| level start + 25 s | chief | stands still for 25 s, then shows the "locate the crash site" message and starts standing round his spot | the level's first hint comes 25 s in | - | C4_1_IndianChief.sdl Initialize | sure |
| level start | river helicopter | skips its waiting state at once: the gunner sits in, and the helicopter cruises its waypoint list (PathList) round and round | the helicopter hunts from the first second, no alarm needed | sees 47 within 60 m and the suit/weapon looks wrong (or the suit it already marked): attacks; lost from sight for ~16 checks of 0.5 s (about 8 s): hovers 3 s + 15 s near, then cruises again | C4_1_SoldierInRiverHeli.sdl WaitForAlarm -> SearchForHitman / AttackHitman / SearchForHitmanNearby | sure (the 60 m and 45 m / 45 degree firing cone are in the script) |
| all the time | paired village guards | eat for 30 s, then walk to their talk spot and talk | a 30 s rhythm at the village fire | - | C4_1_IndianPairedGuard.sdl Eating (eatingDuration 30) | sure (talk length: guess, animations) |
| idol handed over (the film's end, CutSequence_End) | chief's bodyguard who receives it, chief | the film ends: scene bool CutSequenceHasPlayed = 1; the bodyguard takes the idol; the chief walks to 47 and talks: objective "Idol Secured", the brother is marked on the map | the village is friendly from now on | - | C4_1_IndianBodyguard.sdl Eating (CutSequence_End); C4_1_IndianChief.sdl WalkToHitman / DialogEnd | sure (what starts the film is the engine's, not a script: guess) |
| shot heard near him, or he is hit | brother | cowers until 5 s pass without a new shot, then looks round and asks every Colombian within 500 of him; if any answers he cowers again (5 s) | he only runs when no Colombian is left near him | this is his alarm: shots make him hide, they do not free him | C4_1_IndianBrother.sdl Cowering / LookAround (cowerDuration 5) | sure (500 = world units, as the script gives it) |
| no Colombian answers | brother | "prisoner is free" message, runs to ChiefMeetPoint, tells the chief he is free, greets, waits there | the escort happens by itself once his guards are dead | - | C4_1_IndianBrother.sdl Running -> Escaped | sure (run time: guess, path) |
| chief talks after the brother is free | chief | the talk is played again; at its end: mission success and the level ends | **mission won** by the talk, not by an exit | - | C4_1_IndianChief.sdl DialogEnd (SetMissionStatus 1, MSG_TerminateLevel) | sure |
| chief or brother dies | chief / brother | "mission failed" message and mission failed | **mission failed** at once, whoever killed him (stray fire, the helicopter, 47) | - | C4_1_IndianChief.sdl / C4_1_IndianBrother.sdl OnDead | sure |
| a death in a patrol | Colombian patrol officer | waits 30 s at the spot, then walks back and forth between the last two waypoints (search), then patrols on | a body in a patrol's path costs 30 s of standing | - | C4_1_ColumbianPatrolOfficer.sdl WaitForFollower / Search (waitDuration 30) | sure |
| a tower or bridge guard aiming | Colombian tower / bridge guard | stands aiming for 10 s, then stands down | 10 s to get out of his sight | - | C4_1_ColumbianTowerGuard.sdl / C4_1_ColumbianBridgeGuard.sdl SlowApproachAiming | sure |
| Indian bridge guard warnings | Indian bridge guard | at most one warning every 3 s | - | - | C4_1_IndianBridgeGuard.sdl (warningTimeSeparation 3) | sure |

## C4_2 (the temple; the jaguar, the pigs, the natives)

People: `Jaguar God` (C4_2_JaguarGod), `Pig1`..`3` (C4_2_columbian_pig), the natives (C4_2_columbian_native,
C4_2_columbian_ledge_native, all in the shared base "Natives"), the Colombian guards (talking pair `TalkingGuard1` / `2`,
patrols `PatrolGuardA` / `B` + follower, square and 180 guards). No script here fails the mission on a clock or by itself;
the level ends through the tunnel box (C4_2_Hitman plays the tunnel film when 47 enters it).

| when | who / what | what happens | what it means for the player | alarm change | script / state | sure? |
|---|---|---|---|---|---|---|
| level start | jaguar | walks its list of spots (List_JaguarRefs) one after the other, for ever | - | - | C4_2_JaguarGod.sdl Begin | sure (walk times: guess) |
| 47 steps onto the altar ground without food | jaguar | runs at him (checks every 0.5 s); within 2 m: one bite worth ten bites (kills); 47 leaving its area: it gives up and goes back to its round | the altar ground without a pig is deadly | - | C4_2_JaguarGod.sdl HuntHitman / AttackHitman / StandDown | sure |
| 47 steps on carrying or dragging a pig | jaguar | walks to its watch spot, lies down and watches (a growl every 5 s) | - | - | C4_2_JaguarGod.sdl MoveToThreatPos / WatchHitman | sure |
| 47 leaves the altar ground without the pig | jaguar | if 47 is within 7 m: attacks; else it climbs the altar, creeps to the pig and eats (in 2.4 s bites, only while 47 is more than 4 m away) | the way past: leave the pig, keep 7 m away | - | C4_2_JaguarGod.sdl SneakToFood / Eating | sure |
| 47 shoots the jaguar (hit or instant kill) | jaguar -> all natives | shared value KillHitman = 1 and an "Alarm" to the Natives base: every native goes for 47 | the natives turn on 47 for the rest of the level | this is the natives' alarm: from then on any native who sees 47 attacks | C4_2_JaguarGod.sdl SE_ProjectileHit / Msg_InstantDeath; C4_2_columbian_ledge_native.sdl Alarm / ObjectVisible | sure |
| 47 hits a native | that native -> all | same: KillHitman = 1 and Alarm to all natives | the same whole-village alarm | - | C4_2_columbian_native.sdl / C4_2_columbian_ledge_native.sdl SE_ProjectileHit | sure |
| all the time | talking guards | talk in turns of 10 s (one talks, one listens), then the patrol check; if his partner is not back within 15 s and lies dead: a search walk between two points | a body of one talker is found by the other about 15 s later | - | C4_2_columbian_guard.sdl Talk / ReturnAndWaitForColleage (fMaxCheckInterval 10, the 15 s check) | sure |
| all the time | patrol guards | at meeting points talk for 10 s; if the partner does not arrive, after 15 s the same dead-body check | - | - | C4_2_columbian_patrol_guard.sdl (10 s talk, 15 s wait) | sure |
| all the time | 180 guard | looks round for 15 s, then turns round, again and again | a 15 s window behind his back | - | C4_2_Columbian_180_guard.sdl GuardMySquare (fWaitTime 15) | sure (the turn's length: guess, animation) |
| after an attack ends | square / 180 guards | stand tense for 10 to 15 s (random), then holster and go back to their post | - | - | C4_2_Columbian_180_guard.sdl / C4_2_Columbian_square_guard.sdl StandDown | sure |

## C4_3 (the drug lord's mansion, the lab, the plane)

People: `Drug_Lord` (DrugLord.sdl), the mansion guards (MansionGuard.sdl, 21 of them), the tower guards (TowerGuard.sdl),
the level control on `Jungle` (C4_3MissionControl: the lab bomb and the plane `PiperCherokee_01`). No script here fails
the mission on a clock; nobody leaves the level.

| when | who / what | what happens | what it means for the player | alarm change | script / state | sure? |
|---|---|---|---|---|---|---|
| level start | plane | hidden | no way out yet | - | C4_3MissionControl.sdl constructor | sure |
| level start | drug lord | sits in his chair and does not move until 47 enters his trigger box | - | a hit from outside the building while he sits: he runs for the M60 and fires from the windows for good | DrugLord.sdl WaitForCutSeq / AttackedFromWindow | sure |
| 47 enters his box | drug lord | his film plays, he snorts (animation + 5 s), then sits; each sitting turn has a 30% chance to check his clock: with no alarm yet he gets up at once and walks his waypoint round | after the film he soon starts to patrol | - | DrugLord.sdl InCutSeq -> SniffCoke -> Patrol (start clock set 1000 s in the past) | sure (animation times: guess) |
| mansion alarm (SCR_MansionAlarm) before 47 came through his door | drug lord | walks back to his chair and sits; he gets up again only 300 s after the alarm | an alarm parks him in his chair for 5 min | this is his alarm change | DrugLord.sdl ReactToAlarm / WalkToChair / SniffCoke (300 s) | sure |
| 47 opens his guarded door | drug lord | 47 is placed outside the door, the drug lord says his line, takes the M60, sends the mansion alarm to everyone within 2000 and fires wildly, then moves from cover to cover | the room fight; the whole mansion is alarmed | the alarm is sent here by script | DrugLord.sdl ProtectDoorOpen / HitmanEnter / FireCrazy / TakeCover | sure |
| hit while 47 is inside the building (below height -20400) | drug lord | he does not take the hit: he mocks 47 (a line each time) and takes cover; the 9th mocking ends in his death | inside, he needs about 10 hits whatever the weapon | - | DrugLord.sdl HitByWeapon / Mocking (dialognum 2 .. 10) | sure (the count from the script; whether damage also kills him earlier: game only) |
| drug lord dies | level control | "drug lord killed" message; counts one of two targets | - | - | DrugLord.sdl OnDead; C4_3MissionControl.sdl DrugLordKilled | sure |
| lab bomb placed, then set off | level control | placing gives the remote; setting it off plays the explosion film and counts the second target | - | - | C4_3MissionControl.sdl MSG_PLACEITEM / ItemActivateConfirmed | sure |
| both targets done | plane | shown | the way out appears only after both | - | C4_3MissionControl.sdl OnTargetAccomplished (targetcount 2) | sure |
| two loud shots within 10 m of a mansion guard (his own or 47's) | mansion guard | sends the mansion alarm to everyone within 2000 | two shots near a guard wake the whole house | - | MansionGuard.sdl MSG_Sound (iShotCount 2) | sure |
| mansion alarm reaches a guard | mansion guard | waits his AttackDelay, then runs to 47 and attacks. Level values: most guards 0 = random 5 to 25 s; four fixed ones 4, 5, 20 and 30 s (which guard has which: see o_C4_3 dump). A guard who attacks also alarms his Backup | guards arrive spread over half a minute, not all at once | - | MansionGuard.sdl WaitThenAttackHitman / OnAttackTarget; level values AttackDelay | sure |
| tower guard loses sight of 47 | tower guard | after 10 s without seeing him he stands down; after a warning talk he goes back to guarding 2 to 6 s later | 10 s out of sight calms a tower | - | TowerGuard.sdl (10 s, DialogEnd 2-6 s) | sure |

## C5_1 (the sanitarium: the doped CIA agent, the professor's assistant, the SWAT teams)

People: `CIA_Agent_Madman` (CIAAgent.sdl), the professor's assistant `Scientist_Assistant` (ProfAss.sdl), the porter
`SP_Portier`, the orderlies `SP_North` / `SP_East` / `SP_BathRoom` (SP_Guard.sdl), the running patients (OT_MadRunner.sdl,
MadManControl.sdl), the SWAT control `SWAT` (CenCtrl.sdl) with `Team1`-`Team3` (TeamCtrl.sdl) and 13 SWAT men
(SwatMember.sdl), the trigger boxes `Mission/Triggers/Floor2/TriggerSwat` (SwatActivate.sdl) and
`Mission/Triggers/Floor1/TriggerNextLevel` (EnterNextLevel.sdl).
No script here fails the mission by itself: no SetMissionStatus 0 anywhere in C5_1's own scripts (only the exit's 3).

| when | who / what | what happens | what it means for the player | alarm change | script / state | sure? |
|---|---|---|---|---|---|---|
| level start | SWAT teams | wait hidden; each team checks in its men, then waits for the go code (team countdown 5 s, then until the team is ready and told to go) | the SWAT are not in the building until something lets them in | - | TeamCtrl.sdl Control; CenCtrl.sdl WaitForCheckIn | sure |
| level start | CIA agent | walks to the TV room (`Marker_CIA_TvRoom`) and sits doped; no clock: he waits there for ever | no time limit for the antidote | a bullet hitting within 5 m of him: he crouches 5 s (again while bullets keep hitting), then goes to the lead-to-the-lift part, even without the antidote (as written; not seen in a game) | CIAAgent.sdl start / SitStonedOnChair / Attacked | sure |
| 47 gives the antidote | CIA agent | a film, a talk, then he leads 47 to the lift; whenever 47 has been out of his sight 6 s and is over 4 m away he stops and waits for 47 to come within 4 m (or be seen); a closed door: he waits for 47 to open it | his walk follows 47's pace; no time-out | - | CIAAgent.sdl AntidoteDialog -> ShowWayToElevator / WaitForHitmanClose / WaitForHitmanOpenClosedDoor | sure |
| agent at the lift, 47 within 3 m | CIA agent | explains, calls the lift, rides up, disables the lift's controls, then stands for ever | the way down the shaft opens; he stays up there | - | CIAAgent.sdl ExplainElevator -> CallElevator -> MakeElevatorGoUp -> WaitForever | sure (lift travel time: guess, engine) |
| all the time | porter | sits at his desk, bored / sleeping (4-9 s and 2-10 s random spells); 47 at the counter wakes him: gets up, comes to the counter, and if 47 is still there a welcome talk, then he goes to the steel door; if 47 left the counter he sits down again | the porter's door is a wait, not a clock | - | SP_Portier.sdl Sit / WakeUp / ApproachCounter / GotoSteelDoor | sure (walk times: guess) |
| 47 within 6 m and seen | assistant | gets up from his chair, smiles; within 3 m he talks to 47 | - | - | ProfAss.sdl start / WaitForHitmanEnter / InitialDialog | sure |
| talk ends + 5 s | assistant | calls the SWAT in (ActivateSwats), waits for their go, then 3 s later runs to his hiding place (`Hide`) and stands there tense | **talking to him calls the SWAT**: about 5 s plus the SWAT film after the talk | this is the level's main alarm | ProfAss.sdl RunCutSequence -> RunForSafeLocation -> Idle | sure |
| 47 steps into TriggerSwat, or the assistant flees / dies | SWAT trigger | any of these gives the go: the SWAT film (`Sequence01`) plays; at its end the assistant and the SWAT control get the go code; every team is told to go | the SWAT teams storm in and sweep the floor | the assistant's death also calls them (OnDead); his flee (a shot, a threat) too | SwatActivate.sdl WaitForActivation; ProfAss.sdl OnDead / ActivateRunToSafeLocation; CenCtrl.sdl SwatGoCode | sure |
| after the go | SWAT teams | move as teams, a breath sound every 0.4-1.4 s; they share 47's last seen spot; a member who lost sight for over 4 s goes on with the sweep; a team that saw 47 less than 1 s ago attacks together | a hunt with no end clock: it ends when the men die or lose 47 | 47 seen = whole SWAT told (TeamSpottedTarget to all teams) | TeamCtrl.sdl Control / handlers; SwatBase.sdl | sure for the numbers; tactics in a game: not checked |
| patients | running patients | run between their points; an orderly who catches one takes him to a cell, then he runs again | noise and moving bodies, no clock | - | OT_MadRunner.sdl RunAround / CatchedWait; SP_Guard.sdl Guard | sure |
| 47 enters TriggerNextLevel | exit box | the exit film; at its last frame mission done (status 3) and the level ends | the way out (down to C5_2) | - | EnterNextLevel.sdl WaitForHitmanEnter -> EnterNextLevel (CutSequence_LastFrame) | sure |

## C5_2 (the lab: the clones and the professor)

People: the professor `Scientist` (Scientist.sdl control, ScientistMonologues.sdl for his lines; the clones point at him as
`iRefProfessor`), ten clones `Clone#0`-`Clone#9` (Clone.sdl, 60 hit points each), two orderlies
`Sanatarium_Personnel_01` / `_02` (RestrictedGuard.sdl: attack only inside their `RestrictedBox`).

| when | who / what | what happens | what it means for the player | alarm change | script / state | sure? |
|---|---|---|---|---|---|---|
| level start | clones | each one reports to the professor, gets his number and waits | - | - | Clone.sdl RegisterMe; Scientist.sdl WaitForClonesReady | sure |
| all ten reported | professor | opens both scanner doors and waits until 47 first steps into his box (CheckInsideEnter) | nothing is released before 47 comes in | - | Scientist.sdl WaitForClonesReady -> ReleaseClones | sure |
| intro film ends | professor's lines | four talks in turn, each line as long as its text; he only talks while 47 is below z 6600, else the line waits | speech only | - | ScientistMonologues.sdl StartMonologues | sure |
| 47 in the box | professor | releases clone 1: waits while 47 stands in the scan area, closes the scanner doors, the release film, door opens after 4.68 s, closes 4 s later, 4 s more; the clone starts on the side away from 47 | a clone release takes about 12.7 s, never while 47 stands in the scan area | - | Scientist.sdl ReleaseClones | sure |
| every 50 s after a release | professor | the next clone (the same steps, with a "clone released" message), until all 10 are out | **a clone every 50 s** | a clone killed: the wait left drops to 2 s (the next one comes about 2 s after a kill) | Scientist.sdl ReleaseClones (iSecondsBetweenClones = 50; MSG_CLONEDEAD sets 2) | sure |
| 47 walks into the scanner | professor | both scanner doors shut; 47 carrying a clone body: the body is taken, the clone-scan film, and 15 s later the door opens (the way on); 47 himself: the scan film, 10.4 s, doors open and the releases go on | carrying a clone body through the scanner is the quiet key | scanning 47 himself only restarts the release clock | Scientist.sdl ReleaseClones (MSG_ACTION) -> ControlScanner | sure |
| 47 enters the showdown area | professor | counts the clones not yet released; opens the final-battle door when they are all dead or after 12 s, whichever is first | at most 12 s before the way to him opens | - | Scientist.sdl CloneShowDown | sure |
| 47 enters the final battle | professor | says his line, walks to 47, runs once the line is over; within 1.5 m (and facing 47 within 22.5 degrees) he stuns him | **let him reach you = game over** | - | Scientist.sdl FinalBattle -> WalkCalmlyTowardsHitman -> AttackHitman2M | sure (line length: from the text, guess) |
| stunned | professor | the game-over film; after 28 s (or at its end) back to the intro scene | mission lost (not a status 0: the scene is left) | - | Scientist.sdl gameover | sure |
| professor dead | professor | the win film (about 4.9 s, his last line, then 59.8 s); at its last frame mission success | the end of the game | - | Scientist.sdl Dead (CutSequence_LastFrame) | sure |
| 47 inside an orderly's box | orderlies | attack him there; outside they go back to their post after a 2 s look | - | - | RestrictedGuard.sdl ValidateAttack / StopAndWaitGuarding | sure |

## C0_1 (training, short)

People: the trainer's control on `Madman` (MissionControl.sdl), the orderly `Sanatarium_Personnel` (Personel01.sdl), the
steel-door orderly `Sanatarium_Personnel_SteelDoor` (Personel02.sdl), the target dummy `Carrot_Dummy` (Dummy.sdl).

| when | who / what | what happens | what it means for the player | alarm change | script / state | sure? |
|---|---|---|---|---|---|---|
| close combat course, after the pickup lines | trainer | every 40 s a nudge line (five different ones), then again from the first | no failure, only reminders | - | MissionControl.sdl CloseCombatCourse_patience (patience = 40) | sure |
| 47 seen by the steel-door orderly | steel-door orderly | in the orderly's suit ("Sanitarium"): after 1 s he gets up, walks to the steel door, opens it, goes back to his chair; otherwise, if he may attack: he shouts and attacks | the suit opens the door | - | Personel02.sdl Guard -> GetUpAndOpenDoor / GetUpAndAttackHitman | sure (walk time: guess) |
| steel-door orderly dies before he opened the door | steel-door orderly | mission failed (status 0) | **killing him before the door is open fails the training** | - | Personel02.sdl OnDead | sure |
| 47 caught inside the orderly's area | orderly | walks to 47 (runs if 47 keeps over 3 m after 1 s), stuns him: after 2 s the back-to-cell film | back to the cell, no failure | - | Personel01.sdl WalkCalmlyTowardsHitman -> AttackHitman2M -> BackToCell | sure |
