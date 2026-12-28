import sys; sys.path[:0]=["J:/GameDev/C47-wt/q-fire-escape/tools","J:/GameDev/C47-wt/q-fire-escape/tools/re"]
import c47lvl as L
lv=L.open_level("J:/GameDev/C47-wt/q-fire-escape/build/Hitman Codename 47 TEST/C1_HongKong/C1_1.zip")
for o in lv.objects:
    if "cut" in o.classname.lower() or "cutseq" in o.name.lower() or "Arrive" in o.name:
        print("==",o.name,o.classname,"/".join(o.path)); 
        try:
            for k,v in o.props().items() if hasattr(o,"props") else []: print("    ",k,repr(v)[:200])
        except Exception as e: print("   ",e)
print([m for m in dir(lv.objects[0]) if not m.startswith("_")])
