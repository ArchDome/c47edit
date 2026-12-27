# Q8 - save thumbnail without a full-frame readback (design only, 2026-12-23, account 3, branch a3-q8)

Status: design. saves.rs is owned by sw-saves tonight; nothing here is coded. Implementer: read this, then
plugins/c47menu/src/saves.rs `shoot`, `shoot_start`, `filter_slice`, `sv_swap` (~1385-1660 at a349d9c6) and
plugins/c47gfx/src/post.rs (how c47gfx loads GL 2.0 / 3.0 entry points through wglGetProcAddress and treats
framebuffer objects as optional).

## Today
- `sv_swap` (overlay.rs SwapBuffers hook, game thread) starts a periodic shot every ThumbEveryMs (2000) while the
  mission runs with no menu: `shoot_start` = ONE synchronous `glReadPixels(0, 0, w, h, GL_BGRA, GL_UNSIGNED_BYTE)` of
  the whole back buffer into the 14.7 MB BSS `FRAME` (up to 2560x1440x4). `filter_slice` then box-filters 24 of the 216
  thumbnail rows per frame into SHOT_NEW (9 frames), and the next period publishes it if still in the mission.
- Wanted shots (F5 / F6 / autosave, `SV_SHOT_NOW`): `shoot` reads 64-row bands (`ROW`) and filters in one go, then
  posts WM_SV 4 / 7.
- Cost: glReadPixels into client memory is synchronous. The driver has to finish the frame (CPU waits for the GPU),
  then copy up to 14.7 MB over the bus into pageable memory. That is the one late frame every 2.00 s
  (perf-c4-1.md: C1_2 1 / 1 / 3 hitches "every 2.00 s"; 12-14.7 ms instead of 6 at 165 Hz; load-dependent).
- Quality: the box filter samples at most 8 rows x 4 columns per thumbnail pixel (a subsample, not every pixel).

## Goal
- No full-resolution read to the CPU, and no CPU wait on the GPU in the frame that starts a shot.
- The GPU makes the 384x216 picture; the CPU gets 332 KB (384x216x4) one or more frames later, from a pixel buffer
  object (PBO), and only converts it (BGRA -> RGB, bottom row first, as SHOT is now).
- Same picture or better (every source pixel averaged instead of a subsample). Same timing rules (the menu check, the
  SHOT_NEW -> SHOT publish, wanted shots dropping a pending periodic one).
- Falls back to today's path whenever a GL piece is missing or fails.

## Design

### 1. Entry points (once per context, like c47gfx post.rs)
Through `wglGetProcAddress` of the renderer's opengl32.dll (ReShade's proxy included):
- required (GL 3.0 / ARB_framebuffer_object, GL 2.1 / ARB_pixel_buffer_object): glGenFramebuffers, glBindFramebuffer,
  glFramebufferTexture2D, glCheckFramebufferStatus, glBlitFramebuffer, glDeleteFramebuffers, glGenBuffers,
  glBindBuffer, glBufferData, glMapBuffer, glUnmapBuffer, glDeleteBuffers;
- optional (GL 3.2 / ARB_sync): glFenceSync, glClientWaitSync, glDeleteSync. Without them a readback is mapped a
  fixed 3 frames later (MAP_AFTER_FRAMES), which is long past the copy on every driver in practice.
Any required one missing -> today's path for the session (TG_STATE reports why).

### 2. GPU downsample: a chain of 2x linear blits
- `glBlitFramebuffer(..., GL_COLOR_BUFFER_BIT, GL_LINEAR)` from the default framebuffer's back buffer
  (READ_FRAMEBUFFER 0, glReadBuffer(GL_BACK)) into FBO 1, then FBO 1 -> FBO 2 ... -> the 384x216 FBO.
