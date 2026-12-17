"""Remastered and Restored: detection tuning, every number that decides how fast a guard notices 47 (feature
`detection_tuning`, off by default; c47menu detection.rs; tasks/notes/detection-tuning.md).

Data, not code: build_mod.py writes ini_text() into c47menu.ini as [Detection] (Enabled = the feature, every other key
at its stock value), and tools/presets/suspicion.ini is made from the same table (python tools/detection_tuning.py
--write-preset rewrites it; nothing else happens without that flag). The plugin reads the section once at game start,
so the owner edits scripts\\c47menu.ini between runs and restarts the game - no rebuild.

Each row: (key, stock, more forgiving, harder, comment). "Stock" for the engine rows is the game's own value; for the
suspicion-meter rows it is the number suspicion.rs / meter.rs had built in before this section existed.
Numbers that already have their own ini section (hearing in [Noise], disguise checks in [Alert]) are listed in
RELATED for the preset file; they are not repeated in [Detection], so there is one place to change each.
"""
import os, sys

ENGINE = [
    ("VisRangePercent", 100, 75, 125, "how far guards can see, % of each script's SetVisRange (stock Guard.sdl: 30 m relaxed / 50 m alert)"),
    ("VisSpeedPercent", 100, 75, 125, "% of SetVisRange's second number (Guard.sdl: 2 relaxed / 50 alert; its exact effect is still open)"),
    ("FovH", 140, 110, 160, "view cone, full horizontal angle in degrees (stock 140 = 70 each side; the dogs' scripts set 270)"),
    ("FovV", 90, 70, 100, "view cone, full vertical angle in degrees (stock 90)"),
    ("NearCm", 200, 120, 300, "closer than this a guard sees 47 whatever way he faces (cm)"),
    ("LostSightMs", 1000, 700, 2000, "how long after 47 leaves a guard's view the guard's script is told he is gone (ms)"),
]
METER = [
    ("Rise", 500, 350, 700, "suspicion meter: thousandths of a full meter per second at every factor 100 %"),
    ("Decay", 150, 250, 100, "thousandths per second it falls once a guard stops seeing grounds"),
    ("DecayAfterMs", 1500, 1000, 2500, "how long the meter waits before it falls (ms)"),
    ("FullHoldMs", 10000, 6000, 15000, "a full meter stays full this long after the guard last saw 47 (ms)"),
    ("FullNearCm", 500, 300, 800, "distance factor 100 % up to here (cm)..."),
    ("ZeroFarCm", 3000, 2000, 4000, "...falling to 0 % here (cm)"),
    ("ConeFullDeg", 30, 25, 40, "angle off the guard's facing that counts 100 % (degrees)..."),
    ("ConeEdgeDeg", 60, 50, 80, "...up to here it counts ConeEdgePercent, beyond it 0 (keep it >= FovH / 2: see the note, finding 4.1)"),
    ("ConeEdgePercent", 30, 20, 50, "factor between ConeFullDeg and ConeEdgeDeg (%)"),
    ("Crouch", 50, 40, 60, "stance factor while crouched (c47menu crouch) (%)"),
    ("Sneak", 70, 55, 80, "stance factor in the game's sneak walk (%)"),
    ("Drag", 300, 250, 400, "action factor: dragging a body (%)"),
    ("Armed", 250, 200, 350, "action factor: a weapon in hand (%)"),
    ("Running", 150, 120, 200, "action factor: running (%)"),
    ("Still", 60, 40, 80, "action factor: standing still (%)"),
    ("RunSpeed", 350, 400, 300, "faster than this counts as running (cm/s)"),
    ("StillSpeed", 30, 40, 20, "slower than this counts as standing still (cm/s)"),
    ("Disguise", 25, 15, 40, "factor in a disguise that isn't the guard's own outfit (%)"),
    ("Trespass", 100, 80, 130, "zone factor where 47 may not be (HitmanNotAllowedHere) (%)"),
    ("Hostile", 200, 150, 300, "zone factor in a hostile area (RR_HostileZone) (%)"),
    ("EasyPercent", 60, 50, 70, "Easy difficulty multiplier (%)"),
    ("ProPercent", 140, 130, 170, "Professional difficulty multiplier (%)"),
    ("MeterSizePercent", 100, 100, 100, "the meter's size, % of 1/16 of the screen height"),
    ("MeterTopPercent", 10, 10, 10, "the meter's distance from the top of the screen, % of its height"),
    ("MeterFlashMs", 1000, 1000, 1000, "how long a full meter flashes (ms)"),
]
ROWS = ENGINE + METER
# numbers with their own section today (section, key, stock, forgiving, harder, comment)
RELATED = [
    ("Noise", "FootWalk", 600, 400, 800, "how far guards hear 47 walk (cm; game: 10 m whatever he does)"),
    ("Noise", "FootRun", 1500, 1000, 2000, "how far guards hear 47 run (cm)"),
    ("Noise", "FootSneak", 150, 100, 250, "sneak walk (cm)"),
    ("Noise", "FootCrouch", 100, 60, 150, "crouched (cm)"),
    ("Noise", "HeardFootstep", 80, 50, 120, "suspicion a heard footstep adds (thousandths)"),
    ("Alert", "Level1Range", 500, 350, 700, "alert level 1: a guard this close doubts a disguise (cm)"),
    ("Alert", "Level1SpotMs", 4000, 6000, 2500, "...and sees through it after this long (ms)"),
    ("Alert", "Level2Range", 800, 600, 1000, "alert level 2 (lockdown) range (cm)"),
    ("Alert", "Level2SpotMs", 1500, 2500, 1000, "alert level 2 time (ms)"),
    ("Alert", "BlownSpotMs", 800, 1500, 500, "an outfit already seen through (ms)"),
]


