# Playtest companion

A window to keep open next to the game while you playtest. Talk, and your notes are written for you with
timestamps that line up with the game's own log, screenshots and crashes.

## Start it

Double-click **`Playtest Companion.bat`**. The first time, it sets itself up (Python packages into
`J:\Tools\playtest_companion_env`, then a ~460 MB speech model on the first start). Nothing goes on C:.

It always follows the **newest playtest folder** (`playtests/NNN .../`), and switches by itself when a new one appears.

## Left: voice notes

- Press **Start listening** once (the speech model needs a few seconds to load first).
- Just talk. Every sentence lands as a timestamped line. Fillers like "um" and "uh" are dropped.
- Say **"hey, new issue"** to start a numbered issue (it records the time and the level you are on), describe it,
  then say **"issue closed"**. The **New issue** / **Close issue** buttons do the same.
- You can edit the text at any time, even while it is still adding lines; new speech is added at the end.
- The notes save themselves every second to `Feedback/voice_notes_<date>.md` in the playtest folder, next to the
  screenshots and crash files. Reopening the companion the same day carries on in the same file.
- With **Mark crashes/screenshots in notes** on, crashes, deaths and F12 screenshots also get a `>` line in the
  notes, so you can see what you were saying around them.
- **Ctrl+N** opens a new issue, or closes the open one, and puts the cursor in it so you can type.
- **Send to Claude** closes any open issue, saves, and appends the new part of the notes (plus the names of new
  screenshots and crash files) to `playtests/companion_inbox.md`. The coordinator session watches that file and
  reads the playtest's Feedback folder. A one-line message is also copied to the clipboard to paste into the chat.
- **Pause listening** whenever you talk to someone else: the mic hears the whole room.

## Right: what the game did

One row per event, with the time: game launched, level loaded, screenshot taken, player died, save loaded,
game closed, game crashed (with the game's uptime). It reads the playtest's `Feedback` folder, and notices a crash
either from a new `crash_*.txt` or from `hitman.exe` (from that playtest folder) disappearing without a normal quit.
A normal quit is recognised by the game's own `exit` line in the session log (written on every real exit, including the menu's
Quit, which sends no WM_CLOSE) or by WM_CLOSE in focus_log.txt.
Double-click a row to open its file. The latest screenshots show underneath; click one to open it.
**Open Feedback folder** opens the folder.

The companion only reads the game's files and never touches the game itself: no injecting, no moving windows,
no mouse, no closing anything. The only file it writes is the voice notes file.

## Options (for the curious)

Pass these to the .bat or to `companion.py`:

- `--listen` start listening as soon as the model is ready
- `--model base.en` a smaller, faster model (default `small.en`); `--device cuda` to use the graphics card
  (needs the CUDA libraries installed, so CPU is the default)
- `--playtest "<folder>"` watch a particular playtest instead of the newest
- `--check` print the event log in the console and quit (writes nothing); with `--wav file.wav` it also
  transcribes that file to test the speech part
