"""Scratch: add the c47menu features + findings to the docs (one-off; Write tool avoids heredoc escape damage)."""
import os
C47 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")

def edit(rel, anchor, add, after=True, enc="utf-8"):
    p = os.path.join(C47, rel); raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode(enc).replace("\r\n", "\n")
    assert anchor in s, (rel, anchor[:40])
    s = s.replace(anchor, anchor + add if after else add + anchor, 1)
    if crlf: s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode(enc))

edit("mod/handmade/README - Remastered and Restored.txt",
     "- HUD scaling: the HUD keeps its size at high resolutions",
     "- Options > Graphics works during a mission (the game greys it out there): shadows, texture quality, filtering\n"
     "  and vertex lighting change and are saved; resolution, colour depth and display driver still change from the\n"
     "  main menu (scripts\\c47menu.asi; needs the Ultimate ASI Loader that comes with the widescreen fix).\n"
     "- Laptop keys: Backspace = back a page, Esc = the power button (closes the laptop / starts the mission).\n"
     "  Same plugin; both switches are in scripts\\c47menu.ini.\n", after=False, enc="latin-1")

edit("plugins/README.md", "c47turn (steady turning on the spot, code cave in HitmanDlc)",
     ", c47menu (Graphics in game + laptop keys: byte patch, code cave and a window subclass; switches in"
     " c47menu.ini)")

edit("tasks/FIXES.md", "## Done 2026-11-28 (all verified in game)\n",
     "- [x] **Options > Graphics during a mission** (2026-11-29, switch `ingame_graphics`, plugin `c47menu`): the game\n"
     "      greys the entry out whenever a scene sits under the options (HitmanDlc 0xfd2bf8d: scene count > 1 ->\n"
     "      button flag 0x10); `jle` -> `jmp`. Measured mid-mission: Ok keeps the mission running (47's position and the\n"
     "      clock carry on), light settings are written to the game's ini IN PLACE (e.g. `ShadowDetail 2` -> `0`,\n"
     "      `DisableLight` added, every other line untouched), Hitman.cfg is rewritten byte-identical. Resolution,\n"
     "      colour depth and display driver are ignored mid-mission (neither applied nor saved); from the main menu they\n"
     "      apply live but are never written to the ini either (stock behaviour). Test: `tests/test_ingame_graphics.py`.\n"
     "- [x] **Laptop keys** (2026-11-29, switch `laptop_keys`, plugin `c47menu`): Backspace = back a page, Esc = the\n"
     "      power button. Stock: Enter/Esc page forward/back (window messages; Backspace already went back too), the\n"
     "      power button's handler (0xfd39900) sends the state controller \"StateExit\". The laptop main state's update\n"
     "      (vtable +0x8c, 0xfd39970) is also the MAIN MENU's, so the hook only counts while more than one scene is\n"
     "      loaded; it stamps \"laptop up\" and runs StateExit on request; a window subclass swallows Esc (request) and\n"
     "      passes Backspace on as Esc. Also closes the F2 laptop in a mission. Main menu, options, mission Esc unchanged\n"
     "      (`scratch/try_menu_keys_regress.py`, stock vs plugin). Test: `tests/test_laptop_keys.py`.\n"
     "- [ ] **Menus by keyboard (asked 2026-11-29)**: stock menus are mouse-driven: Enter picks the default / next,\n"
     "      Esc goes back, arrows do nothing (level list ignores arrows, wheel and hover). Doable as a c47menu feature:\n"
     "      per screen (main menu, profile, level list, options) a list of hotspots, arrows move the menu cursor\n"
     "      between them, Enter clicks. Needs: the menu cursor's position variable and the active screen (state\n"
     "      controller's state name). Not started.\n"
     "- [ ] **In-mission save / load (asked 2026-11-29; BACK BURNER)**: the engine has no mid-mission save. What\n"
     "      exists: the profile (Hitman.sav: HitmanSave / LevelSave / CurrentSavegame = credits, level, clothes,\n"
     "      weapons, ammo between missions; StateSavegame.cpp) and a pathfinder cache (\"Saved tree:\"). A real save\n"
     "      means serialising every NPC's script VM state, AI/animation state, positions, doors, items, alarms - no\n"
     "      engine support. Most promising route: a same-session SNAPSHOT (quicksave/quickload) of the engine's own\n"
     "      heap (ZSysMem arena + GSC VM memory) while the level's GPU resources stay loaded; lockstep runs already\n"
     "      show level loads are deterministic, which may even allow restoring after a fresh load of the same level.\n"
     "      Research first: what lives outside ZSysMem (render objects, sound, DirectInput), and a headless test that\n"
     "      snapshots, plays on, restores and compares. Risky; weeks rather than days.\n"
     "- [x] **menu_smoke C1_1 was a false OK** (found 2026-11-29): C1_1's first laptop runs its arrival cutscene\n"
     "      underneath; the power-button click did not close it, yet the check passed (a Pop Scene came from the\n"
     "      cutscene and 47 exists under the laptop). TODO: menu_smoke should also require game time to advance and 47\n"
     "      to be visible (no laptop on screen).\n")

edit("tools/re/HEADLESS.md", "\n", "", after=True)   # touch: keeps line endings
p = os.path.join(C47, "tools", "re", "HEADLESS.md"); s = open(p, encoding="utf-8").read()
s += ("\n## Keys the engine polls (2026-11-29)\n"
      "system.dll's key query (ZSysInterface vtable +0x48) is `GetAsyncKeyState` - the physical keyboard. Posted\n"
      "messages never reached it, and the user's own typing did. Every Game now points system.dll's import at a stub\n"
      "reading a private 256-byte table that key_down/key_up keep current (`RR_NO_KEYTAB=1` = old behaviour). Most\n"
      "game input is message-based (keymaps, laptop pages); the polled path matters for e.g. the laptop main state.\n"
      "`g.menu_drag(x0, y0, x1, y1)` drags with the button held (sliders ignore clicks on the track).\n")
open(p, "w", encoding="utf-8").write(s)
print("docs updated")
