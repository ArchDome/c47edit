"""Scratch: the user's task 'Fix crash by freezing player when pulling out bomb remote'. C1_2 + giveall: take each bomb
item with a test-only quick-key slot (key 7, plugin copy + ini), then stand / walk; does the game survive?
python scratch/bomb_remote_crash.py [ITEM ...]   (default: BombRemote BombRemoteControl BombCarTrigger BombCar)"""
import os, sys, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI
items = sys.argv[1:] or ["BombRemote", "BombRemoteControl", "BombCarTrigger", "BombCar"]
headless.Game.KEYS["7"] = (0x37, 0x08)
for item in items:
    d = os.path.join(TOOLS, "test-results", "bomb_" + item); os.makedirs(d, exist_ok=True); shutil.copy2(ASI, d)
    with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\nQuick4Key=55\nQuick4=%s\n" % item)
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"],
                      plugins=[os.path.join(d, "c47menu.asi")], crash=True)
    t0 = time.time(); stage = "start"
    try:
        g.advance(2); stage = "take"
        g.press("7"); end = time.time() + 2.0
        while time.time() < end and g.alive(): g.step(1); time.sleep(0.01)
        stage = "hold 3 s"; g.advance(3.0)
        stage = "walk"; g.hold("forward", 2.0)
        stage = "fire button"
        u = headless.u32; u.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(10); u.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
        g.advance(3.0)
        print("%-18s %s" % (item, "alive" if g.alive() else "CRASHED (during %s)" % stage))
        g.shot(os.path.join(TOOLS, "test-results", "bomb_%s.png" % item))
    except Exception as e:
        print("%-18s %s during %s: %s (alive %s)" % (item, type(e).__name__, stage, str(e)[:80], g.alive()))
    finally:
        g.close()
