# Sound of dying (owner, 2026-12-27 03:20)
Owner: "When you're dying all sounds should start to get more and more distorted as you get closer to the death moment. Ofc let's balance the distortion so the music still sounds tuff."
Sample (mixed here, sent to the owner 03:22, not judged yet): dying-sound/dying-sound-sample.mp4, recipe dying-sound/sample.py.

## Rule
- a = 0 at the start of second wind, 1 at the last lead-up beat: (time / window)^1.6. With the extra round (Mom, Easy) it goes over both rounds and never falls back in between.
- GAME SOUNDS (steps, voices, shots): drive, coarser samples, darker (2.3 kHz at the end), a slow wobble; the loudness stays the same, never louder.
- MUSIC, in our own player: the bass under 180 Hz untouched, warm drive on the rest, at most 45 % of it. The beat stays clear.
- He makes the drop: everything clean at once, on the drop. He misses: everything off at once (second-wind-cut).
- Early third headshot: clean on the beat where the song jumps. Pause: the filter holds. Load, restart, laptop, menu: always clean.
- Outside second wind nothing changes.

## How
- Music: a few lines in swb_player.rs where the block is filled (f32, no libm: a rational soft clip instead of tanh, a one-pole for the 180 Hz split).
- Game sounds: the finished mix of the game's own device, not each sound: hook the write to the device (WASAPI IAudioRenderClient GetBuffer / ReleaseBuffer) of the DirectSound /
  OpenAL client. The song goes out through waveOut = another client, it must be told apart. NOT PROVEN: first find out in a running game which client carries what, with and without DSOAL
  (dsmute.rs says Sound.dll takes the system dsound.dll by COM). If that fails: the driver's own distortion effect (dsoal-aldrv.dll has AL_EFFECT_DISTORTION), only with DSOAL.
- The filter runs on the sound thread: no waiting, no memory requests, no logging in it. Off = the bytes are untouched (compare them).
- Switch `dying_sound` (needs second_wind_beat).
## Proof
A recorded window (procloop, as clip_second_wind_beat.py): the game's part gets more distorted by a measured number (harmonics of a known test tone), loudness within 2 dB, bass of the song within 1 dB,
clean within 50 ms after the drop, silence after a miss, no crackle, load in the middle = clean. A clip with sound for the owner.
