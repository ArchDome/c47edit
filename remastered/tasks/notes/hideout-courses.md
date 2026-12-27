# The hideout's two shooting courses, and tips while loading (owner, 2026-12-27 ~00:20)
Owner: the range must work as a "fire speedrunning minigame"; the tutorial is too slow (stop, then fire at targets). Two courses:
- **Slow**: basically the training mission's own.
- **Fast**: like the training run at the start of Call of Duty 4: move through quickly. Maybe training dummies that stand still and
  SHOOT BACK (the dummy 47 stabs in training).
- **To pass a run every target must be hit.** Score from accuracy, plus a time bonus. **The top high score is recorded.**

## What the data says (C0_1)
- The firearms course is a real maze: 8 inner walls 4.5 m high with windows and glass, targets Target_A_01..05, B_01..09, C_.., D_..
  Sounds / moves by name: pop-up, down, slide in / out, wire slide; paper and metal bullet holes. All this is there already.
- The dummy (Scripts/C0_Training/Dummy.sdl) is a `Script Being`, i.e. a person to the engine: it only sleeps and plays its hit
  animation. A copy with an armed script that never walks looks possible. NOT proven: gun in its hand, aim, its pose while firing.
- **Plan A of the hideout tears this maze down. So: PLAN B** (guns in the pistol course's back room, desk in the close-combat room,
  maze kept) with the door marked LOCKED now OPEN: it leads from the gun room into the maze. Plan A is parked.

## Rules (proposal)
- Start line by the gun room door: a countdown, then the clock runs. Finish = the last room. A target missed = not passed.
- Score = hits / shots, plus a bonus for each second under par. Best score, best time and the gun used are kept per course.
- A dummy that shoots: a hit costs time (e.g. +2 s), never 47's life, weapons or money: this is training. Ammo here is free.
- The layout of the fast run may change with the record (more targets, dummies in other windows), later.
- A cheeky voice line in text after a bad run, our own words; nothing taken from the other game.

# Tips while loading (same message)
General gameplay tips on the loading screen; a switch in the menu turns them off. Real, checked keys only, controller names when a
controller is in use, never a tip about something that is switched off. Long enough to be read: a quick load shows none or keeps it.
