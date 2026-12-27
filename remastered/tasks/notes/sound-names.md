# sound-names: test games with sound no longer crash each other (2026-12-25)

## The fault (in the original Sound.dll, not in the mod)
Sound.dll plays its streams (Sounds/HitmanIntro.wav, the intro's music, for one) in a thread of its own. Its constructor (+0x5e80) makes three auto-reset events
**by name**: StartStream, StopStream, TerminateStreamThread. Such names are shared by every program of the Windows session;
the hidden desktop does not separate them. Game B queues a stream and sets StartStream (+0x7167): Windows wakes one waiting
thread, maybe game A's (+0x7617). A has nothing queued, its lookup (+0xaf30) answers NULL, and +0x764a writes to it: c0000005 at
sound.dll+0x764a, stack ref +0x1297e. The old "3+ instances with sound crash" in headless.py was this.
Read in the code, not tried: every game that closes sets TerminateStreamThread, which can end another game's stream thread
(no more streams there, no crash); StopStream can end another game's stream.

Proof (pt-1226's install, C1_4, private names, one run): 20 s fine, then StartStream set from another process: dead at once at +0x764a.

## The fix (tools only)
tools/re/headless.py: every game whose ini has a SoundDll line gets three names of its own, same lengths, written when the DLL is mapped,
before any of its code runs (stream_names, stream_name_patches). Start-up then checks that the events exist under the new names
(own_streams) and raises if Sound.dll runs with the shared ones, so a test game cannot reach the owner's game unnoticed.
Deaf games (the default) never load Sound.dll. New for games with sound and nothing else to patch: the debugger thread is attached at the start.

Not covered: tools that start the game without headless.py (c47test.py, c47menu.py: the owner's own start), and worktrees without this commit:
their games still use the shared names, among themselves and with the owner's game.

## The owner's game
None of his 12 crash files in playtests/ is in sound.dll. One game alone is safe from this unless a stream is ordered and dropped again before its
thread wakes; that is read in the code, never seen. A NULL check at +0x764a and private names in c47menu would close both. Not done: his call.

## Tests
- test_sound_names_units.py (no game): PASS; --stock FAIL.
- test_sound_two_games.py (two games with sound in the start-up intro, on a copy of playtest 044, one run each):
  own names: both alive, each ordered 1 stream and its own thread took it: PASS.
  --shared (one set of names for this pair only): both alive, but game 1's stream was never taken by its own thread (0 of 1), game 2's thread
  woke twice: FAIL, as it must. So the fault has two faces: a crash when the woken game has nothing queued, silence when it has.
- Not run: the full suite, and any other test with sound on this commit.
