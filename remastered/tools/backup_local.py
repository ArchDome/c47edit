"""Local snapshot of the files the GitHub backup can't hold (game data stays off GitHub): ../mod (hand-made levels,
setup, assets, features.ini). The code and docs go to the fork via backup_to_fork.py; ship.py runs both.

python backup_local.py        -> ../backups/mod_YYYY-MM-DD_HHMM.zip, skipped when nothing in mod/ changed since the
                                 last snapshot; keeps the newest KEEP snapshots
"""
import hashlib, os, sys, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
SRC = os.path.join(C47, "mod")
OUT = os.path.join(C47, "backups")
KEEP = 10

def fingerprint():
    h = hashlib.md5()
    for d, ds, fs in sorted(os.walk(SRC)):
        ds.sort()
        for f in sorted(fs):
            st = os.stat(os.path.join(d, f))
            h.update(("%s|%d|%d\n" % (os.path.relpath(os.path.join(d, f), SRC), st.st_size, st.st_mtime_ns)).encode())
    return h.hexdigest()

def main():
    os.makedirs(OUT, exist_ok=True)
    fp = fingerprint(); last = os.path.join(OUT, "last_fingerprint.txt")
    if os.path.exists(last) and open(last).read().strip() == fp:
        print("mod/ unchanged since the last snapshot - nothing to do"); return
    t0 = time.time()
    name = os.path.join(OUT, "mod_%s.zip" % time.strftime("%Y-%m-%d_%H%M"))
    tmp = name + ".part"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        for d, ds, fs in os.walk(SRC):
            for f in fs:
                p = os.path.join(d, f); z.write(p, os.path.relpath(p, C47))
    os.replace(tmp, name)
    open(last, "w").write(fp)
    snaps = sorted(f for f in os.listdir(OUT) if f.startswith("mod_") and f.endswith(".zip"))
    for old in snaps[:-KEEP]: os.remove(os.path.join(OUT, old))
    print("snapshot %s (%.0f MB, %.0f s); %d kept" % (os.path.basename(name), os.path.getsize(name) / 1e6,
                                                     time.time() - t0, min(len(snaps), KEEP)))

if __name__ == "__main__":
    main()
