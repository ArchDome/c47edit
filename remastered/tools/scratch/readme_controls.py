"""Scratch: add a 'New controls' section to the player README (before Credits)."""
import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "mod", "handmade", "README - Remastered and Restored.txt")
raw = open(p, "rb").read(); crlf = b"\r\n" in raw
s = raw.decode("latin-1").replace("\r\n", "\n")
anchor = "Credits\n-------\n"
add = ("New controls (with the Ultimate ASI Loader from the widescreen fix)\n"
       "------------------------------------------------------------------\n"
       "  V                in a mission: camera over the shoulder -> first person -> classic\n"
       "  Arrow keys       in menus and on the laptop: move between buttons (Left/Right also move a selected slider)\n"
       "  Enter            click the button the arrow keys chose (level list: Enter selects, Enter again starts)\n"
       "  Backspace        laptop: back a page\n"
       "  Esc              laptop: the power button (closes the laptop / starts the mission)\n"
       "  Ctrl+= / Ctrl+-  HUD size\n"
       "Arrow keys still steer 47 in missions. Every one of these can be switched off in the installer (or in\n"
       "scripts\\c47menu.ini / scripts\\c47hud.ini).\n\n")
assert anchor in s and "New controls" not in s
s = s.replace(anchor, add + anchor, 1)
if crlf: s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("latin-1")); print("ok")
