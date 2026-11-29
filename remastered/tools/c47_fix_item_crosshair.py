"""Point every item that uses the stock big "CrossHair_02-Normal" pointer at the small-crosshair mod's
picture instead (fixes e.g. the C1_4 flyer still showing the default crosshair).

python c47_fix_item_crosshair.py LEVEL.zip OUT.zip
Each level has two objects named CrossHair_02-Normal (+Context): the stock 256-colour one (fmt 2) and the
mod's small one (fmt 0). Items' rPointerPicture / rPointerContextPicture refs are moved from stock to small.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c47spk as S

def pick(lv, name):
    objs = [o for o in lv.objects if o.classname == "ZPICOBJ" and o.name == name]
    stock = [o for o in objs if o.get("PictureFormat") == 2]
    small = [o for o in objs if o.get("PictureFormat") == 0]
    return (stock[0] if len(stock) == 1 else None), (small[0] if len(small) == 1 else None)

def main():
    src, out = sys.argv[1], sys.argv[2]
    lv = S.Level(src)
    changed = 0
    for pic, field in (("CrossHair_02-Normal", "rPointerPicture"), ("CrossHair_02-Normal+Context", "rPointerContextPicture")):
        stock, small = pick(lv, pic)
        if not (stock and small):
            print("  %s: stock/small pair not found, skipped" % pic); continue
        for o in lv.objects:
            if o.classname.startswith("ZITEMGROUP") and o.get(field) == stock.id:
                o.set(field, small.id); changed += 1
    if changed:
        lv.save(out)
    print("%s: %d item refs moved to the small crosshair%s" % (os.path.basename(src), changed, "" if changed else " (nothing saved)"))
    return changed

if __name__ == "__main__":
    main()
