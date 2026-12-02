# Session movement (branch `movement`)

## 2026-12-02 morning (after the 007 merge)

1. **Draw distance** (5988544; c47menu `DrawDistance=150`)
   - The gameplay camera (the "MouseConCam" ZCAMERA) holds the level's Far plane: a double at +0x186, 6000 cm in
     C1_2 and C1_4. The renderer derives its distance fog from it: with Far 1500 the street fogs to grey and the
     buildings beyond drop out (`scratch/mv_drawdist.py`). So 60 m is where things fade and pop.
   - Now Far is set to 1.5 x the level's value, written on the game thread (camera hook) whenever it isn't ours, so
     each new level's camera gets it too. The worker finds the camera by name.
   - `tests/test_draw_distance.py`: C1_2 / C1_4 go from 6000 to 9000; frame time rises 0.2 ms over the game without
     the plugin (lockstep, best of 3).
   - Not tried: the r_fog_* console variables. The camera's Far already moves the fog with it.
2. **First person, looking down shows 47's body** (bf0d55e; `FirstPersonDownForward=15`)
   - 47 isn't hidden in first person; the eye was simply 27 cm in front of him.
   - Between 30 and 75 deg down the eye now slides back to 15 cm ahead of him: his arms, the gun, the shirt and tie
     show below (`scratch/mv_fp_body.py` screenshots; at 5 cm or less the eye is inside his chest).
   - `test_first_person_pitch` now also checks 27.3 cm ahead looking level and 15.0 cm at -75 deg; the other
     first-person tests still pass.
3. **Head pose for the pickup camera: still not found.**
   - Blood Money's ZLNKOBJ (ReHitman) has GetBoneMatPos(mat, pos, bone) 8 slots before GetFocusMatPos. C47's player
     vfunc 0x500 is a plain getter (return [this+0xb4]); calling it with 3 arguments crashed the game.
   - Player vfunc 0x520 goes through [hero+0x2eb9] (vtable 0xfec98d4) vfunc 0x38 -> 0x30 -> 0x34. That is
     camera-focus maths (offsets by a caller's matrix / position), not a bone table.
   - Next step for whoever picks it up: ReVa on the skinning / ZIKLNKOBJ code with the BM headers side by side.

## 2026-12-02 (for playtest 007)

1. **.glb importer**: `tools/c47_glb.py` (8e98439)
   - `python tools/c47_glb.py TARGET.zip OUT.zip "Items/GunHardBaller/Hardballer=Silverballer.glb:Silencer" ...`
   - Each game object takes one .glb, so a moving part (slide, hammer) is just its own object with its own file.
   - It produces exactly what c47edit's import produces, checked byte for byte on the owner's C1_3 Silverballer:
     - raw mesh coordinates (node transforms not applied), z negated, vertices merged by position, triangles only;
     - UVs as stored in the glTF; faces [0x20, 0, texture, 0, 0, 0];
     - textures as RGBA + DXT1 (Pillow's encoder) in Pack.PAL / Pack.DXT; an identical texture with the same name is reused.
   - c47edit's source also doubles double-sided faces and flags textures with alpha. The c47edit build the owner used
     did neither, so both are opt-in (`apply(double_sided=True, alpha=True)`).
   - Engine limits checked: 16384 vertices, 10000 faces per mesh.
   - Test `tests/test_glb_import.py`:
     1. re-importing `long slide silverballer.glb` / `long slide slide.glb` gives byte-identical meshes, UVs, flags and
        textures to the C1_3 import;
     2. the final model in C1_2: counts match the .glb, UVs are sane, the gun is the stock size, and
        `test-results/glb/render.png` draws it from the level's own data;
     3. in the game: the loud Silverballer is taken, fired 3 times in first person, and the game keeps running.
2. **Final Silverballer model** (switch `final_model`; `mod/assets/models/`)
   - The base comes from `Silverballer.glb` with the silencer meshes left out; the slide comes from
     `Silverballer Slide.glb`, applied to both Hardballer_Slide and its _MatPos_Activate twin.
   - It is applied after the C1_3 transplant in every mission level. The shop preview uses it too (`preview_donor()`).
   - The old import's base carried a static slide; the new base has none (`test-results/glb/render_base.png`).
3. **Gun choice** (9c99a39): `[silverballer] silverballer = no` by default; installer label "Pistol: original
   Hardballer or Silverballer"
   - `no` (the original):
     - Every level gets the owner's hi-res Hardballer and Beretta 92SD: the hand-made C1_4 item meshes, which the
       hires_weapons split leaves out. `HARDBALLER_DONOR`, also set by the installer.
     - The locale's names go back to the game's own in both folders: "AMT 1911 'Hardballer'" / "Hardballer",
       "Beretta 92, silenced" / "Beretta 92SD".
     - No Silverballer icons, SD stats or shop preview.
   - `yes` gives the Silverballer as before, with the final model.
   - Test `tests/test_gun_choice.py` runs the build's split_base + patch_level on C1_4 and patch_locale, for both
     choices, then loads the original C1_4 in the game and fires.
   - NOT checked: images in the owner's hand-made laptop screens (C1_1, C1_2, C4_1) may still show the Silverballer.
     Only the locale texts are handled.
4. **First person: the eye rides on 47** (69168a8; c47menu `FirstPersonAnchor=1`)
   - The first-person eye is the game's eased follow camera plus 30 cm forward. Measured along the view
     (`scratch/mv_fp_head.py`): standing it is 27 cm ahead of 47's position; walking or running it is 24-40 cm
     *behind* it. That puts the eye in or behind his head: the sprint face clip.
   - Now the eye's ground position is 47's position + 27 cm along the levelled heading, set every frame. Its height
     stays the camera's (so crouching still lowers it). The wall ray starts over 47.
   - Not applied when the two points are more than 150 cm apart (a different frame of reference).
   - Test `tests/test_first_person_run.py`: 27.3 cm ahead while standing, running, walking and running backwards.
5. **Take clothes skippable about halfway** (c3bc873): c47turn `[Move] DisguiseHold=50`
   - A move ends Change_Clothes from 50 % of the clip on (4.76 s). The suit swap is at 25 % and always comes first.
     100 = the old full hold.
   - `tests/test_disguise_noskip.py` retimed: 0 cm at 1 s and 4 s, 346 cm at 8 s.
   - `tests/test_take_menu_lock.py` (ui's test of this c47turn behaviour): its "still at 6 s" check is now "still at
     4 s". `ctx_hold.rs` was not touched.
6. **Not done: camera height following 47's head during a pickup.**
   - 47's animated head is not stored anywhere that can be read. Scanned all private memory for his head as floats or
     doubles, in world and model space (`scratch/mv_head_scan.py`): nothing that drops with crouching and bobs with
     the animation.
   - Player vfunc 0x520, the scope's "head", returns a constant (0, 30, 0).
   - The bone pose seems to exist only while the skinning runs, in a stack buffer (c47edit's notes say as much).
     Following it means hooking the skinning: a separate job.
   - The eye already follows crouching (the camera's own height).

Also: e30fbd0 (build_mod.py did not parse on main: unescaped quotes in the c47menu.ini text from 69377b8).
