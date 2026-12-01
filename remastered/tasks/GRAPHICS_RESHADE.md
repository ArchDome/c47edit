# Trying ReShade on Codename 47 (OpenGL)

This guide is for the owner. It is a quick way to see which effects are worth building into the mod.
ReShade lets you try bloom, colour grading, ambient occlusion (AO) and depth of field (DOF) on the game today.
Whatever looks good there goes into c47gfx's own post-processing layer later (see `tasks/SPEC_GRAPHICS.md`).

Nothing here was downloaded or installed by Claude: you install ReShade yourself.
Research date: 2026-11-30. The current ReShade is 6.8.0 (2 Aug 2026) from https://reshade.me/.

## 1. Make a copy of a playtest

Never install into a playtest folder itself.

1. Copy the newest playtest folder (for example `playtests\004 2026-11-30 playtest 003 fixes`) to a new folder
   outside `playtests\`, for example `J:\GameDev\C47-reshade\`. Don't use C:.
2. In that copy's `Hitman.ini`, make sure the game runs with OpenGL: `DrawDll RenderOpenGL.dll`.
   ReShade's OpenGL mode does nothing on the Direct3D renderer, which goes through DDrawCompat (`ddraw.dll`).
3. Start the copy once without ReShade, to check that it runs.

What is already in that folder and stays as it is:
- `dsound.dll`: the Ultimate ASI Loader. It loads the `.asi` plugins.
- `h1w.asi` + `h47.ini`: the widescreen fix.
- `c47gfx.asi`, `c47menu.asi`, `c47hud.asi`, `c47turn.asi`: our plugins.
- `ddraw.dll`: DDrawCompat, used only by the Direct3D renderer.

## 2. Install ReShade (OpenGL)

1. Run the ReShade setup.
2. Pick `hitman.exe` in the copy.
3. Choose **OpenGL**. Setup sees that the game is 32-bit.
4. Setup writes these files next to `hitman.exe`:
   - `opengl32.dll` (ReShade itself)
   - `ReShade.ini`
   - `ReShadePreset.ini`
   - `reshade-shaders\Shaders` and `reshade-shaders\Textures`
5. When setup offers shader packages, tick:
   - the standard set (`reshade-shaders`, which has LUT, DisplayDepth and UIMask)
   - SweetFX (SMAA, FXAA, Vibrance, Tonemap, FilmGrain)
   - qUINT (MXAO, ADOF, Bloom)
   - OtisFX, if listed (CinematicDOF)

The normal build is enough. The "with full add-on support" build is only needed for third-party add-ons. Generic
Depth is built into both.

Manual install, if you prefer: put `ReShade32.dll` next to `hitman.exe` and rename it `opengl32.dll`.

**Why the opengl32.dll name works here.** `RenderOpenGL.dll` imports `opengl32.dll`. Windows looks for a DLL in the
game folder before System32, and opengl32 is not a "known DLL", so ReShade's copy gets loaded instead of the
system one. It doesn't matter that a DLL imports it rather than `hitman.exe`.

**In the game:** press **Home** for ReShade's menu. The first start shows a short tutorial.

**Uninstall:** delete `opengl32.dll`. The rest can stay.

## 3. Known conflicts and checks

- **The ASI loader.** No clash: it is `dsound.dll`, and ReShade is `opengl32.dll`. Don't also load ReShade as an
  `.asi` (renamed `ReShade.asi`). That route is known to work in Direct3D games but is not proven for OpenGL, and
  two copies would hook the same calls.
- **c47gfx's post-processing.** Our prototype draws its pass just before the frame is presented, so ReShade then
  works on our result. Leave c47gfx's `[Post]` effects off while you judge ReShade, so you know which one you are
  looking at.
- **h1w (widescreen fix).** No known conflict. ReShade works on whatever size the window ends up.
- **Context switching every frame.** This is the main risk. When the game draws, it makes its GL context current
  at the start of each frame and releases it after the swap (RenderOpenGL BeginScene 0xfb73210 / EndScene
  0xfb73290).
  - The context *is* current when the frame is presented (present function 0xfb748f0: BeginScene, glFinish,
    SwapBuffers, EndScene). So ReShade's present step should run. This was checked in the decompile, not tested
    live.
  - Old forum reports say games that call `wglMakeCurrent` a lot can leave ReShade stuck reloading shaders.
  - If you see that: note it in `PLAYTEST NOTES.txt`. A small c47gfx fix (keep the context current) is possible.
- **Several contexts.** The game has a hidden "share" context for uploading textures, plus one context per game
  window, linked with `wglShareLists`. ReShade tracks shared contexts as one device, so this should be fine.
- **Changing resolution or renderer in the menu** makes a new window and context. ReShade then rebuilds its
  effects, which takes a few seconds.
- **Overlays** (Steam, Discord, RivaTuner/RTSS, GOG Galaxy) also hook presenting. They usually get along with
  ReShade. If the game crashes at start, turn them off first.
- **Your graphics driver needs OpenGL 4.3.** ReShade gives up with "does not seem to support OpenGL 4.3" on older
  drivers. The game asks for an old-style context, but current NVIDIA, AMD and Intel drivers give a 4.6
  compatibility context, so this passes on any modern PC. It fails in some virtual machines and on the Windows
  "GDI Generic" software driver.
- **The HUD gets the effects too.** The game draws its HUD before presenting, so grading, grain, bloom and AO apply
  to it as well. Depth effects can blur or darken it. `UIMask.fx` can mask the HUD area. Our own layer can be hooked
  in before the HUD later.

## 4. Shaders to try first

Start with the top of the table and tick one at a time.

| Effect | Shader (package) | Needs depth? | What to look for |
|---|---|---|---|
| Antialiasing | SMAA.fx (SweetFX), or FXAA.fx | No | Smoother edges. The game has no antialiasing in OpenGL. |
| Colour grading | LUT.fx (standard); MultiLUT if your package has it | No | A "film" look. LUT.fx reads `reshade-shaders\Textures\lut.png`. A LUT you like can be saved as BMP and used by c47gfx too (`LutFile=`, same layout). |
| Film grain | FilmGrain.fx (SweetFX) | No | Grain strength, and how it sits on dark scenes |
| Bloom | qUINT_bloom.fx (qUINT); MagicBloom.fx | No | Glow around lamps and neon (Hong Kong), the sky |
| Vibrance / tone | Vibrance.fx, Tonemap.fx (SweetFX) | No | Gentle colour and contrast fixes |
| Clarity | Clarity.fx (legacy set) | No | Local contrast. Careful: it shows off the low-resolution textures. |
| Ambient occlusion | MXAO (qUINT, or the newer iMMERSE set) | **Yes** | Soft contact shadows in corners and under objects. This is the biggest "modern" change. |
| Depth of field | ADOF (qUINT), CinematicDOF (OtisFX) | **Yes** | Background blur for cutscenes and the sniper scope |

## 5. Getting depth working (for AO and DOF)

The game always asks for a depth buffer (RenderOpenGL 0xfb71ff0 accepts only pixel formats with depth bits), so
ReShade can find one.

1. Add `DisplayDepth.fx` and turn it on. You should see a grey depth image of the scene, near = dark.
2. In ReShade's **Add-ons** tab, under **Generic Depth**, pick the depth buffer with the most draw calls if
   there's a choice.
   - If the image flickers or is empty, tick "Copy depth buffer before clear operations".
3. If the depth image is upside down, set `RESHADE_DEPTH_INPUT_IS_UPSIDE_DOWN=1` (edit global preprocessor
   definitions, home tab). Old OpenGL games often need this.
4. If near objects look white and far ones black, set `RESHADE_DEPTH_INPUT_IS_REVERSED=0`. Current ReShade defaults
   to 1. This game uses classic depth (near = 0, far = 1), so expect to need 0.
5. Keep `RESHADE_DEPTH_INPUT_IS_LOGARITHMIC=0`. Adjust `RESHADE_DEPTH_LINEARIZATION_FAR_PLANE` (default 1000) until
   the DisplayDepth gradient looks even. The game's far plane depends on the level's fog distance.
6. Turn off DisplayDepth and try MXAO and ADOF.

Things to expect:
- **In 16-bit colour, depth is often 16-bit too.** It bands at a distance, and AO and DOF shimmer. Use 32-bit colour
  (`ColorDepth 32` in Hitman.ini, already the mod's default).
- **The HUD and the laptop are drawn without depth.** Depth effects treat them as part of the scene behind them.
  Use UIMask, or judge AO and DOF in-game with the HUD off.
- **Menus have no useful depth.** Judge depth effects in a level, not on the main menu.

## 6. What to report back

For each effect: on/off screenshots (ReShade's screenshot key is Print Screen; files go next to `hitman.exe`).
Also note the level, whether it is a "must have", and anything that broke: crashes at start, effects lost after a
resolution change, endless shader loading.
That list decides what c47gfx builds in first (`tasks/SPEC_GRAPHICS.md`, "Ranked upgrades").

Sources:
- ReShade's wgl hooks: https://github.com/crosire/reshade (`source/opengl/opengl_hooks_wgl.cpp`, `opengl_impl_device.cpp`)
- ReShade.fxh depth defaults: https://github.com/crosire/reshade-shaders (slim branch)
- ReShade as .asi: https://reshade.me/forum/troubleshooting/9990
- DLL search order: https://learn.microsoft.com/en-us/windows/win32/dlls/dynamic-link-library-search-order
- Shader-loading loop with heavy context switching: https://www.reshade.me/forum/troubleshooting/5137
