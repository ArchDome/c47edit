"""Set object properties in C47 level zips (via c47spk), with a dry-run listing.

python c47_set.py LEVEL.zip OUT.zip OBJECT "Member=value" ["Member=value" ...]
python c47_set.py LEVEL.zip --show OBJECT          # print the object's properties

Values: numbers or text; the member's existing type decides how it's stored.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c47spk as S

def show(o):
    print("==", o.name, o.classname, "/".join(o.path))
    for n, t, v in o.props():
        if isinstance(v, (bytes, S.DBL)): v = type(v).__name__
        print("   %-28s %s" % (n, v))

def main():
    a = sys.argv[1:]
    if a[1] == "--show":
        lv = S.Level(a[0])
        for o in lv.objects:
            if o.name == a[2]: show(o)
        return
    src, out, name, assigns = a[0], a[1], a[2], a[3:]
    lv = S.Level(src)
    objs = [o for o in lv.objects if o.name == name]
    if not objs: sys.exit("no object named %s" % name)
    for o in objs:
        for kv in assigns:
            k, v = kv.split("=", 1)
            old = o.get(k)
            if isinstance(old, int): v = int(v)
            elif isinstance(old, float): v = float(v)
            o.set(k, v)
            print("%s.%s: %s -> %s" % (o.name, k, old, v))
    lv.save(out)
    # verify by re-reading
    chk = S.Level(out)
    for o in [x for x in chk.objects if x.name == name]:
        for kv in assigns:
            k, v = kv.split("=", 1); got = o.get(k)
            assert str(got) == str(type(got)(v)) or abs(float(got) - float(v)) < 1e-4, (k, got, v)
    print("saved + verified", out)

if __name__ == "__main__":
    main()
