"""Boot the game normally to the main menu and screenshot it (for menu/UI fixes).

python c47menu.py OUTNAME [--keep]
Saves test-results/OUTNAME.png (full window) and OUTNAME_labels.png (zoom on the menu labels).
"""
import os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c47test as T

def main():
    name = sys.argv[1]; keep = "--keep" in sys.argv
    T.kill(); T.set_default_scene(None)
    proc = subprocess.Popen([os.path.join(T.GAME, "hitman.exe")], cwd=T.GAME)
    for _ in range(30):
        time.sleep(1)
        if [w for w in T.windows_of(proc.pid) if w[2] != "#32770"]: break
    time.sleep(3); T.driver("place")
    for _ in range(3):
        T.driver("key", "0x1B", "3")
    time.sleep(4)
    T.driver("shot", "m")
    from PIL import Image
    src = os.path.join(os.path.dirname(T.DRIVER), "m.png")
    im = Image.open(src); os.makedirs(T.OUT, exist_ok=True)
    full = os.path.join(T.OUT, name + ".png"); im.save(full)
    k = im.width / 1280.0
    im.crop((int(560 * k), int(440 * k), int(960 * k), int(560 * k))).resize((1200, 360)).save(os.path.join(T.OUT, name + "_labels.png"))
    print("saved", full, "alive" if proc.poll() is None else "EXITED")
    if not keep: T.kill()

if __name__ == "__main__":
    main()
