# Review of footprints-seen fe81373fe and wheel-all-guns 4225dd077 (shift 12-31 12:26, by reading; neither author; no game run)

Both: TAKE for build 11. Both merge into a2-b11-join ca3e9cad0 without a conflict (git merge-tree). No stopper found.

## wheel-all-guns (wheel_mesh.rs, wm_pure.rs, wheel_model.rs)
Held: every length asked before it is read, indices checked, no address kept over a frame (handles only), the pack state and the bound texture
restored, an unknown game version does nothing, picture sizes stay inside FILE (10 x 256 or 16 x 128 a side).
1. Small. Mesh::spans asks for 32 bytes of texture coordinates for EVERY face, the loader makes them only for faces without a plain
   colour. A mesh with plain faces at the end of a memory region would then be refused (the wheel as before, no crash), now and then only.
   Cure: count the records whose coordinate address is not 0 and ask for the furthest one + 32.
2. Known in its note: a picture over 512 a side without mip levels turns plain steel. The HD textures make their mip levels where the driver
   has glGenerateMipmap, so only an old driver shows it. Look at one gun with texture_filter / HD textures on.

## footprints-seen (footprints.rs, fp_pure.rs)
Held: heels go wherever their print goes (wipe, F9, a floor that moves), a new level's old refs are checked by class and name before use.
1. Small. look_at looks from 30 cm above to 150 cm below a man's spot. That fits 47 (his spot is 70 to 114 cm over his soles), but another
   man's spot IS at his soles: a guard on a landing or bridge up to 1.5 m over a pool counts as standing in it and leaves prints up there.
   Cure: 40 cm below for everybody but 47. A row for the unit test: spot 0, pool 100 lower = None for a guard.
2. Cost, not measured: up to 8 men laying a chain = 8 floor rays every frame (before: none that worked). Read the frame time with several
   men walking out of pools before the switch goes on.
