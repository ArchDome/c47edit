"""Scratch: wire the first_person switch (features.ini, build_mod's c47menu.ini, README, FIXES)."""
import os
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); C47 = os.path.join(T, "..")

def sub(rel, old, new, enc="utf-8"):
    p = os.path.join(C47, rel); raw = open(p, "rb").read(); crlf = b"\r\n" in raw
    s = raw.decode(enc).replace("\r\n", "\n")
    assert old in s, (rel, old[:60]); s = s.replace(old, new, 1)
    if crlf: s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode(enc))

sub("tools/build_mod.py", 'if on("ingame_graphics") or on("laptop_keys") or on("menu_keys"):',
    'if on("ingame_graphics") or on("laptop_keys") or on("menu_keys") or on("first_person"):')
sub("tools/build_mod.py",
    '"[Menu]\\nInGameGraphics=%d\\nLaptopKeys=%d\\nMenuKeys=%d\\n"\n'
    '                        % (on("ingame_graphics"), on("laptop_keys"), on("menu_keys")))',
    '"; FirstPerson=1: V in a mission toggles a first-person camera (eye height, mouse turns 47).\\n"\n'
    '                        "[Menu]\\nInGameGraphics=%d\\nLaptopKeys=%d\\nMenuKeys=%d\\nFirstPerson=%d\\n"\n'
    '                        % (on("ingame_graphics"), on("laptop_keys"), on("menu_keys"), on("first_person")))')
sub("tools/build_mod.py", '("laptop keys", "laptop_keys"), ("menu keys", "menu_keys"))',
    '("laptop keys", "laptop_keys"), ("menu keys", "menu_keys"), ("first person", "first_person"))')
sub("mod/features.ini", "menu_keys = yes\n",
    "menu_keys = yes\n"
    "; first person: V in a mission switches the camera to 47's eyes and back (smooth). Mouse turns 47, shots use the\n"
    ";   game's own aiming (the stock camera has no up/down look). The gun is not drawn in first person yet.\n"
    ";   Same plugin (scripts\\c47menu.asi)\n"
    "first_person = yes\n")
sub("mod/handmade/README - Remastered and Restored.txt", "  Same plugin; the switches are in scripts\\c47menu.ini.\n",
    "- First person: V in a mission switches the camera to 47's eyes and back (the game's own aiming; the gun is\n"
    "  not shown in first person yet).\n"
    "  Same plugin; the switches are in scripts\\c47menu.ini.\n", enc="latin-1")
sub("tasks/FIXES.md", "- [ ] **First-person mode (asked 2026-11-29)**: walk around and shoot in first person, with 47's gun visible in\n"
    "      his hand.",
    "- [ ] **First-person mode (asked 2026-11-29)**: walk around and shoot in first person, with 47's gun visible in\n"
    "      his hand. STEP 1 DONE (switch `first_person`, c47menu, key V): the gameplay camera's update (MouseConCam,\n"
    "      HitmanDlc 0xfce7000..0xfce7ec9) eases its follow distance [esi+0x51] to [esi+0x55] = 150.0 / 100.0\n"
    "      (immediates at 0xfce7152 / 0xfce715b), then raycasts and sets pos = target + offset via [cam+8]->vfunc\n"
    "      0x160(matrix, pos). Distance 0 = camera at the target, 181 cm above 47's feet: no head in view, turning,\n"
    "      walking and the game's aiming all work (tests/test_first_person.py). NOT YET: (a) up/down look - the stock\n"
    "      camera has a fixed pitch (vertical mouse unused; view dir [esi+0x2d] from 0xfce6300 with mouse x only);\n"
    "      (b) the gun in view - 47 holds it low, the game has no view model: next try = in first person, set the\n"
    "      held weapon object's world matrix each frame to camera matrix x offset (after the camera set call at\n"
    "      0xfce7eb1), or a camera-attached copy of the weapon mesh. Original notes:")
print("wired")
