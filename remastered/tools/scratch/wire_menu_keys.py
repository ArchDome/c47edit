"""Scratch: wire the menu_keys switch (features.ini, build_mod's c47menu.ini, README, FIXES, plugin docstring)."""
import os
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); C47 = os.path.join(T, "..")

def sub(rel, old, new, enc="utf-8"):
    p = os.path.join(C47, rel); raw = open(p, "rb").read(); crlf = b"\r\n" in raw
    s = raw.decode(enc).replace("\r\n", "\n")
    assert old in s, (rel, old[:50]); s = s.replace(old, new, 1)
    if crlf: s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode(enc))

sub("tools/build_mod.py", 'if on("ingame_graphics") or on("laptop_keys"):',
    'if on("ingame_graphics") or on("laptop_keys") or on("menu_keys"):')
sub("tools/build_mod.py",
    '"; LaptopKeys=1: on the laptop Backspace = back a page, Esc = the power button (start the mission).\\n"\n'
    '                        "[Menu]\\nInGameGraphics=%d\\nLaptopKeys=%d\\n" % (on("ingame_graphics"), on("laptop_keys")))',
    '"; LaptopKeys=1: on the laptop Backspace = back a page, Esc = the power button (start the mission).\\n"\n'
    '                        "; MenuKeys=1: arrow keys move between the buttons of any menu / laptop screen, Enter clicks.\\n"\n'
    '                        "[Menu]\\nInGameGraphics=%d\\nLaptopKeys=%d\\nMenuKeys=%d\\n"\n'
    '                        % (on("ingame_graphics"), on("laptop_keys"), on("menu_keys")))')
sub("tools/build_mod.py", '(("in-game graphics", "ingame_graphics"), ("laptop keys", "laptop_keys"))',
    '(("in-game graphics", "ingame_graphics"), ("laptop keys", "laptop_keys"), ("menu keys", "menu_keys"))')
sub("mod/features.ini", "laptop_keys = yes\n",
    "laptop_keys = yes\n"
    "; menus by keyboard: arrow keys move between the buttons of any menu or laptop screen (main menu, level list,\n"
    ";   options, laptop), Enter clicks the chosen one (in the level list: Enter selects, Enter again starts).\n"
    ";   Mouse use is unchanged; arrows still steer 47 in missions. Same plugin (scripts\\c47menu.asi)\n"
    "menu_keys = yes\n")
sub("mod/handmade/README - Remastered and Restored.txt", "  Same plugin; both switches are in scripts\\c47menu.ini.\n",
    "- Menus by keyboard: arrow keys move between the buttons of every menu and laptop screen, Enter clicks.\n"
    "  Same plugin; the switches are in scripts\\c47menu.ini.\n", enc="latin-1")
sub("tasks/FIXES.md", "- [ ] **Menus by keyboard (asked 2026-11-29)**: stock menus are mouse-driven: Enter picks the default / next,\n"
    "      Esc goes back, arrows do nothing (level list ignores arrows, wheel and hover). Doable as a c47menu feature:\n"
    "      per screen (main menu, profile, level list, options) a list of hotspots, arrows move the menu cursor\n"
    "      between them, Enter clicks. Needs: the menu cursor's position variable and the active screen (state\n"
    "      controller's state name). Not started.\n",
    "- [x] **Menus by keyboard** (2026-11-29, switch `menu_keys`, plugin `c47menu`): arrows move between the shown\n"
    "      buttons of any menu / laptop screen, Enter clicks the chosen one. Generic, no per-screen tables: window\n"
    "      objects (+0x08 pos rel. to parent, +0x20 half size, +0x34 name, +0x3c flags 0x00100000 = shown, +0x44\n"
    "      parent); buttons = vtable HitmanDlc 0xfeb8be8 (also level-list rows, laptop buttons, check boxes, slider\n"
    "      knobs); the cursor lives in the ZWindows root (0xfeb86e8) as doubles +0xd6/+0xde (window px; 0xfd45550\n"
    "      clamps, moves MousePointer_* (0xfeb3ce0), hover test). Writing them + Enter -> button down, key-up ->\n"
    "      button up = a real click. Only while a MousePointer is shown: in missions arrows still steer 47 (the\n"
    "      user's Hitman.cfg maps them to run / back / turn). Sliders still need the mouse. Test:\n"
    "      `tests/test_menu_keys.py`.\n")
print("wired")
