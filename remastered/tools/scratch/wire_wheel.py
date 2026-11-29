"""Scratch: document WheelItems (README, features.ini, c47menu.ini via build_mod, FIXES, checklist, plugin header)."""
import os
C47 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")

def sub(rel, old, new, enc="utf-8"):
    p = os.path.join(C47, rel); raw = open(p, "rb").read(); crlf = b"\r\n" in raw
    s = raw.decode(enc).replace("\r\n", "\n")
    assert s.count(old) == 1, (rel, old[:60], s.count(old)); s = s.replace(old, new, 1)
    if crlf: s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode(enc))

sub("mod/handmade/README - Remastered and Restored.txt",
    "                   press again for the next one you carry (keys and items in scripts\\c47menu.ini)\n",
    "                   press again for the next one you carry (keys and items in scripts\\c47menu.ini)\n"
    "  Mouse wheel      in a mission: step through your items; the one you stop on is taken after a moment\n", enc="latin-1")
sub("mod/handmade/README - Remastered and Restored.txt",
    "  6 = SMG / rifle / shotgun - straight into your hand; press again for the next one you carry. Same plugin.\n",
    "  6 = SMG / rifle / shotgun - straight into your hand; press again for the next one you carry. The mouse wheel\n"
    "  steps through all your items the same way. Same plugin.\n", enc="latin-1")
sub("mod/features.ini",
    ";   Keys and item lists in scripts\\c47menu.ini (Quick1..4). Same plugin (scripts\\c47menu.asi)\n",
    ";   The mouse wheel steps through all items (taken 0.7 s after the last notch). Keys and item lists in\n"
    ";   scripts\\c47menu.ini (Quick1..4, WheelItems). Same plugin (scripts\\c47menu.asi)\n")
sub("tools/build_mod.py",
    '                        ";   key again takes the next one you carry.\\n"\n',
    '                        ";   key again takes the next one you carry. WheelItems=1: the mouse wheel steps through the\\n"\n'
    '                        ";   items in a mission and takes the one you stop on 0.7 s after the last notch.\\n"\n')
sub("tools/build_mod.py",
    '                        "Quick3Key=54\\nQuick3=Sub*,Rifle*,GunSawnOffShotgun\\nQuick4Key=0\\nQuick4=\\n"\n',
    '                        "Quick3Key=54\\nQuick3=Sub*,Rifle*,GunSawnOffShotgun\\nQuick4Key=0\\nQuick4=\\nWheelItems=1\\n"\n')
sub("tasks/PLAYTEST CHECKLIST.txt",
    "   - The item menu flashes up for a moment and takes the item. Keys and item lists: scripts\\c47menu.ini.\n",
    "   - The item menu flashes up for a moment and takes the item. Keys and item lists: scripts\\c47menu.ini.\n"
    "   - Mouse wheel: steps through all your items; stop and the highlighted one is taken after ~0.7 s.\n")
p = os.path.join(C47, "tasks", "FIXES.md"); s = open(p, encoding="utf-8").read()
old = "    Soak 2026-11-29 (`re/soak.py 120`"
add = ("    Mouse wheel (2026-11-29, ini WheelItems, test `tests/test_wheel_items.py`): the game ignores WM_MOUSEWHEEL;\n"
       "    now the first notch opens the item menu, every notch steps a row (down = next), and a click takes the\n"
       "    highlighted item 0.7 s after the last notch - all through the game's own PageDown/PageUp. A step sent right\n"
       "    as the menu appears is lost, so the first one waits ~60 ms. Not while a quick key, menu, laptop or console is up.\n")
assert s.count(old) == 1
s = s.replace(old, add + old, 1); open(p, "w", encoding="utf-8").write(s)
sub("plugins/c47menu/src/lib.rs",
    "//!                   the QuickItems section).\n",
    "//!                   the QuickItems section). WheelItems: the mouse wheel steps through the item menu and takes\n"
    "//!                   the highlighted item 0.7 s after the last notch.\n")
print("ok")
