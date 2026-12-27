"""Static test (no game): the settings window's Graphics tab (tools/launcher/c47_settings.py write_post_boxes) writes
only the [Post] boxes the player changed. a3-ini 2026-12-24: every Save wrote 0 / 1 for every box, so CRT=2 / 3
(Arcade, Old TV, picked in game with Ctrl+F8) came back as 1 (Clean monitor) after Save or Play.
Also: "Reset to safe defaults" turns FocusLook off with the other post effects.
Time: under 1 s."""
import os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "launcher"))
import c47_settings as L

OLD_WAY = "--old" in sys.argv      # write every box as before (expected FAIL)
MUTATE = [("const", "OLD_WAY", True)]

GFX = "[Post]\r\nPreset=0\r\nCRT=3\r\nBloom=1\r\nTonemap=0\r\nFocusLook=1\r\n"

def write(gfx, boxes):
    if OLD_WAY:
        for k, v in boxes.items():
            if gfx.get("Post", k) is not None: gfx.set("Post", k, v)
    else:
        L.write_post_boxes(gfx, boxes)

def main():
    d = tempfile.mkdtemp(prefix="c47_postbox_"); res = {}
    try:
        p = os.path.join(d, "c47gfx.ini")
        with open(p, "w", newline="") as f: f.write(GFX)
        g = L.KvIni(p)
        write(g, {"CRT": 1, "Bloom": 1, "Tonemap": 0})                   # Save with nothing changed
        res["unchanged: CRT=3 kept"] = g.get("Post", "CRT") == "3"
        res["unchanged: Bloom / Tonemap as they were"] = (g.get("Post", "Bloom"), g.get("Post", "Tonemap")) == ("1", "0")
        write(g, {"CRT": 0, "Bloom": 1, "Tonemap": 1})                   # untick CRT, tick Tonemap
        res["changed: CRT=0, Tonemap=1"] = (g.get("Post", "CRT"), g.get("Post", "Tonemap")) == ("0", "1")
        write(g, {"CRT": 1})                                             # tick CRT again: plain on
        res["ticked from off: CRT=1"] = g.get("Post", "CRT") == "1"
        write(g, {"Missing": 1})
        res["a key not in the file is not added"] = g.get("Post", "Missing") is None
        # reset: FocusLook off too (the scratch folder has only this ini; the other files are missing, which reset allows)
        os.makedirs(os.path.join(d, "scripts"))
        with open(os.path.join(d, "scripts", "c47gfx.ini"), "w", newline="") as f: f.write(GFX)
        with open(os.path.join(d, "Hitman.ini"), "w", newline="") as f: f.write("Resolution 1024x768\r\n")
        try:
            bd, changes = L.safe_defaults(d)
            res["reset: FocusLook=0"] = L.KvIni(os.path.join(d, "scripts", "c47gfx.ini")).get("Post", "FocusLook") == "0"
        except Exception as e:
            print("  reset raised", repr(e)); res["reset: FocusLook=0"] = False
    finally:
        shutil.rmtree(d, ignore_errors=True)
    for k, v in res.items(): print("%-44s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
