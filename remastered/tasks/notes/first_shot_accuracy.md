# What `first_shot_accuracy` does (for the owner, 2026-12-02)

**In one line:** if you have not fired for 0.8 seconds, 47's next shot goes exactly where the crosshair points. Every
shot after that, while you keep firing, has the gun's normal spread.

## The details
- **What changes:** the gun's spread, which is the random cone a bullet can leave the barrel in. The game takes it
  from each weapon's `Precision` value. Recoil, the crosshair, damage, range and the bullet's speed stay the same.
- **When it counts:**
  - 47's shot is exact when the previous shot he fired was at least `FirstShotPauseMs` ago (ini `[Menu]`, default
    800 ms of game time).
  - Each shot restarts that wait, so holding the trigger or tapping fast only makes the first bullet of the burst
    exact.
  - Pauses and slow motion count in game time, not real time.
- **Who it affects:** only 47. Guards and other NPCs shoot with their normal spread.
- **Every gun 47 fires** goes through the same shot code. The shotgun's pellets haven't been checked.
- **Settings:** in the game folder's `scripts\c47menu.ini`, under `[Menu]`:
  - `FirstShotAccurate=1` turns it on; 0 is the stock game.
  - `FirstShotPauseMs=800` sets the wait.
  - In the mod's options the switch is called `first_shot_accuracy`.
- **Why:** this is how the later Hitman games work. A careful, aimed shot hits; spraying does not.

## How it works (for whoever changes it)
`plugins/c47menu/src/shot.rs`:
- The game's shot code (HitmanDlc 0xfdb0220) asks the weapon for its spread at 0xfdb07fc.
- The hook there checks two things: the gun's holder is 47 (the player vtable), and his last shot was at least
  the wait ago.
- If both are true, it sets the spread to 0.
- Test: `tools/tests/test_first_shot.py`. The export `c47menu_firstshots` counts exact shots.
