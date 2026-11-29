"""Scratch: repair the c47menu.ini block in build_mod.py (heredoc turned the escapes into raw line breaks)."""
import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build_mod.py")
s = open(p, "rb").read().decode("utf-8")
a = s.index('            with open(os.path.join(RELEASE, "scripts", "c47menu.ini")')
b = s.index('% (on("ingame_graphics"), on("laptop_keys")))', a) + len('% (on("ingame_graphics"), on("laptop_keys")))')
new = ('            with open(os.path.join(RELEASE, "scripts", "c47menu.ini"), "w", newline="\\r\\n") as f:\n'
       '                f.write("; Remastered and Restored menu tweaks (needs the Ultimate ASI Loader, e.g. from the widescreen fix)\\n"\n'
       '                        "; InGameGraphics=1: Options > Graphics also works during a mission (light settings apply and are\\n"\n'
       '                        ";   saved; resolution, colour depth and display driver still change from the main menu only).\\n"\n'
       '                        "; LaptopKeys=1: on the laptop Backspace = back a page, Esc = the power button (start the mission).\\n"\n'
       '                        "[Menu]\\nInGameGraphics=%d\\nLaptopKeys=%d\\n" % (on("ingame_graphics"), on("laptop_keys")))')
s = s[:a] + new + s[b:]
open(p, "wb").write(s.encode("utf-8"))
print("fixed")
