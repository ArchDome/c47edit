"""Read-only scan of C1_4 (Lee Hong's restaurant) for the destructibility prototype (tasks/notes/graphics-research.md, section 8).

python c47_furniture.py [LEVEL.zip]            # furniture inventory per room + the Shatter group template
python c47_furniture.py LEVEL.zip --tree GROUP # the members of one group (default DynShatterVase01_00) in order

Prints, per room (the sub-level path), how many Table / Chair objects there are, and which of them can be shot; then the structure of one
vase "DynShatter" group (the pattern the prototype copies: intact mesh + a hidden Broken group of ZGEOM_QRigidBody pieces).
Reads game data from the clean install only; nothing is written.
"""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c47spk as S

DEFAULT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip")
KEYS = ("table", "chair", "stool", "bench", "booth")

def inventory(lv):
    rooms = collections.defaultdict(collections.Counter)
    for o in lv.objects:
        n = o.name.lower()
        if o.classname == "ZSTDOBJ" and any(n.startswith(k) for k in KEYS) and not n.startswith("matpos"):
            parent = o.path[-1] if o.path else "?"
            pose = "pose-helper" if "EnemyPoses" in o.path else "furniture"
            base = o.name.rstrip("0123456789_.")
            rooms[parent][(base, pose, "shot" if o.get("Shot") else "-", "casts" if o.get("CastShadow") else "-")] += 1
    print("tables/chairs/benches per parent group: (name stem, kind, Shot flag, CastShadow flag) count")
    for r in sorted(rooms):
        print(" ", r)
        for k, n in sorted(rooms[r].items()): print("     %-14s %-11s %-5s %-6s %d" % (k + (n,)))
    if not rooms: print("  none found")

def tree(lv, group):
    for o in lv.objects:
        if o.name == group:
            base = "/".join(o.path) + "/" + o.name
            print("group", base)
            kids = [x for x in lv.objects if "/".join(x.path).startswith(base)]
            for x in kids[:80]:
                rel = "/".join(x.path)[len(base):] or "/"
                print("  %-34s %-14s routs=%s" % (rel + "/" + x.name, x.classname, x.get("Routs")))
            print("  (%d members)" % len(kids))
            return
    print("no group named", group)

def main():
    a = sys.argv[1:]
    lv = S.Level(a[0] if a and not a[0].startswith("--") else DEFAULT)
    if "--tree" in a: tree(lv, a[a.index("--tree") + 1] if a.index("--tree") + 1 < len(a) else "DynShatterVase01_00")
    else:
        inventory(lv); print(); tree(lv, "DynShatterVase01_00")

if __name__ == "__main__":
    main()