- Each step at most halves each axis: a linear blit at exactly 2x averages 2x2 texels, so the chain is a box filter
  over every source pixel. A single 1920x1080 -> 384x216 linear blit would sample 4 of every 25 pixels (aliasing:
  worse than today's 8x4 subsample).
- Step sizes from the source (w, h): repeat `(w, h) = (max(TW, ceil(w / 2)), max(TH, ceil(h / 2)))` until it is
  (TW, TH); the last step may be less than 2x. 1920x1080: 960x540 -> 480x270 -> 384x216. 2560x1440: 1280x720 ->
  640x360 -> 384x216. 640x480: 384x240 -> 384x216 (and 4:3 squeezed into 16:9 exactly as today's
  `tx * w / TW` mapping does).
- Targets: one RGBA8 texture per step (GL_LINEAR, CLAMP_TO_EDGE), each with its own FBO. Rebuilt when the window size
  changes (cw, ch differ from the chain's).
- MSAA ([Render] MSAA=2..8, c47gfx pixfmt.rs): a scaled blit FROM a multisampled framebuffer is
  GL_INVALID_OPERATION. If GL_SAMPLE_BUFFERS (0x80a8) of the default framebuffer is 1, the first step is a same-size
  GL_NEAREST resolve blit into a full-size texture (w x h), then the chain. (glReadPixels resolves by itself today,
  which is why this did not come up.)
- GPU cost: a few hundred microseconds at most (the full-size read is the only big one, and only with MSAA).

### 3. Async readback through a PBO
- Two PBOs of TW*TH*4 bytes (GL_STREAM_READ), used in turn: one periodic and one wanted shot can be in flight at once.
- Start: bind the last FBO as READ_FRAMEBUFFER, bind PBO k to GL_PIXEL_PACK_BUFFER (0x88eb),
  `glReadPixels(0, 0, TW, TH, GL_BGRA, GL_UNSIGNED_BYTE, offset 0)`. This returns at once: the copy is queued behind the
  frame on the GPU. Then `glFenceSync(GL_SYNC_GPU_COMMANDS_COMPLETE, 0)` if available. Note the frame count.
- Collect, at a later SwapBuffers (before starting anything new): if `glClientWaitSync(fence, 0, 0)` says
  ALREADY_SIGNALED or CONDITION_SATISFIED (or, without sync, MAP_AFTER_FRAMES frames have passed), then
  `glMapBuffer(GL_PIXEL_PACK_BUFFER, GL_READ_ONLY)`, convert into SHOT_NEW (periodic) or SHOT (wanted), unmap, delete the
  fence. A periodic one then sets SV_PENDING = 1, exactly where filter_slice sets it today. A fence still unsignalled is
  looked at again next frame. Never wait with a timeout here: a wait is the hitch we are removing.
- Wanted shots (F5 / F6 / autosave) take the same path. The WM_SV 4 / 7 post moves from "right after shoot()" to "when
  its PBO is collected", 1-3 frames later (a few ms at 60-165 Hz). The screen opens no later than anyone can see,
  and the shot is still the frame the key came in on. If a wanted shot has not been collected after 10 frames (driver
  trouble), fall back to the synchronous `shoot()` for it and switch the session to today's path.
- `SV_UP` drops a half-done periodic shot today (FIL_ROW = TH). The same rule applies: a periodic readback in flight
  when a wanted one starts or the screen opens is discarded when it is collected.

### 4. GL state: what to save and give back
Everything the blits and the read touch belongs to the game (or to c47gfx's post pass, which uses FBOs of its own):
- GL_READ_FRAMEBUFFER_BINDING (0x8caa), GL_DRAW_FRAMEBUFFER_BINDING (0x8ca6): glGetIntegerv before, rebind after
  (do not assume 0).
- GL_PIXEL_PACK_BUFFER_BINDING (0x88ed): restore (normally 0; a non-zero pack buffer left bound would make the game's
  or another plugin's next glReadPixels write into our PBO).
- Read buffer and pack alignment: push_attrib(GL_PIXEL_MODE_BIT) / push_cattrib(GL_CLIENT_PIXEL_STORE_BIT), as now.
- Scissor test: blits are clipped by it -> push_attrib(GL_ENABLE_BIT | GL_SCISSOR_BIT), glDisable(GL_SCISSOR_TEST).
  The same for GL_FRAMEBUFFER_SRGB (0x8db9) if enabled (it would convert on the blit).
- Texture bindings are not touched by blits (the textures are only FBO attachments); creating them binds
  GL_TEXTURE_2D once: save and restore GL_TEXTURE_BINDING_2D around creation.
- The order inside SwapBuffers stays as it is: the shot sees whatever is in the back buffer when sv_swap runs (with or
  without c47gfx's post effects, as today).

### 5. Context and lifetime
- Keep the context the objects were made in (wglGetCurrentContext), as SV_TEX_CTX does. A different current
  context (new device, alt-tab recreate, level reload making a new context) -> forget the old names without deleting
  them (they belong to the other context) and rebuild lazily. Same context but a different window size -> delete and
  rebuild the chain. The PBOs stay.
- An in-flight readback whose context is gone is dropped (no map).
- FRAME (14.7 MB BSS) stays for the fallback path (it costs no RAM until touched; it is only touched by the fallback).

### 6. Failure handling
- After building the chain: glCheckFramebufferStatus == GL_FRAMEBUFFER_COMPLETE for each FBO, and glGetError == 0
  after the first blit + read. Otherwise delete everything, TG_STATE = fail | step, today's path for the session.
- Whether the game or c47gfx reads glGetError is not known, so leave the error state as found: drain pending errors
  (glGetError until 0) before our first call, and read ours after, so none of ours is left behind.

### 7. Switch and test exports
- ini [Saves] ThumbGpu (default 1; 0 = today's path: MUTATE).
- c47menu_sv_thumb_gpu(k): 0 state (0 off / 1 on / 2 failed | step << 8 | MSAA resolve << 4); 1 shots collected through
  the PBO; 2 the last shot's CPU time in microseconds (QueryPerformanceCounter around start + collect, both frames
  added); 3 frames between start and collect; 4 the longest CPU time of a periodic shot so far (us).

## Tests (after it is coded, with the game)
- test_saves (unchanged): the 384x216 .bmp, not black: covers the wanted path and the deferred WM_SV post.
- New test_saves_thumb_gpu (C1_2, standing still, time frozen via the save screen's freeze or `god`): take a wanted shot
  through the GPU path and one through `shoot()` (ThumbGpu toggled by a test export between them) of the same frozen
  frame. Pass = state on, mean absolute difference per channel <= 6 / 255 and no pixel row all black (a wrong
  BGRA / row order shows as a large difference), the periodic shot's CPU time (k = 4) under 1.0 ms across 20 shots at
  ThumbEveryMs=250, collect within 1-3 frames. MUTATE ThumbGpu=0 -> the CPU-time check fails (today: several ms).
  Run once with [Render] MSAA=4 (the resolve step) and once at 2560x1440 if the slot allows (the largest FRAME case).
- frame_pacing C1_2 stand / walk / turn at 165 Hz: no 2.00 s period in the late frames ("save thumbnails grabbed" > 0),
  as the queue's "Done when".
- test_signatures: none needed (GL entry points are not engine functions).

## Risks
- Drivers without GL 3.0 (old Intel on GL 2.1 with EXT_framebuffer_blit only): try the EXT names
  (glBlitFramebufferEXT, glGenFramebuffersEXT ...) as a second set before falling back.
- ReShade or another overlay that wraps the default framebuffer: the blit reads what that overlay's default framebuffer
  is (same as glReadPixels today).
- The first map can still stall on a driver that ignores the fence. Mitigation: map no earlier than frame + 2 even when
  the fence says ready, and k = 2 / 4 show it if it happens.

## Size
- About 200 lines in saves.rs (or better a new module `thumb_gpu.rs` that saves.rs calls: shoot_start / collect /
  ready flags, so the saves owner's file only gets the call sites). No new engine calls, no file layout change.