def ini_text(enabled):
    """The [Detection] section for c47menu.ini (stock values; Enabled = the feature)."""
    t = ("; [Detection] (feature detection_tuning; c47menu detection.rs; tasks/notes/detection-tuning.md): every number\n"
         ";   that decides how fast a guard notices 47. Read at game start (edit, then restart the game). Enabled=0 = the\n"
         ";   game and the suspicion meter as they are. Defaults = stock. Presets: tools/presets/suspicion.ini. The\n"
         ";   suspicion meter rows need [Menu] Suspicion=1. Hearing: [Noise]. Disguise checks: [Alert].\n"
         "[Detection]\nEnabled=%d\n" % (1 if enabled else 0))
    for key, stock, _f, _h, note in ROWS:
        t += "; %s\n%s=%d\n" % (note, key, stock)
    return t


def preset_text():
    """tools/presets/suspicion.ini: a table of every number, then one section per column, ready to paste."""
    w = max(len(r[0]) for r in ROWS) + 2
    line = lambda k, s, f, h, n: ";   %-*s %8s %10s %8s  %s\n" % (w, k, s, f, h, n)
    t = ("; Detection presets (made by tools/detection_tuning.py --write-preset; the numbers live in that file).\n"
         "; Use: copy one section below into scripts\\c47menu.ini, rename it [Detection], set Enabled=1, restart the game.\n"
         "; 'Stock' = the game's own numbers (engine rows) / the suspicion meter as built (meter rows).\n;\n")
    t += line("key", "stock", "forgiving", "harder", "what it is")
    for k, s, f, h, n in ROWS:
        t += line(k, s, f, h, n)
    t += ";\n; Related numbers with their own section (change them there):\n"
    for sec, k, s, f, h, n in RELATED:
        t += line("[%s] %s" % (sec, k), s, f, h, n)
    for col, name in ((1, "Stock"), (2, "Forgiving"), (3, "Harder")):
        t += "\n[Detection.%s]\nEnabled=1\n" % name
        for r in ROWS:
            t += "%s=%d\n" % (r[0], r[col])
        t += "; related ([Noise] / [Alert]):\n"
        for r in RELATED:
            t += "; [%s] %s=%d\n" % (r[0], r[1], r[col + 1])
    return t


if __name__ == "__main__":
    if sys.argv[1:] == ["--write-preset"]:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "presets", "suspicion.ini")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", newline="\n") as f:
            f.write(preset_text())
        print("wrote", p)
