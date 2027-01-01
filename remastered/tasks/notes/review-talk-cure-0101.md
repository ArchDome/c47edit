# Second reading: talk_cure (C1_1), for a2-talk-load (shift 01-01 00:26)

Read only: rr_talk_cure.py at join8 e6fd81ca1, and both negotiators' scripts as packed in 14p. No game.

**1. The mirror of the cured fault is open: Red at his spot BEFORE Blue.** By reading, not played.
- Red (Begin, line 91) sends "ConversationBegin" once. Blue waits for it with WaitForEvent only AFTER his own walk (Blue line 66 to 70).
- While Blue still walks, the message goes to his Begin handler: UnknownEvent, nothing is remembered. (That a WaitForEvent begun later does not
  see it is my reading of the script, not measured. The stock authors gave Red a flag for the same case, Blue has none.)
- What follows: Blue stands in WaitForEvent for ever. Red gets BlueArrived, begins Talking, then goes to Listening and waits for Blue's
  "TalkFinished", which never comes: his 2 minutes are only looked at in Talking. So he never leaves, the target stays.
- A fresh start has Blue's car 30 s ahead, so it does not happen there. **After a load both men go off nearly together** (limo_once: Blue after
  0.1 s, Red after 2 s; a2-talk-load: a time as second end for each, from where he stands or from his parked car). Then the lengths of the walks decide.
- Cure, same pattern as the first: Red writes a shared value "RedAtSpot" = 1 right before he sends ConversationBegin, 0 first in his Begin and in
  his OnDead / Attacked / Flee; Blue waits in a loop (0.25 s) until he has the message OR reads 1.
- Static row: Blue's Begin holds no bare WaitForEvent(ConversationBegin). Game row: a load where Red's walk is the shorter one.

**2. 14p's talk_cure is the version without the reset** (Blue dead or fled after arriving: Red talks to nobody for up to 2 minutes). Known, in join8.

**3. Order of the two values at a load:** each man may write only his OWN value's 0. Blue must not clear RedAtSpot in his Begin, else he can wipe a 1
that Red has just written. The same goes for Red and BlueHasArrived (today's code is right).

Checked, no fault: Blue writes 1 before he sends, Red reads after his walk and then also takes the message: no gap between the two. Every exit of
Blue (dead, attacked, flees) clears the value in join8.
