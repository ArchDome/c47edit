"""In game (lockstep, from the real main menu): Game.menu_click picks a level in the level list and Enter starts it.
Boot without a DefaultScene, Esc through the two intros and the cinematic, Enter -> profile -> level list, click
"Ambush at the Wang Fou Restaurant" (row 3), Enter -> the engine must push C1_2's briefing laptop.
Exercises the menu cursor helpers (menu_point / menu_click) that laptop/shop tests build on.  exit 0 = pass"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True        # run_all: after the parallel batch (with many games at once, menu clicks get lost)
TO_LEVEL_LIST = "w3,esc,w3,esc,w4,esc,w4,esc,w4,enter,w4,enter,w4"
ROW_Y = lambda i: 190 + 18 * i          # level list rows in 640x480 screenshot pixels (0 = Training)

def main():
    g = headless.Game(None, lock=True, timeout=120)
    try:
        g.capture_log()
        for s in TO_LEVEL_LIST.split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s)
        g.menu_click(120, ROW_Y(2)); g.step(10)
        g.press("enter"); g.advance(8)
        pushed = [l for l in g.take_log() if "Push Scene" in l]
    finally:
        g.close()
    ok = any("C1_2_Laptop" in l for l in pushed)
    print("scene pushed after clicking row 3:", pushed[-1].split(")")[-1] if pushed else None, "; PASS" if ok else "; FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
