"""Scratch: noise_lure verified -> on; README line back; FIXES entry done; HEADLESS.md note on sound events."""
import os
C47 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")

def sub(rel, old, new, enc="utf-8"):
    p = os.path.join(C47, rel); raw = open(p, "rb").read(); crlf = b"\r\n" in raw
    s = raw.decode(enc).replace("\r\n", "\n")
    assert s.count(old) == 1, (rel, old[:60], s.count(old)); s = s.replace(old, new, 1)
    if crlf: s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode(enc))

sub("mod/features.ini", ";   wall is your \"coin\". Needs script_size_limit. EXPERIMENTAL - not verified in game yet, so off.\nnoise_lure = no\n",
    ";   wall is your \"coin\". Needs script_size_limit.\nnoise_lure = yes\n")
sub("mod/handmade/README - Remastered and Restored.txt",
    "  3 / 4 / 6        in a mission:",
    "  3 / 4 / 6        in a mission:", enc="latin-1")   # (anchor check only)
p = os.path.join(C47, "mod", "handmade", "README - Remastered and Restored.txt")
s = open(p, "rb").read().decode("latin-1")
if "Distractions" not in s:
    nl = "\r\n" if "\r\n" in s else "\n"
    anchor = "New controls (with the Ultimate ASI Loader"
    i = s.index(anchor)
    j = s.rfind(nl + nl, 0, i)          # end of the block before the controls section
    add = (nl + "- Distractions (World of Assassination style): a silenced shot into a wall or the floor 4-12 m from an idle guard"
           + nl + "  who can't see you brings him over to check it out - lure him away from a door.")
    s = s[:j] + add + s[j:]
    open(p, "wb").write(s.encode("latin-1"))

p = os.path.join(C47, "tasks", "FIXES.md"); s = open(p, encoding="utf-8").read()
a = s.index("- [ ] **Noise lure / distraction (experimental, switch `noise_lure`, OFF)**")
b = s.index("- [ ] **First-person mode (asked 2026-11-29)**")
s = s[:a] + (
    "- [x] **Noise lure / distraction (done 2026-11-29, switch `noise_lure`, `tools/rr_lure.py`, test `tests/test_lure.py`)**:\n"
    "      guards have no investigate-the-noise behaviour (Alert.HeardCreepySound only draws the weapon); sound types are\n"
    "      1 shot, 2 gun empty, 3 pain, 4 footstep, 5 door, 6 bullet impact, 7 death, 8 strangled, 9 silent shot - no\n"
    "      item/throw sound, so no coin. The patch adds to Guard.sdl's main Msg_Sound (case 6, impact 4-12 m, 47 unseen,\n"
    "      guard idle): walk over aiming (Alert.SlowApproachAiming), look ~10 s, stand down, back to the post.\n"
    "      Verified headless (C1_2 door guards, 47 8.5 m away, one silenced shot into the street ~4 m from them): both walk\n"
    "      to within 15 cm of the impact, then return to their posts. Why it first looked broken: headless runs leave\n"
    "      Sound.dll out by default (3+ instances with sound crash) and WITHOUT the sound system the AI gets NO Msg_Sound\n"
    "      events at all (no footsteps, shots or impacts) - AI hearing tests need `sound=True` and RUN_ALONE.\n"
    "      Probe (`scratch/lure_probe.py`, prints in every Msg_Sound handler): footsteps reach the main handler while\n"
    "      idle; an alerted guard gets sounds in the Alert sub-state handlers instead.\n") + s[b:]
open(p, "w", encoding="utf-8").write(s)

sub("tools/re/HEADLESS.md",
    "| 3+ instances crash (0xc0000005) | Sound.dll: headless runs leave `SoundDll` out of the ini (`sound=True` keeps it). 6 together start in 5.5 s |",
    "| 3+ instances crash (0xc0000005) | Sound.dll: headless runs leave `SoundDll` out of the ini (`sound=True` keeps it). 6 together start in 5.5 s. NOTE: without Sound.dll the AI hears nothing (no Msg_Sound events: footsteps, shots, impacts) - tests of AI hearing need `sound=True` (and RUN_ALONE) |")
print("ok")
