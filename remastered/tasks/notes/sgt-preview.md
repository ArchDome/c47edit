# sgt-preview (2026-12-02)
`python tools/render_sgt.py <file.sgt> [...] [--all] [--out DIR] [--max S]` renders DirectMusic segments to WAV
(default out `J:\GameDev\C47\music-preview\<folder>\<name>.wav`, git-ignored game data; Low/ duplicates skipped unless --low).

- Real DirectMusic unreachable: dmime.dll exists only in SysWOW64 (32-bit) and only 64-bit Python is installed.
- So: pure-Python/numpy software synth. Segment = RIFF DMSG: `segh` (length ticks, PPQ 768), tempo track `tetr`
  (12-byte items), sequence track `seqt/evtl` (20-byte items, note-ons only here), band track DMBT -> `bins`
  (patch, PChannel, pan, vol) + DMRF filename of the .dls. DLS = PCM16 mono waves, regions, loops, art1 (EG1 + pan).
- Not modelled: filters, LFOs, pitch EG, reverb/chorus, curves; envelope/loudness is approximate. Each file is
  peak-normalised to -1 dBFS, so loudness differs from in-game. Style1.sty is not needed (no style/chord tracks).
- Verified: all 28 non-Low segments render, no missing PChannels, non-silent, no clipping; can't listen.
  Mellow Fighting: 87.3 s, 249 notes (Romania Fighting: 87.3 s, 405 notes - same length, sparser arrangement).
- Segments loop in game (dwRepeats set); the WAV is one pass plus release tail (capped at 90 s + 3 s tail).
