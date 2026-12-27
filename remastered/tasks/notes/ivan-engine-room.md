# C2_2: Ivan in the engine room, a mini boss fight (idea, not ordered yet)

OWNER (2026-12-27, wrote C4_2, meant the ship mission C2_2): "How do we make Ivans involvement ... more interesting? ... if you try to leave the
mission but dont kill a hidden crew member close to the engine room, then this crew member actually turns the ship engine off and 47 has to come down
and take him out. What if this because a mini boss fight and Ivan is down there too with his crew?"

## Stock (scripts Ivan / MachineCrew / Boris / Captain / Enemy.sdl + level positions; script = read, not seen in a game)
- Ivan already STANDS in the engine room: IvanPos (-4, 203, -380), floor y 200, the nuke at (177, 323, -711), about 4 m from him.
- 47 enters (EnterEngineRoom): Ivan is startled, says one line, draws and runs to EscapePos far out in the harbour, shooting on the way. He never hunts.
  That is what the player sees of him. Boris also tells him to leave (LeaveShip) once the nuke is armed.
- Four engineers (MachineCrew) attack on sight in the engine room and never leave the ship.
- After the engine starts, ONE living engineer is TELEPORTED to EngineControl (160, 285, 870) and stands guard there (scene int TurnOffEngine = 1).
  Killing him lets "Ship secured" complete. No living engineer: nothing happens.
- The engine room has a low and a high level (y 200 and about y 600) and a red lamp object.

## Idea (Claude's draft on top of the owner's)
1. First visit: Ivan runs as today, but not off the ship. He gets away into the hold: a promise that he comes back.
2. 47 starts the engine on the bridge. A short while later it dies. Red light below, Ivan's voice over the ship's speaker (new line, our own text).
3. Below: Ivan at the engine control with his crew. The crew = the engineers and bodyguards STILL ALIVE. Clean work earlier makes this fight easier;
   everyone dead = Ivan alone. They walk there, nobody is teleported.
4. Ivan himself: not a bullet sponge. He holds the control stand with a heavy gun from cover; the way round him is over the upper walkway or
   between the engines. A shot in the open face-on is the worst idea.
5. Quiet way: crew clothes get 47 past the crew, but Ivan knows his face from the deal in C2_1, so not close in front of him. Shut a valve: steam or
   darkness, then wire. Sedating him counts too.
6. Reward: the money case 47 handed him in C2_1 lies behind him. A bonus on the payout screen.
7. If Ivan was killed on the first visit: he stays dead. Then as stock, one engineer stops the engine (walking there).
Rules to keep: SUSPICION.md; winnable with nothing bought (osp.md); par 10 counts engineers already, Ivan is one more forced man; saves in the middle of
the fight; TurnOffEngine only once, never a second time.
Unknown: whether Ivan's gun can be changed cleanly, steam/light in the engine, who sends TurnOffEngine and when (engine code, not in the scripts),
whether his run to the hold has a path.
