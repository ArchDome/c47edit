"""Scratch spike: a separate GunSilverballer item inside a MISSION level (C1_4) - clip-tree subtree clone of the
GunHardBaller item group (needs the ZDEF / Pack.LGT renumbering in c47spk.insert_object), plus the HitmanDlc table
slot patch from try_silverballer_shop.py.  "giveall", then PageDown through the item menu while recording the locale
lookups; select the Silverballer, fire a few shots.  Screens -> test-results/sb_mission_*.png"""
import os, sys, time, copy
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless, c47spk as S
from try_silverballer_shop import patch_dll

OUT = os.path.join(TOOLS, "test-results")

def build(path, clone=True):
    lv = S.Level(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"))
    if clone:
        g = [o for o in lv.objects if o.name == "GunHardBaller" and o.classname == "ZITEMGROUPWEAPON"][0]
        new = lv.clone_subtree(g, "GunSilverballer")
        n = 0
        for e in new.dbl.entries:
            if isinstance(e[2], str) and e[2] == "GunHardBaller": e[2] = "GunSilverballer"; n += 1
        lv.dirty.add(new)
        print("clone id", new.id, "path", new.path, "LocaleID renamed:", n)
    lv.dirty.add(lv.objects[0]); lv.save(path)

def main():
    clone = "--noclone" not in sys.argv
    dll = os.path.join(headless.GAME, "HitmanDlc.dlc"); bak = dll + ".rrbak"
    path, rel = headless.private_level("C1_HongKong")
    data = patch_dll(dll); shutil_copy(dll, bak)
    seen = []
    try:
        open(dll, "wb").write(data)
        build(path, clone)
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1", "giveall"], lock=True, text=True, timeout=120)
        try:
            g.capture_log(); g.advance(1.0); g.take_text()
            idx = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--index=")), "2"))
            for k in range(idx): g.press("pagedown"); g.step(4)
            g.shot(os.path.join(OUT, "sb_mission_menu.png"))
            r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
            centre = ((r.bottom // 2) << 16) | (r.right // 2)
            headless.u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); headless.u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
            g.advance(1.0); g.shot(os.path.join(OUT, "sb_mission_held.png"))
            for _ in range(3):
                headless.u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); headless.u32.PostMessageW(g.hwnd, 0x0202, 0, centre); g.advance(0.4)
            g.shot(os.path.join(OUT, "sb_mission_fired.png"))
            print("alive after firing:", g.alive())
            for l in g.take_log():
                if "WARNING" in l or "ilverballer" in l: print("log:", l[-120:])
        finally:
            g.close()
    finally:
        os.replace(bak, dll)
        for _ in range(30):
            try:
                if os.path.exists(path): os.remove(path)
                break
            except PermissionError: time.sleep(1)
    for s in seen: print(s)
    fresh = os.path.join(headless.C47, "Hitman Codename 47 GOG FRESH", "HitmanDlc.dlc")
    print("DLL restored == fresh:", open(dll, "rb").read() == open(fresh, "rb").read())

def shutil_copy(a, b):
    import shutil; shutil.copy2(a, b)

if __name__ == "__main__":
    main()
