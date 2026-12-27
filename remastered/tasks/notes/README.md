# Session notes

One file per session worktree (`<name>.md`, newest first). The coordinator reads these and updates FIXES.md.

For everybody (12-25): `headless.Game(lock=True)` runs deterministic - its SEED_PATCH reseeds the engine's random
from game time, where the stock game reseeds it from rdtsc every frame - so in a test that judges anything random,
"it came out the same" proves nothing. Write headless.SEED_PATCH's original bytes back after the start
(tests/test_saves_rolls.py does it) when the player's random matters.
