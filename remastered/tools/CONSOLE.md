# C47 console and debug mode (for testing)

Console: `~` in game (needs `enableconsole` in Hitman.ini; the TEST install has it). Tab cycles through commands.
`python game-driver/drive.py type "god 1" --enter` types into the console.

## Console commands
| Command | Effect |
|---|---|
| `god 1` / `god 0` | invincibility on/off |
| `giveall` | all weapons and items, max ammo |
| `infammo` | unlimited ammo |
| `invisible 1` / `invisible 0` | enemies can't see 47 (they still hear him) |
| `ip_timemultiplier 2` | game speed (1 = normal) |
| `ip_debug 1` / `ip_debug 0` | debug mode (keys below) |

## Debug mode keys (after `ip_debug 1`)
| Key | Effect |
|---|---|
| F | next respawn point (press again to cycle) |
| H | back to 47's view (from an NPC view) |
| I | next cutscene |
| J | jump (half-implemented) |
| K | free camera (arrow keys; don't run, it gets very fast) |
| O | top-down view, 47 still controllable |
| T | wireframe |
| Y | draw through walls |
| 0 | lighting: full / flat / static shadows only |
| F11 | NPC pathfinding nodes |
| F12 | kill NPC at crosshair (and toss them) |
| Tab / Shift+Tab | next / previous NPC's view |
| Shift+F3 | audible range of sounds |
| Shift+F5 | door visibility portals |
| Shift+F6 | light info |
| Shift+F7 | camera positions/directions |
| Shift+F8 | x/z grid at the origin |
| Shift+F9 | 47's collision volume + attachment points (again to move normally) |
| Ctrl+F9 | teleport to the crosshair (flat surface; works in free camera too) |

Sources: speedrun.com "List of debug mode keys and controls" (hitman1, by w00tles); GameRevolution / CheatCC cheat pages.
Also: profile name "Kim Bo Kastekniv" unlocks all levels.
