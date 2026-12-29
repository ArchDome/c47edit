"""Snapshots of the files the GitHub backup can't hold (game data stays off GitHub): ../mod (hand-made levels,
setup, assets incl. the hand-written .sdl scripts, features.ini). The code and docs go to the fork via
backup_to_fork.py; ship.py runs both.

python backup_local.py        -> ../backups/mod_YYYY-MM-DD_HHMM.zip (newest KEEP kept), skipped when nothing in mod/
                                 changed since the last snapshot; then the newest snapshot is mirrored to a SECOND
                                 drive (MIRROR, default F:/C47-backups, newest MIRROR_KEEP kept) so a dead
                                 J: drive loses nothing. Override with env C47_BACKUP_MIRROR ("" = no mirror).
"""
import hashlib, os, shutil, sys, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
SRC = os.path.join(C47, "mod")
OUT = os.path.join(C47, "backups")
KEEP = 10
MIRROR = os.environ.get("C47_BACKUP_MIRROR", "F:/C47-backups")         # not C: (nearly full)
MIRROR_KEEP = 3

def fingerprint():
    h = hashlib.md5()
    for d, ds, fs in sorted(os.walk(SRC)):
        ds.sort()
        for f in sorted(fs):
            st = os.stat(os.path.join(d, f))
            h.update(("%s|%d|%d\n" % (os.path.relpath(os.path.join(d, f), SRC), st.st_size, st.st_mtime_ns)).encode())
    return h.hexdigest()

def snapshots(d): return sorted(f for f in os.listdir(d) if f.startswith("mod_") and f.endswith(".zip"))

def mirror():
    """Copy the newest snapshot to the second drive (if it isn't there yet) and prune old mirrored ones."""
    if not MIRROR or os.path.splitdrive(os.path.abspath(MIRROR))[0].lower() == os.path.splitdrive(C47)[0].lower():
        print("no mirror on another drive (C47_BACKUP_MIRROR)"); return
    snaps = snapshots(OUT)
    if not snaps: return
    os.makedirs(MIRROR, exist_ok=True)
    newest = snaps[-1]; dst = os.path.join(MIRROR, newest)
    if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(os.path.join(OUT, newest)):
        shutil.copy2(os.path.join(OUT, newest), dst + ".part"); os.replace(dst + ".part", dst)
        print("mirrored %s -> %s" % (newest, MIRROR))
    for old in snapshots(MIRROR)[:-MIRROR_KEEP]: os.remove(os.path.join(MIRROR, old))

# your own material that lives only on J: and is too big / not meant for GitHub: mirrored file by file
MIRROR_DIRS = ["ideas", "source-art", "archive", "editors", "tasks", "video", "re47-main.zip", "README.md",
               os.path.join("backups", "private_terms.txt")]

def mirror_dirs():
    """Incremental copy (new or changed size/mtime) of MIRROR_DIRS to MIRROR/mirror; never deletes there."""
    if not MIRROR or os.path.splitdrive(os.path.abspath(MIRROR))[0].lower() == os.path.splitdrive(C47)[0].lower():
        return
    dst_root = os.path.join(MIRROR, "mirror"); n = size = 0; t0 = time.time()
    for top in MIRROR_DIRS:
        src = os.path.join(C47, top)
        if not os.path.exists(src): continue
        items = [src] if os.path.isfile(src) else (os.path.join(d, f) for d, ds, fs in os.walk(src) for f in fs)
        for p in items:
            q = os.path.join(dst_root, os.path.relpath(p, C47))
            st = os.stat(p)
            try:
                qs = os.stat(q)
                if qs.st_size == st.st_size and int(qs.st_mtime) == int(st.st_mtime): continue
            except OSError: pass
            os.makedirs(os.path.dirname(q), exist_ok=True)
            shutil.copy2(p, q); n += 1; size += st.st_size
    print("mirrored %d changed files (%.0f MB) of %s -> %s (%.0f s)" % (n, size / 1e6, ", ".join(MIRROR_DIRS),
                                                                     dst_root, time.time() - t0))

def main():
    os.makedirs(OUT, exist_ok=True)
    fp = fingerprint(); last = os.path.join(OUT, "last_fingerprint.txt")
    if os.path.exists(last) and open(last).read().strip() == fp:
        print("mod/ unchanged since the last snapshot")
    else:
        t0 = time.time()
        name = os.path.join(OUT, "mod_%s.zip" % time.strftime("%Y-%m-%d_%H%M"))
        tmp = name + ".part"
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
            for d, ds, fs in os.walk(SRC):
                for f in fs:
                    p = os.path.join(d, f); z.write(p, os.path.relpath(p, C47))
        os.replace(tmp, name)
        open(last, "w").write(fp)
        snaps = snapshots(OUT)
        for old in snaps[:-KEEP]: os.remove(os.path.join(OUT, old))
        print("snapshot %s (%.0f MB, %.0f s); %d kept" % (os.path.basename(name), os.path.getsize(name) / 1e6,
                                                         time.time() - t0, min(len(snaps), KEEP)))
    mirror()
    mirror_dirs()

if __name__ == "__main__":
    main()
