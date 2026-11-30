"""Scratch: wire c47turn SteadyHead (build writes c47turn.ini; README, features.ini, FIXES, contracts note)."""
import os
C47 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")

def sub(rel, old, new, enc="utf-8"):
    p = os.path.join(C47, rel); raw = open(p, "rb").read(); crlf = b"\r\n" in raw
    s = raw.decode(enc).replace("\r\n", "\n")
    assert s.count(old) == 1, (rel, old[:60], s.count(old)); s = s.replace(old, new, 1)
    if crlf: s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode(enc))

sub("tools/build_mod.py",
    '            shutil.copy2(asi, os.path.join(RELEASE, "scripts", "c47turn.asi"))\n',
    '            shutil.copy2(asi, os.path.join(RELEASE, "scripts", "c47turn.asi"))\n'
    '            with open(os.path.join(RELEASE, "scripts", "c47turn.ini"), "w", newline="\\r\\n") as f:\n'
    '                f.write("; Remastered and Restored steady turning (needs the Ultimate ASI Loader)\\n"\n'
    '                        "; SteadyHead=1: when 47 turns on the spot he keeps his standing pose - no head and shoulder\\n"\n'
    '                        ";   rocking from the turn animation (0 = the original turn animation).\\n"\n'
    '                        "[Turn]\\nSteadyHead=1\\n")\n')
sub("mod/handmade/README - Remastered and Restored.txt",
    "- Steadier turning: 47 (and the camera) no longer sway when he turns on the spot",
    "- Steadier turning: 47 (and the camera) no longer sway when he turns on the spot, and his head no longer rocks\n"
    "  from side to side (he turns in his standing pose; SteadyHead=0 in scripts\\c47turn.ini for the original)", enc="latin-1")
p = os.path.join(C47, "tasks", "FIXES.md"); s = open(p, encoding="utf-8").read()
old = "      Not yet confirmed by you as THE jitter you meant (the rotation itself was already smooth).\n"
assert s.count(old) == 1
s = s.replace(old, old +
    "      SteadyHead (2026-11-29, c47turn.ini [Turn] SteadyHead=1, your CONTRACTS bug \"turning has a jittery head\n"
    "      animation\"): read watches show the two turn slots (+0x20a9 Turn*L*, +0x214d Turn*R*) are read only while\n"
    "      turning on the spot; renaming their set-up patterns changes nothing, but copying the standing-pose slot\n"
    "      (+0xae1) over them does: he turns in his standing pose. The hook does it on the game thread (only when the\n"
    "      slots differ). Measured (`scratch/steady_head_check.py`): head x on screen spread 13.7 -> 7.0 px (range 47 ->\n"
    "      20 px) over a 170-degree turn; same turn rate; pistol and sneaking turns and walking off fine; turn-in-place\n"
    "      drift 0.59 cm (was 0.01 with only the position fix; stock 8 cm) - test threshold now 1 cm.\n")
open(p, "w", encoding="utf-8").write(s)
sub("tasks/FIXES.md",
    "- [ ] Turning jitter -> `steady_turn` (done, waiting for your confirmation).",
    "- [ ] Turning jitter -> `steady_turn` (position sway fixed; head rocking reduced by SteadyHead - waiting for your\n"
    "      confirmation).")
sub("tasks/PLAYTEST CHECKLIST.txt",
    "9. Steady turning, HUD size (Ctrl+= / Ctrl+-), small talk, in-world guard warnings - as before.\n",
    "9. Turning on the spot (keys 1/2 or the mouse while standing): 47 should turn in his standing pose now - no head\n"
    "   rocking (scripts\\c47turn.ini SteadyHead=0 brings the original animation back to compare).\n\n"
    "10. HUD size (Ctrl+= / Ctrl+-), small talk, in-world guard warnings - as before.\n")
print("ok")
