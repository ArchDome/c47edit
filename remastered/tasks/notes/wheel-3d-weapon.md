# The wheel shows the pointed weapon big and turning (owner 2026-12-29) - PLAN, nothing built
Owner: "seeing a large 3d model of your weapon spinning before you select it. Can our new weapon wheel find a way to implement this?"
## Seen (screenshots only, 12-29)
Contracts: the items float in a ring round 47, the picked one large in front, a plate with name, magazine, calibre below. Blood Money: the picked one large in the middle, data plate under it, the others small and dark, blurred room
behind. World of Assassination: only loadout tiles found, its in-mission menu not seen. We take the idea (one large, turning, facts under it), none of their art or layout.
## Ours (clip: video/Reports/2026-12-29/wheel_3d_weapon.mp4, DRAWN over a real screenshot)
- Wheel becomes a ring; the middle (now "Holster") holds the model, one turn in 4 s, starts side-on so the shape reads at once. Under it name + skin. Wheel step = next model at once.
- Pointer back in the middle = holster stays: then the middle says Holster, no model. Pair = two guns crossed. Knives, tools, papers too.
- Turns in REAL time while the wheel slows the game. The small stock picture top right is hidden while the wheel is open.
- Skins show here, so a bought skin is seen every time.
## How
A (first choice) plugin draws the mesh itself in SwapBuffers after the wheel: own depth range, own light, viewport = the middle. Mesh: the mission's own item model (already in memory; low detail), better the laptop's *_Hires
  models, which are NOT in the mission's data: installer writes them once from the player's own copy into one file (~40 weapons).
B pre-rendered turntables (.c47tt, as the loading screen's Silverballer): simplest to draw, but 6.9 MB per weapon at 256 px and one per skin: too much for all. Fallback only. Never ship pictures of the stock weapons.
C moving the game's own small picture (MonitorPics) into the wheel: tried 12-26, moved the wrong box; and it is small and flat.
Step 1: A with the own models (gold Eagle, Silverballer, banana) as a picture test. Step 2: all weapons. Step 3: pairs, skins.
Check: GL state handed back (HUD, scope, night view after it), TV size, 640x480, frame time with wheel open, first use without a stutter (load when the mission loads, not at the key), menus / laptop never show it.
Shares its drawing with the laptop's skin bar only in looks: that page has the game's own 3D view.
