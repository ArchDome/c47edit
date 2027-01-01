# Second reading for the join: the five branches of the 04:26 shift (MS13, 2027-01-01, by the 12:27 shift)

Read: every changed line of the plugins, build_mod.py and features.ini against b11-j10 7b5a1d413. Tests and clip scripts were not read line by line.
No game was started and nothing was compiled for this. "By reading" = not seen to happen.

| Branch | Verdict |
|---|---|
| lift-let-go 1b6b6fa16 | TAKE. Two small points, 1 and 2 |
| high-walk 8be119e2a | TAKE. One note, 4 |
| bloody-outfit-2 67869126b (tip now 50182c3d2, clip script only) | TAKE, switch stays off. One small point, 3 |
| coin-film d7674f69a | not read again: it is inside coin-gesture 367f4d627, read by account 3 (review-shift-0101-morning.md: TAKE) |
| load-view 04d8d0d1b | not read again: inside load-view-2 0594a4419, same review: TAKE |

## Points, worst first (none stops the join)
1. **elevator.rs, a body that becomes THE dragged one after the car has started** (by reading). riders_frame runs first in the frame and has already
   moved that body; take_ref then notes its place as if it still lay at the car's old height (`y - dy`). It rides one or two frame steps too high
   until the stop, a few cm. Needs: 47 takes hold of a second body in the first moments of the ride. Cure: when RIDE_BODY is set and a rider
   holds the same body, take the rider's pose and height instead of take_ref.
2. **elevator.rs, taking hold of a riding body later in the ride** (by reading): the rider sets it back to its place every frame while the grip pulls.
   It should simply stay lying until the car stops. Not covered by a test row.
3. **bloody.rs with second wind** (by reading): a wound is kept only if 47's health at the end of the frame is lower than before the hit. If a
   fatal bullet hits a 47 with less health than second wind gives back (40), his health ends up higher and this one wound is lost. Rare, harmless.
4. **high_sky.rs** knows one sky by name, C2_1's. Right for the fault it cures; another level with a black sky would need its own line.

## Looked at and fine
- At most 32 particles per body (cps_of refuses more), so the riders' table cannot overflow; a body removed during the ride is dropped by the next check.
- Riders and cars are emptied when a level is scanned anew; a save during a ride is refused as before.
- high_places off = the sky code is never reached (its hook is the same one). Indoors the level's own rule is left alone.
- bloody_outfit off = no wound, factor 1.0, no icon; the hit hook with second wind off is only written with the switch on.
- Blood alone stops inside stage 2 and gives way to every other reason, as SUSPICION.md kind A asks.
