p="tools/tests/test_fire_axe_files.py"; b=open(p,"rb").read(); crlf=b"\r\n" in b; s=b.decode("utf-8").replace("\r\n","\n")
a='''        res["a button in the item menu"]'''
n='''            # checkpoint.rs names an item by the kind it was made from (Item +0xb9, looked for among Items_Group's children), else
            # by its model: the axe's group must stand there, and no other kind may hold a model of its name
            kin = [o for o in b.objects if o.classname == "ZITEMGROUPWEAPON" and any(c.name == mesh.name for c in L.subtree(b, o)[1:])]
            res["the axe's kind is an Items_Group child, its model no other's"] = g.path[-1:] == ["Items_Group"] and kin == [g]
            sv = code("saves.rs")
            res["saves.rs asks for the axe by that name"] = "obj_name(template_of(grp, w))" in code("saves.rs", "axe_spots") and "k = kind_of(grp, w)" in code("saves.rs", "witems_now") and re.search(r"cstr_at\\(now\\[i\\]\\.1\\.name, 48\\) \\{ if crate::axe::axe_pure::stays", sv) is not None
'''
assert s.count(a)==1; s=s.replace(a,n+a)
open(p,"wb").write((s.replace("\n","\r\n") if crlf else s).encode())
