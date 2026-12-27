# Playtest 045, 2026-12-26 19:57 to 20:47 (C1_4, a minute of C4_1)
No crash. Normal difficulty, 2560x1440. Voice notes: playtests/045 .../Feedback/voice_notes_2026-12-26.md (speech to text, so mishearings), pictures there, sheets in
tools/scratch/pt045/s1..s7.jpg, events in session_2026-12-26.jsonl, speed in perf_20261226_195906.csv. Read only, all of it.
Times are the owner's. "Owner:" = wish or order in short. Anything marked (guess) is ours.

## P owner's game first
P1 19:59-20:04 lag and stutter: 576 hitches in the first minute, 1200 in the next four, then few. Our tests stopped at once, but five plugin builds went on until ~20:04 (likely cause). Owner forgave it once. Cure: owner_first.py (b375387b), running.
P2 20:09-20:10 down to 67 fps average, 34 lowest, in the big fight at the bridge. Ours or the game's? 20:29-20:41 single frames of 3-6 fps (around loads?).
P3 19:59 the scroll wheel acted oddly during the lag (unclear).
## D detection (owner: MOST IMPORTANT)
D1 20:15 in disguise: the warning "sees through your disguise" shows, the bar does NOT rise, then he fires at once (RedDragonMemberVipSafe: Guard > Dist3Meters 20:15:20).
   Owner's rule: always clear BEFORE you are detected; no doubt at the moment they turn hostile; several guards on one bar must work.
D2 20:01, 20:06, 20:28, 20:38 trespassing in plain sight, guards don't care (shots 007, 017, 035, 038-040); on the rooftop they suddenly do (018).
D3 20:07:45 a guard who had never seen 47 says the final warning. Warnings are fresh per guard, never added up over guards.
D4 20:12, 20:21 when alerted, guards see through a disguise faster: too punishing -> switch OFF for now. Also asked how "disguise blown" works; not a fan.
D5 20:06, 20:36 a clear sign bottom left while 47 does something suspicious: small icons with the reason (trespassing, weapon, sneaking), they stack.
D6 20:17 on the death screen no detection things, clean.
D7 20:39 a guard outside the laundry room tells 47 to leave but never comes in.
## G guards
G1 20:02 (009, 010) a guard walks away but keeps aiming/looking back at the distraction.
G2 20:08-20:09 fight: 47 crouches, guards run about, don't shoot.
G3 20:23 the pier guard doesn't move (after Lee Hong was alerted?). 20:27 on seeing 47 he runs onto the rocks: he should rather shoot. 20:28 (035) he doesn't see 47 at that distance.
G4 20:32 few patrols near the lift room (036).
G5 20:37 (038, 039) a thrown Desert Eagle: the bodyguard upstairs investigates, not the nearer Red Dragon man.
## L level C1_4
L1 20:00 (001-006) street end: at 100 % draw distance skyscrapers of the sky show, then the building pops in; big flat grey hole in the sky (005). Needs LODs, later, once geometry is final.
L2 20:04 (011-013) from the roof: extend the sea farther out so the fog looks right; the gate looks odd.
L3 20:05 (014-016) top of the ladder: the world fades out, camera out of bounds. Owner: instead a short scene: E at either side of the ladder, 47 climbs up and over, camera angles that never show the outside.
L4 20:22 (032) see-through geometry at the waterfall, 47 fell through a crack and died. 20:22:55 (033) beach needs work.
L5 20:27 (034) a pillar misses a piece. Rock jumps hard but right: a secret, difficult path. Leave the difficulty.
L6 20:10 (019, 020) bullet marks hang in the air where nothing is, by the pylon.
L7 20:11 (021) bodies cannot be dragged into the lift; they jitter at an invisible line.
L8 20:38 (040) a guard disguise in the laundry room.
## B look and animation
B1 20:01 sick of the AI-upscaled textures: keep the work saved, go back to the ORIGINAL ones.
B2 20:35 (037, 038, 040) 47's head: chopped top; smooth the skull, leave the face alone.
B3 20:04 strafe RIGHT animation is wrong; strafe left is good.
B4 20:12 (023, 024) the Red Dragon bandana's strands lose their physics and stand straight up.
B5 20:16 (025), 20:43 (041) marks on 47's face/head are wall bullet holes: must be blood. Blood splatter slightly bigger still.
B6 20:45 C4_1: the jungle colour grade got messed up.
## C camera
C1 20:43 scoped in with the free camera (F3): swinging when moving. While scoped lock the camera, afterwards back to free.
C2 20:46 (042) first person looking up: inside of 47's head. Hide his head / let faces from inside not be drawn.
C3 20:47 he would really like aiming with the right mouse button.
## M menu, death, items
M1 20:14 low-health music: cool, but play it during SECOND WIND instead; if 47 survives it, the beat drops and it goes on 10-20 s, then fades out.
M2 20:33 second wind only for head-shot KILLS, not three head hits on Zun.
M3 20:16 second wind didn't come once (death 20:16:49). Why?
M4 20:18 (026) outlines of the Load/Restart buttons show through the options menu. (027) the highlight must follow the mouse.
M5 20:22 F9 must work on the death screen. 20:25 "Load save" on the failed page opens the save list.
M6 20:25 after each load 47 visibly drops something from his inventory.
M7 20:19 (028, 029) laptop map: light up the chosen floor; the map cannot be moved far enough to see all of it.
M8 20:19 (030) shop: a second [FILL] under the cursor: only the top one. Remove "Space: start the mission" text.
M9 20:20 (031) Silverballers next to each other in the list; number boxes centred on the row; coin = key 7; syringe = 1, not 0.
M10 20:20 the coin is gone after one throw; it needs its own coin model.
M11 20:21 keyhole: into the door's action menu instead of its own text line.
M12 20:07 same gun type: take only the ammunition from it.
M13 20:41 the autosave: "that's so huge". Keep.
