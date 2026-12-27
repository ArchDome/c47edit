"""Automated headless test: C0_1 training tips (feature training_tips, tools/rr_training_tips.py, c47menu training_tips.rs).

Static: the release's locale has C0_1/Briefing/RRTips/<id>K for every tip in tasks/notes/training-tips.md (and <id>P
where a pad text is given); MissionControl.sdl calls RRRoomTips() / RRItemTips() and has no precompiled PSCR entry.
Live: load C0_1 headless (47 wakes up in his cell); after the trainer's wake-up lines (~40 s) the Camera and Saves tips
must come up in the HUD info box, shown by a training dummy (script log RRTIP Camera / Saves from MissionControl, then
RRTIPSHOW CameraK / SavesK from Dummy.sdl; locale text hook: keys .../RRTips/CameraK, .../SavesK); no script errors.
First run (A2, 7bd6e30): Dialog.ShowText showed text-only tips as empty subtitles - hence the dummy / DisplayInfo route.
If RRTIP prints but RRTIPSHOW never does, the dummies' scripts do not run while 47 is far away (move the display to
Personel01/02).
Not covered here (playtest / c47menu run): once-per-profile (c47menu.ini [TrainingTips] Seen=Camera,Saves after the
run, no tips on a second run), the pad texts (needs the controller branch's last-device flag), the other rooms.
"""
import os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, pscr, rr_training_tips as T, c47spk as S

STOCK = "--stock" in sys.argv   # the clean install (feature training_tips off): locale + C0_1 static, the clean C0_1 live: expected FAIL
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)
REL = os.path.join(C47, "Hitman Codename 47 GOG FRESH") if STOCK else os.path.join(C47, "build", "release")
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def static():
    x = zipfile.ZipFile(os.path.join(REL, "Setup", "locale.zip")).read("resources.xml")
    rows = T.tips()
    check("locale has the RRTips folder", b'<folder id="RRTips">' in x)
    missing = [r[0] for r in rows if b'<resource id="%sK">' % r[0].encode() not in x or (r[5] and b'<resource id="%sP">' % r[0].encode() not in x)]
    check("every tip text is in the locale", not missing, ", ".join(missing))
    p = os.path.join(REL, "C0_Training", "C0_1.zip"); t = zipfile.ZipFile(p).read(T.MEMBER).decode("latin-1")
    check("MissionControl calls the tips", "RRRoomTips();" in t and "RRItemTips();" in t and 'Com.SetSceneInt("RR_TipsLevel", 1);' in t)
    ver, ents = pscr.split(S.Level(p).root.find("RCSP").maindata)
    check("no precompiled MissionControl", not any(e[0].lower().endswith("missioncontrol.sdl") for e in ents))
    d = zipfile.ZipFile(p).read(T.DUMMY).decode("latin-1")
    check("the dummies show the tips", "RRShowTip(iRRTip);" in d and "TrackLinkObj.DisplayInfo(" in d)
    check("no precompiled Dummy", not any(e[0].lower().endswith("dummy.sdl") for e in ents))

def live():
    shown = []; tips = []; disp = []; errs = []
    path, rel = None, "C0_Training/C0_1.zip"
    if STOCK:                                   # a private copy of the clean C0_1 (no tips in its MissionControl)
        import shutil
        clean = os.path.join(REL, "C0_Training", "C0_1.zip")
        path, rel = headless.cached_level("C0_Training", lambda p: shutil.copy2(clean, p), key=("training_tips_stock", 1), depends=[clean])
        rel = rel.replace("\\", "/")
    try:
      g = headless.Game(rel, cmds=["god 1"], text=True, lock=True, timeout=120)
      try:
        g.capture_log()
        for _ in range(200):                                      # up to 100 s of game time
            g.advance(0.5)
            for l in g.take_log():
                if os.environ.get("TIPS_DEBUG"): print(l)
                m = re.search(r"RRTIP (\S+)", l)
                if m: tips.append(m.group(1))
                m = re.search(r"RRTIPSHOW (\S+)", l)
                if m: disp.append(m.group(1))
                if "rror" in l: errs.append(l)
            for tm, key, txt in g.take_text():
                if "/RRTips/" in key: shown.append((round(tm, 1), key.rsplit("/", 1)[-1], txt[:40]))
            if len(disp) >= 2 and len(shown) >= 2: break
        alive = g.alive()
      finally:
        g.close()
    finally:
        if path and os.path.exists(path): os.remove(path)
    print("RRTIP:", tips); print("RRTIPSHOW:", disp); print("shown:", shown)
    check("Camera then Saves tips posted (MissionControl)", tips[:2] == ["Camera", "Saves"], str(tips))
    check("a dummy showed both (Dummy.sdl)", disp[:2] in (["CameraK", "SavesK"], ["CameraP", "SavesP"]), str(disp))
    keys = [k for _, k, _ in shown]
    check("both looked up as HUD text (locale lookups)", "CameraK" in keys and "SavesK" in keys, str(keys))
    check("no script errors", not errs, "; ".join(errs[:3]))
    check("the game is still running", alive)

if __name__ == "__main__":
    static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
