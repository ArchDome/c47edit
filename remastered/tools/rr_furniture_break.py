"""C1_4 restaurant furniture destructibility, prototype 0 (feature switch `furniture_physics`, default OFF).

Prototype 0 needs no new meshes: the chairs of the main dining rooms (C1-4_Restaurant1/2, CenterRoom) get the engine's
`ZGEOM_QRigidBody` routine, the one the vase / bottle pieces use, so they are physics bodies that a bullet can knock over
instead of static scenery. (Tables stay static for now: a rigid table is heavy and blocks the doorways when it moves.)
Method (read from the vase pieces, see tasks/notes/graphics-research.md sections 8 and 9): a piece's DBL is the ZSTDOBJ members with
the routine string "ZGEOM_QRigidBody 0" as entry 0, Create = 1, and one extra `<end>` entry (type 6) at the end of the list.
The next prototype (cut chunks, Shatter group) is in section 9; this one answers the first unknowns in-game:
does a shot rigid chair react, does it settle at load without scattering, does the AI path around it.

python rr_furniture_break.py LEVEL.zip OUT.zip     # apply to a C1_4 zip and report
python rr_furniture_break.py LEVEL.zip --list      # what would change
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c47spk as S

ROOMS = ("C1-4_Restaurant1", "C1-4_Restaurant2", "CenterRoom")
ROUTINE = "ZGEOM_QRigidBody 0"

def targets(lv):
    out = []
    for o in lv.objects:
        if o.classname == "ZSTDOBJ" and o.name.startswith("Chair") and o.path and o.path[-1] in ROOMS and "EnemyPoses" not in o.path:
            if o.dbl.entries and o.dbl.entries[0][0] == S.T_STRING and o.dbl.entries[0][2] == "": out.append(o)
    return out

def apply(lv):
    t = targets(lv)
    if not t: return 0
    # c47spk shares one DBL between objects that had the same one in the file (all the chairs share theirs with the plant pots
    # and others), and only the first sharer is written back: the chairs get a DBL of their own (a new offset, shared by the chairs)
    new_off = len(lv.dblbuf)
    lv.pdbl.maindata = lv.dblbuf = lv.dblbuf + lv._raw_dbl(t[0].dbloff)
    for o in t:
        o.dbloff = new_off
        o.dbl.entries[0][2] = ROUTINE
        o.set("Create", 1)
        o.dbl.entries.append([6, 0, None])           # the routine's own <end> entry
        lv.dirty.add(o)
    return len(t)

def main():
    a = sys.argv[1:]
    lv = S.Level(a[0])
    if len(a) > 1 and a[1] == "--list":
        for o in targets(lv): print(o.path[-1], o.name)
        return
    n = apply(lv)
    lv.save(a[1]); print("%d chairs now rigid bodies" % n)

if __name__ == "__main__":
    main()
