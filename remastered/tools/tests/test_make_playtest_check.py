"""Static test (no game, fake folders): a new playtest starts with the music on, and `make_playtest.py new --check`
never writes into the playtest folder (Q29). Playtest 041 started with music 0: it kept 040's Hitman.cfg
(<Sound MusicVol="0">), and --check ran re/smoke.py's muted games with C47_GAME = the playtest folder itself.
Checks:
  - music_on: a carried MusicVol of 0 becomes 90 (make_playtest.MUSIC_START); 70 (the player's choice) stays;
  - check_copy: the smoke run gets a COPY (not under playtests/) and writes there (Hitman.cfg MusicVol 0, Hitman.sav,
    Feedback/startup_*.txt, like a muted game does); afterwards the playtest's files are byte-identical, it has no new
    files, and the copy is gone;
  - headless.refuse_playtest_game raises for a game under playtests/ and accepts the copy's folder;
  - mod/setup/Hitman.cfg (what a playtest without a carried cfg starts from) has MusicVol 90.
--stock: the old --check (smoke on the playtest folder itself) - expected FAIL."""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import make_playtest as M
import headless as H

W = os.path.join(TOOLS, "test-results", "tmp_make_playtest_check")
shutil.rmtree(W, ignore_errors=True)
PT = os.path.join(W, "playtests", "042 2026-12-23 fake")
CFG = ('<?xml version="1.0"?>\r\n<Hitman>\r\n<Sound SfxVol="100" MusicVol="%s" SpeechVol="100" UseEAX="1" NumBuffers="16"/>\r\n'
       '<Mapping Action="Forward"><Key SCode="17"/></Mapping>\r\n</Hitman>\r\n')

def snapshot(root):
    out = {}
    for d, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(d, f); out[os.path.relpath(p, root)] = open(p, "rb").read()
    return out

def music(path):
    import re
    return int(re.search(r'MusicVol="(\d+)"', open(path, encoding="latin-1").read()).group(1))

checks = {}
os.makedirs(os.path.join(PT, "Feedback"))
cfg = os.path.join(PT, "Hitman.cfg")
open(cfg, "w", encoding="latin-1", newline="").write(CFG % "0")
checks["carried MusicVol 0 -> 90"] = M.music_on(cfg) and music(cfg) == 90 == M.MUSIC_START
checks["rest of Hitman.cfg unchanged"] = open(cfg, encoding="latin-1", newline="").read() == CFG % "90"
open(cfg, "w", encoding="latin-1", newline="").write(CFG % "70")
checks["player's MusicVol 70 kept"] = not M.music_on(cfg) and music(cfg) == 70
open(os.path.join(PT, "Hitman.sav"), "wb").write(b"SAV" * 100)
open(os.path.join(PT, "Feedback", "session_2026-12-23.jsonl"), "w").write('{"e":"owner"}\n')
before = snapshot(PT)

seen = {}
def fake_smoke(cmd, game, env):
    """What re/smoke.py's muted games do to the folder they run in."""
    seen.update(game=game, env_game=env.get("C47_GAME"), cmd=cmd)
    open(os.path.join(game, "Hitman.cfg"), "w", encoding="latin-1", newline="").write(CFG % "0")
    open(os.path.join(game, "Hitman.sav"), "wb").write(b"test game")
    open(os.path.join(game, "Feedback", "startup_003259.txt"), "w").write("0 c47gfx loaded\n")
    return 0

work = os.path.join(W, "check")
if "--stock" in sys.argv:                            # the old --check: smoke with C47_GAME = the playtest itself
    rc = fake_smoke(["smoke.py"], PT, {"C47_GAME": PT})
else:
    rc = M.check_copy(PT, run=fake_smoke, work=work)
checks["smoke exit code passed on"] = rc == 0
checks["smoke ran on a copy, not the playtest"] = (os.path.normcase(os.path.abspath(seen.get("game", PT)))
                                                   != os.path.normcase(os.path.abspath(PT))
                                                   and seen.get("env_game") == seen.get("game"))
after = snapshot(PT)
changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
print("  files changed / added in the playtest: %s" % (changed or "none"))
checks["playtest byte-identical after --check"] = not changed
checks["Hitman.cfg MusicVol still 70"] = music(cfg) == 70
checks["copy deleted afterwards"] = not os.path.exists(work)
checks["smoke still boots every level"] = "smoke.py" in " ".join(seen.get("cmd", [])) and "all" in seen.get("cmd", [])

def refuses(game):
    try: H.refuse_playtest_game(game); return False
    except RuntimeError: return True
checks["headless refuses a playtests/ game"] = refuses(PT) and refuses(os.path.join(C47, "playtests", "041 x"))
checks["headless accepts the check copy / TEST"] = (not refuses(os.path.join(C47, "build", "playtest_check", "042 x"))
                                                  and not refuses(os.path.join(C47, "build", "Hitman Codename 47 TEST")))
checks["mod/setup Hitman.cfg MusicVol 90"] = music(os.path.join(C47, "mod", "setup", "Hitman.cfg")) == 90
shutil.rmtree(W, ignore_errors=True)
for k, v in checks.items(): print("  %-42s %s" % (k, "ok" if v else "FAIL"))
ok = all(checks.values())
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
