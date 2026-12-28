"""Music volume 0 in the TEST installs while the owner games ("off"), the old value back afterwards ("on").
Only <Sound MusicVol> in Hitman.cfg of worktree test copies; what each had is kept in test_music.json."""
import glob, json, os, re, sys
K = "J:/GameDev/C47/tools/scratch/test_music.json"
was = json.load(open(K)) if os.path.exists(K) else {}
pat = re.compile(rb'(<Sound\b[^>]*\bMusicVol=")(\d+)(")')
def put(f, v):
    b = open(f, "rb").read(); m = pat.search(b)
    if not m: print("no MusicVol:", f); return None
    n = b[:m.start(2)] + str(v).encode() + b[m.end(2):]
    if n != b: open(f, "wb").write(n)
    return int(m.group(2))
if sys.argv[1:] == ["off"]:
    fs = [f.replace("\\", "/") for f in glob.glob("J:/GameDev/C47-wt/*/build/Hitman Codename 47 TEST/Hitman.cfg")]
    for f in fs:
        o = put(f, 0)
        if o: was[f] = o
    json.dump(was, open(K, "w"), indent=1); print("silent:", len(fs), "test copies; kept values:", sorted(set(was.values())))
elif sys.argv[1:] == ["on"]:
    for f, v in was.items():
        if os.path.exists(f): put(f, v)
    print("back:", len(was)); os.path.exists(K) and os.remove(K)
else: print("off | on")
