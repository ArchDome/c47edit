"""Package a save as a SCENARIO for the owner's save browser (tasks/notes/saves-menu.md, owner 12-23: "set up some cool
scenarios for me to test ... 'is it true that when you load this save, then this weird thing happens?'").

    python tools/make_scenario.py SAVE.sav NAME "QUESTION" GAME_DIR

  SAVE.sav   a save file (C47Saves[\\<profile>]\\m<level>_<slot>.sav); its .bmp and .json beside it come along
  NAME       the scenario's file name (letters, digits, - and _; e.g. c1_2_gate_guard_turns)
  QUESTION   what the owner should look at, short (under ~50 characters shows in full): "Does the gate guard turn?"
  GAME_DIR   the game folder of the build it goes into (e.g. a playtest build's Hitman Codename 47 folder)

Writes GAME_DIR\\C47Saves\\Scenarios\\NAME.sav / .bmp / .json; the .json = {"question", "mission", then the save's own
sidecar}. In game: main menu -> Load game -> Scenarios -> the question -> Enter loads it (copied into a free slot).
With fewer arguments it only prints this text. Never touches anything but that one Scenarios folder.
"""
import json, os, re, shutil, sys

def main():
    if len(sys.argv) != 5:
        print(__doc__); sys.exit(2)
    sav, name, question, game = sys.argv[1:5]
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", name): sys.exit("NAME: letters, digits, - and _ only (1-40)")
    if not os.path.isfile(sav) or not sav.lower().endswith(".sav"): sys.exit("no such save: " + sav)
    if not os.path.isfile(os.path.join(game, "hitman.exe")): sys.exit("not a game folder (no hitman.exe): " + game)
    base = sav[:-4]
    side = {}
    try: side = json.load(open(base + ".json", encoding="utf-8", errors="replace"))
    except (OSError, ValueError): print("note: no readable sidecar .json beside the save; the scenario has only the question")
    mission = (side.get("save") or {}).get("mission", "")
    if not mission: print("warning: the mission is unknown (no sidecar): the browser will refuse to load it")
    out = os.path.join(game, "C47Saves", "Scenarios"); os.makedirs(out, exist_ok=True)
    dst = os.path.join(out, name)
    shutil.copy2(sav, dst + ".sav")
    if os.path.isfile(base + ".bmp"): shutil.copy2(base + ".bmp", dst + ".bmp")
    doc = {"question": question, "mission": mission}
    doc.update(side)
    json.dump(doc, open(dst + ".json", "w", encoding="utf-8"), ensure_ascii=True)
    print("scenario written:", dst + ".sav", "(mission %s)" % (mission or "?"))

if __name__ == "__main__":
    main()
