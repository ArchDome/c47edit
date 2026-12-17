"""Static test: tools/playtest_preset.py on a fake playtest folder (installer stubbed, no game): installer copy by hard
links, preset switches, plugin keys, switching presets undoes the last one and keeps your own edits, variants."""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path.insert(0, TOOLS)
T = os.path.join(TOOLS, "test-results")
import playtest_preset as PP
W = os.path.join(T, "tmp_preset"); shutil.rmtree(W, ignore_errors=True)
game = os.path.join(W, "game"); pkg = os.path.join(W, "pkg"); os.makedirs(os.path.join(game, "scripts")); os.makedirs(pkg)
REL = os.path.join(TOOLS, "..", "build", "release", "scripts")
for f in ("c47menu.ini", "c47gfx.ini"): shutil.copy2(os.path.join(REL, f), os.path.join(game, "scripts", f))
shutil.copy2(os.path.join(TOOLS, "..", "mod", "features.ini"), os.path.join(pkg, "features.ini"))
open(os.path.join(pkg, PP.EXE_NAME), "wb").write(b"fake exe")
PP.INSTALLERS = os.path.join(W, "installers")
orig_menu = open(os.path.join(game, "scripts", "c47menu.ini"), "rb").read()
orig_gfx = open(os.path.join(game, "scripts", "c47gfx.ini"), "rb").read()
runs = []
def fake_install(inst, g, contracts=None):
    runs.append(PP.sections(open(os.path.join(inst, "features.ini"), encoding="utf-8").read())["levels"].get("hd_textures"))
    return "Installed"
PP.run_installer = fake_install; PP.game_running = lambda g: False
ok = True
def check(n, c):
    global ok; ok &= bool(c); print("ok  " if c else "FAIL", n)
inst = PP.link_installer(pkg, 7)
check("installer copy: exe is a hard link", os.stat(os.path.join(inst, PP.EXE_NAME)).st_nlink == 2)
check("installer copy: features.ini is its own file", os.stat(os.path.join(inst, "features.ini")).st_nlink == 1)
pr = PP.load("controller"); feats = PP.features_text(PP.packaged_features(inst), pr); PP.write_features(inst, feats)
check("packaged features.ini unchanged", open(os.path.join(pkg, "features.ini"), "rb").read() == open(os.path.join(inst, "features.packaged.ini"), "rb").read())
PP.write_state(game, {"installer": inst, "features": feats}); PP.apply(game, "controller", installed=True)
m = open(os.path.join(game, "scripts", "c47menu.ini"), encoding="latin-1").read()
check("controller keys set", PP.get_key(m, "Controller", "Rumble") == "1" and not runs)
check("playtest-preset.txt says controller", open(os.path.join(game, PP.CHOICE)).readline().strip() == "controller")
# the owner edits a key no preset touches, then switches to graphics
t = open(os.path.join(game, "scripts", "c47gfx.ini"), encoding="latin-1", newline="").read()
open(os.path.join(game, "scripts", "c47gfx.ini"), "w", encoding="latin-1", newline="").write(PP.set_keys(t, "Window", {"SwayStrength": "77"}))
open(os.path.join(game, PP.CHOICE), "w").write("graphics\n")
PP.apply(game)
check("graphics switches re-installed (hd_textures=yes)", runs == ["yes"])
g = open(os.path.join(game, "scripts", "c47gfx.ini"), encoding="latin-1").read()
check("graphics Post keys set", PP.get_key(g, "Post", "Bloom") == "1")
check("owner's own key kept", PP.get_key(g, "Window", "SwayStrength") == "77")
check("before-preset copies made", os.path.exists(os.path.join(game, "scripts", "c47gfx.ini.before-preset")))
open(os.path.join(game, PP.CHOICE), "w").write("; comment\nnone\n")
PP.apply(game)
check("none: re-installed as packaged", runs == ["yes", "no"])
check("none: c47menu.ini back byte-identical (debug mode on, as every playtest)", open(os.path.join(game, "scripts", "c47menu.ini"), "rb").read() == orig_menu.replace(b"PlaytestDebug=0", b"PlaytestDebug=1"))
g2 = open(os.path.join(game, "scripts", "c47gfx.ini"), "rb").read()
check("none: c47gfx.ini back except the owner's key", PP.set_keys(g2.decode("latin-1"), "Window", {"SwayStrength": "50"}).encode("latin-1") == orig_gfx)
PP.apply(game)
check("same preset again: no re-install", runs == ["yes", "no"])
PP.apply(game, "suspicion.harder")
m = open(os.path.join(game, "scripts", "c47menu.ini"), encoding="latin-1").read()
check("suspicion.harder: Detection FovH=160", PP.get_key(m, "Detection", "FovH") == "160" and len(runs) == 3)
for n in range(8, 12): PP.link_installer(pkg, n)
check("only the newest 3 installer copies kept", sorted(os.listdir(PP.INSTALLERS)) == ["009", "010", "011"])
shutil.rmtree(W)
print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
